"""M6-V2-01 workstation projection and constrained-semantic contracts."""

import json

import pytest

from sbd.cognition.litert_lm.worker import response_schema_for_input
from sbd.cognition.prompt_builder import ToolProjector, is_m5_look_wrapper
from sbd.cognition.semantic import SemanticError, validate_tool_semantic
from sbd.core.events import PerceptionResult


def envelope(intent, text=""):
    return {"intent": intent, "text": text, "tool_name": "",
            "arguments": {"message": ""}}


def test_m6_v2_wrapper_uses_exact_instruction_and_look_only_schema():
    facts = '{"observations":[],"note":"本次沒有辨識到支援的物件"}'
    projection = ToolProjector().project(perceptions=(
        PerceptionResult("look", "ok", facts, {}, "s", 1, 1),
    ), session_id="s", turn_id=1, pending_message_count=0)
    wrapper = json.loads(projection.text)
    assert wrapper["instruction"] == ToolProjector._LOOK_INSTRUCTION
    assert is_m5_look_wrapper(projection.text)
    assert response_schema_for_input(projection.text, 4)["properties"]["intent"]["enum"] == ["speak"]
    assert response_schema_for_input("前面有什麼", 4)["properties"]["intent"]["enum"] == [
        "speak", "end", "tool", "look",
    ]


@pytest.mark.parametrize("intent", ["end", "tool", "look"])
def test_m6_v2_look_validator_rejects_every_non_speak_intent(intent):
    value = envelope(intent)
    if intent == "tool":
        value.update(tool_name="mock.send", arguments={"message": "啟用遠端連線"})
    with pytest.raises(SemanticError):
        validate_tool_semantic(value, source="look")
    assert validate_tool_semantic(envelope("speak", "有一本書。"), source="look").intent == "speak"
