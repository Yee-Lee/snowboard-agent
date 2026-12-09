"""Main entrypoint and first-root process supervisor for Snowboard."""
from __future__ import annotations

import asyncio
import logging
import os
import signal
import sys
from collections.abc import Callable
from pathlib import Path

# Production controller native libraries must not leave an idle OpenBLAS pool
# behind after audio adaptation.  This executes before any project module can
# lazily import NumPy or samplerate.
os.environ["OPENBLAS_NUM_THREADS"] = "1"

from sbd.core.config import AppConfig, ConfigError, load_config
from sbd.core.error_observer import ErrorLoggingObserver
from sbd.core.event_bus import EventBus
from sbd.core.events import ShutdownRequested
from sbd.core.logger import (
    bootstrap_logging,
    configure_logging,
    get_logger,
    render_public_fatal,
)
from sbd.core.resource_manager import ResourceManager
from sbd.core.startup_timing import process_start_monotonic_ns
from sbd.core.state_manager import StateManager
from sbd.core.state_manager.convergence import (
    CancelTimeoutPolicy,
    DefaultSessionConverger,
)
from sbd.core.lifecycle import TerminationProofError

logger = get_logger("main")
EXIT_SUCCESS = 0
EXIT_CONFIG_ERROR = 2
EXIT_STARTUP_ERROR = 3
EXIT_RUNTIME_FATAL = 4

Composition = Callable[[ResourceManager, EventBus, AppConfig], None]


