"""Run the management service inside its dedicated systemd unit."""

import argparse
import asyncio
from contextlib import suppress
from functools import partial
import json
import logging
import os
from pathlib import Path
import signal
import socket

from .config import load_hardware, load_settings
from .hardware import Standby
from .process import clean_unit, enable_subreaper, unit_members_file
from .sbdctl import COMMANDS, IO_SECONDS, LIMIT, SOCKET_PATH
from .service import Management

log = logging.getLogger(__name__)


def _request_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate request field")
    return fields


async def serve_control(management, path: Path):
    async def handle(reader, writer):
        try:
            async with asyncio.timeout(IO_SECONDS):
                try:
                    line = await reader.readline()
                    if len(line) > LIMIT or not line.endswith(b"\n"):
                        raise ValueError("invalid request length")
                    request = json.loads(line, object_pairs_hook=_request_fields)
                    if (type(request) is not dict or request.keys() != {"command"}
                            or request["command"] not in COMMANDS):
                        raise ValueError("invalid command")
                    response = management.command(request["command"])
                except (ValueError, UnicodeError, RecursionError):
                    response = {
                        "ok": False, "code": "INVALID_REQUEST",
                        "state": management.state, "retries_used": management.retries_used,
                    }
                writer.write(json.dumps(response).encode("ascii") + b"\n")
                await writer.drain()
        except (OSError, TimeoutError):
            pass
        finally:
            writer.close()

    server = await asyncio.start_unix_server(handle, path=path, limit=LIMIT)
    try:
        path.chmod(0o660)
    except OSError:
        server.close()
        await server.wait_closed()
        raise
    return server


def notify_ready():
    address = os.environ["NOTIFY_SOCKET"]
    if address.startswith("@"):
        address = "\0" + address[1:]
    with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as client:
        client.sendto(b"READY=1", address)


async def request_pi_poweroff():
    proc = await asyncio.create_subprocess_exec(
        "/usr/bin/sudo", "-n", "--", "/usr/bin/systemctl", "--no-block", "poweroff",
        stdin=asyncio.subprocess.DEVNULL,
    )
    try:
        returncode = await asyncio.wait_for(proc.wait(), 5)
    except TimeoutError:
        with suppress(ProcessLookupError):
            proc.kill()
        await proc.wait()
        raise
    if returncode != 0:
        raise RuntimeError(f"Power-off command exited with status {returncode}")


async def run(config: Path):
    members = unit_members_file()
    enable_subreaper()
    settings = load_settings(config)
    hardware = Standby(*load_hardware(settings.app_config))
    management = Management(settings, hardware, partial(clean_unit, members),
                            poweroff=request_pi_poweroff)
    hardware.management = management
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, management.request_shutdown)
    path = Path(SOCKET_PATH)
    server = None
    try:
        await hardware.acquire()
        # Only the dedicated unit may replace its previous socket.
        path.unlink(missing_ok=True)
        server = await serve_control(management, path)
        if not management.shutdown.is_set():
            notify_ready()
        await management.shutdown.wait()
    finally:
        management.request_shutdown()
        if management.task is not None:
            await management.task
        try:
            await hardware.release()
        finally:
            if server is not None:
                server.close()
                await server.wait_closed()
                path.unlink(missing_ok=True)
    if management.fatal is not None:
        raise management.fatal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        asyncio.run(run(args.config))
    except Exception:
        log.exception("MANAGEMENT_FAILED")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
