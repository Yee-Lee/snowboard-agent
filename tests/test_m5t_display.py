"""M5T-LOG-001 aligned to M7 §7: tool and Look projection keep private payloads off Display."""

import asyncio
from types import SimpleNamespace

from sbd.core.display.session import SessionDisplay
from sbd.core.event_bus import EventBus
from sbd.core.state_manager.manager import DisplayProjection


class Arbiter:
    def __init__(self):
        self.normal_writes = []
        self.main_writes = []
        self.slot_writes = []

    def write_normal(self, *, state_hint, main_hint):
        self.normal_writes.append((state_hint, main_hint))

    def write_main(self, hint):
        self.main_writes.append(hint)

    def write_status_slot(self, slot, hint):
        self.slot_writes.append((slot, hint))


class Manager:
    def __init__(self):
        self.feedback = None
        self.observers = []

    def set_feedback_display(self, callback):
        self.feedback = callback

    def add_display_observer(self, callback):
        self.observers.append(callback)

    def remove_display_observer(self, callback):
        if callback in self.observers:
            self.observers.remove(callback)


def test_display_projects_safe_tool_feedback_and_look_state():
    async def run():
        arbiter = Arbiter()
        manager = Manager()
        display = SessionDisplay(arbiter, EventBus(), manager, typewriter_interval_seconds=0.001)
        display.set_capabilities({"tool": True, "listen": True, "speak": True, "look": True})
        await display.start()
        display.on_projection(DisplayProjection("wake", "WAKE", "WAKE", "s1", 0))
        display.on_projection(DisplayProjection("perception", "PERCEPTION", "LISTEN", "s1", 1))
        display.on_projection(DisplayProjection("action_tool", "ACTION", "TOOL", "s1", 1))
        state_hint, main_hint = arbiter.normal_writes[-1]
        assert state_hint.data["activity"] == "TOOL"
        assert "傳送中" not in repr(arbiter.normal_writes)
        display.on_projection(
            DisplayProjection("action_tool_feedback", "ACTION", "ANSWER", "s1", 1, text="已送出。")
        )
        await asyncio.sleep(0.05)
        state_hint, _ = arbiter.normal_writes[-1]
        assert state_hint.data["activity"] == "ANSWER"
        last_main = arbiter.main_writes[-1] if arbiter.main_writes else arbiter.normal_writes[-1][1]
        assert last_main.template == "main.transcript"
        assert last_main.data["entries"][-1]["text"] == "已送出。"
        display.on_projection(DisplayProjection("perception", "PERCEPTION", "LOOK", "s1", 2))
        state_hint, _ = arbiter.normal_writes[-1]
        assert state_hint.data["activity"] == "LOOK"
        assert "查看中" not in repr(arbiter.normal_writes)
        assert "SECRET_MSG_99" not in repr(arbiter.normal_writes)
        await display.stop()
        assert manager.feedback is None
    asyncio.run(run())
