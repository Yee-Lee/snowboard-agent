"""M3/M7 composition extending the M2 dialogue graph with Display ownership."""

from __future__ import annotations

from collections.abc import Mapping

from sbd.core.display import DisplayArbiter, Oled128Renderer
from sbd.core.display.lifecycle import DisplayLifecycle
from sbd.core.display.session import SessionDisplay
from sbd.core.display.status_bar import StatusBar
from sbd.core.m2_composition import M2Composition
from sbd.core.resource_manager import ResourceSpec, StartPhase


class _DisplayOwners:
    def __init__(
        self,
        lifecycle: DisplayLifecycle,
        status: StatusBar,
        session: SessionDisplay | None,
    ) -> None:
        self._lifecycle = lifecycle
        self._status = status
        self._session = session

    def set_capabilities(self, snapshot: Mapping[str, bool]) -> None:
        if self._session is not None:
            self._session.set_capabilities(snapshot)
        else:
            self._status.set_capabilities(snapshot)

    async def start(self) -> None:
        try:
            await self._status.start()
            if self._session is not None:
                await self._session.start()
            await self._lifecycle.stop_boot()
        except BaseException:
            await self._lifecycle.stop_boot()
            raise

    async def stop(self) -> None:
        if self._session is not None:
            await self._session.stop()
        await self._status.stop()
        await self._lifecycle.run_shutdown()


class M3Composition(M2Composition):
    def __call__(self, rm, bus, config) -> None:
        super().__call__(rm, bus, config)
        rm.register(ResourceSpec(
            key="core.display.renderer",
            phase=StartPhase.CORE,
            dependencies=("core.display",),
            factory=lambda resolver: _NoopLifecycle(Oled128Renderer()),
        ))
        rm.register(ResourceSpec(
            key="core.display.arbiter",
            phase=StartPhase.CORE,
            dependencies=("core.display", "core.display.renderer"),
            factory=lambda resolver: DisplayArbiter(
                resolver.require("core.display"),
                resolver.require("core.display.renderer").value,
            ),
        ))
        rm.register(ResourceSpec(
            key="core.display.lifecycle",
            phase=StartPhase.CORE,
            dependencies=("core.display.arbiter",),
            factory=lambda resolver: DisplayLifecycle(resolver.require("core.display.arbiter")),
        ))
        rm.register(ResourceSpec(
            key="observer.status_bar",
            phase=StartPhase.OBSERVER,
            dependencies=("core.display.arbiter", "core.display.lifecycle", "core.audio.output"),
            factory=lambda resolver: self._build_display_owners(
                arbiter=resolver.require("core.display.arbiter"),
                lifecycle=resolver.require("core.display.lifecycle"),
                audio_output=resolver.require("core.audio.output"),
                bus=bus,
                state_manager=rm._state_manager,
                config=config,
            ),
            required=False,
        ))

    def _build_display_owners(
        self,
        *,
        arbiter: DisplayArbiter,
        lifecycle: DisplayLifecycle,
        audio_output,
        bus,
        state_manager,
        config,
    ) -> _DisplayOwners:
        status = StatusBar(arbiter, bus, coordinated=True)
        session = (
            None
            if state_manager is None
            else SessionDisplay(
                arbiter,
                bus,
                state_manager,
                status_bar=status,
                lifecycle=lifecycle,
                show_session_content=config.core.display.show_session_content,
                volume_control=audio_output,
                mqtt_enabled=config.adaptors.mqtt.policy.enabled,
                mqtt_client=getattr(self, "mqtt", None),
                speak_worker=getattr(self, "_speak_worker", None),
            )
        )
        return _DisplayOwners(lifecycle, status, session)


class _NoopLifecycle:
    def __init__(self, value) -> None:
        self.value = value

    async def start(self) -> None:
        pass

    async def stop(self) -> None:
        pass


__all__ = ["M3Composition"]