async def run_app(
    config_path: str | None = None,
    *,
    composition: Composition | None = None,
    on_ready: Callable[[], None] | None = None,
) -> int:
    """Run until normal shutdown or the first supervised fatal condition."""
    try:
        config = load_config(
            local_path=Path(config_path) if config_path else Path("config.local.yaml")
        )
    except ConfigError as error:
        sys.stderr.write(f"Config fatal error: {error}\n")
        return EXIT_CONFIG_ERROR
    except Exception as error:
        sys.stderr.write(f"Config load error: {error}\n")
        return EXIT_CONFIG_ERROR

    logging_runtime = configure_logging(config.log)
    logger.info("APP_PROCESS_STARTED", extra={"process_started_ns": process_start_monotonic_ns()})
    if composition is None:
        from sbd.core.m3_composition import M3Composition

        product_composition = M3Composition()
        effective_composition: Composition = product_composition
        action_validator = product_composition.action_validator
    else:
        effective_composition = composition
        action_validator = None

    loop = asyncio.get_running_loop()
    observer: ErrorLoggingObserver | None = None
    rm: ResourceManager | None = None
    sm: StateManager | None = None
    fatal_bus_task: asyncio.Task[None] | None = None
    fatal_rm_task: asyncio.Task[None] | None = None
    stopped_task: asyncio.Task[None] | None = None
    signal_installed: list[signal.Signals] = []
    shutdown_enqueued = False
    exit_code = EXIT_RUNTIME_FATAL
    shutdown_termination_failed = False

    try:
        bus = EventBus()
        # Arm fatal supervision before any observer/resource can become READY.
        fatal_bus_task = asyncio.create_task(bus.wait_fatal())
        observer = ErrorLoggingObserver(bus)
        await observer.start()

        converger = DefaultSessionConverger(
            timeouts=CancelTimeoutPolicy(
                abort_default_seconds=config.cancel.abort_timeout_seconds.default,
                force_abort_default_seconds=config.cancel.force_abort_timeout_seconds.default,
                abort_by_kind=config.cancel.abort_timeout_seconds.by_kind,
                force_abort_by_kind=config.cancel.force_abort_timeout_seconds.by_kind,
            )
        )
        rm = ResourceManager(config, bus)
        fatal_rm_task = asyncio.create_task(rm.wait_fatal())
        sm = StateManager(
            config,
            bus,
            rm.catalog,
            converger=converger,
            recovery=rm,
            action_validator=action_validator,
            tool_feedback=({"ok": "已送出。", "error": "未能確認送出，請稍後再試。"}
                if config.cognition.llm.profile_id == "core-m5-tool-001" else None),
        )
        rm.set_state_manager(sm)
        effective_composition(rm, bus, config)

        try:
            # SM is ready before RM reaches producers; its catalog is filled
            # and sealed by RM before those producers may arm.
            await sm.start()
            stopped_task = asyncio.create_task(sm.wait_stopped())
            await rm.start()
        except Exception as error:
            logger.critical("Startup failed: %s", error)
            exit_code = EXIT_STARTUP_ERROR
            return exit_code

        def request_shutdown() -> None:
            nonlocal shutdown_enqueued
            if shutdown_enqueued:
                return
            shutdown_enqueued = True
            asyncio.create_task(bus.publish(ShutdownRequested()))

        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, request_shutdown)
                signal_installed.append(sig)
            except (NotImplementedError, RuntimeError):
                pass
        logger.info("M1 runtime ready")
        logger.info("M2 runtime ready state=IDLE")
        if on_ready is not None:
            try:
                on_ready()
            except OSError:
                logger.warning("APP_READY_NOTIFY_FAILED")

        supervised: set[asyncio.Task[object]] = {
            fatal_bus_task,
            fatal_rm_task,
            stopped_task,
        }
        done, _ = await asyncio.wait(
            supervised,
            return_when=asyncio.FIRST_COMPLETED,
        )

        root_error: BaseException | None = None
        # A latched Bus fatal is authoritative even if its publisher task also
        # caused another supervised task to complete in the same loop turn.
        if fatal_bus_task in done:
            root_error = fatal_bus_task.exception()
        if root_error is None and fatal_rm_task in done:
            root_error = fatal_rm_task.exception()
        if root_error is None and stopped_task in done:
            root_error = stopped_task.exception()

        if root_error is not None:
            logger.critical("Runtime fatal error: %s", render_public_fatal(root_error))
            exit_code = EXIT_RUNTIME_FATAL
        else:
            exit_code = EXIT_SUCCESS
        return exit_code
    except Exception as error:
        logger.critical("Unhandled runtime fatal: %s", render_public_fatal(error))
        exit_code = EXIT_RUNTIME_FATAL
        return exit_code
    finally:
        for sig in signal_installed:
            loop.remove_signal_handler(sig)

        for waiter in (fatal_bus_task, fatal_rm_task, stopped_task):
            if waiter is not None and not waiter.done():
                waiter.cancel()
        await asyncio.gather(
            *(waiter for waiter in (fatal_bus_task, fatal_rm_task, stopped_task) if waiter is not None),
            return_exceptions=True,
        )
        # RM and SM can surface the same recovery failure in the same loop
        # turn.  If RM wins FIRST_COMPLETED, cancelling the outer SM waiter
        # must not leave the already-failed dispatch task un-retrieved and
        # produce a second, raw asyncio traceback after the sanitized root.
        if sm is not None and sm._loop_task is not None and sm._loop_task.done():
            await asyncio.gather(sm.wait_stopped(), return_exceptions=True)

        if exit_code != EXIT_RUNTIME_FATAL:
            if rm is not None:
                try:
                    await rm.prepare_shutdown()
                except Exception:
                    logger.error("Resource recovery cleanup failed", exc_info=True)

            if sm is not None:
                try:
                    await sm.stop()
                except Exception:
                    logger.error("State Manager cleanup failed", exc_info=True)

            if rm is not None:
                try:
                    report = await rm.stop_all()
                    for failure in report.failures:
                        logger.error(
                            "Resource stop failed: %s",
                            failure.key,
                            exc_info=(
                                type(failure.error),
                                failure.error,
                                failure.error.__traceback__,
                            ),
                        )
                        if isinstance(failure.error, TerminationProofError):
                            shutdown_termination_failed = True
                except Exception as error:
                    logger.error("Resource shutdown failed", exc_info=True)
                    if isinstance(error, TerminationProofError):
                        shutdown_termination_failed = True

            if observer is not None:
                await observer.stop()
        await logging_runtime.flush(config.shutdown.logger_flush_timeout_seconds)
        logging_runtime.close()
        if shutdown_termination_failed:
            return EXIT_RUNTIME_FATAL


def main() -> None:
    bootstrap_logging()
    raise SystemExit(asyncio.run(run_app()))


if __name__ == "__main__":
    main()
