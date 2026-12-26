"""Tests for cocapn_protocol.message."""

import json

import pytest

from cocapn_protocol.message import FleetMessage, Priority


def make_message(**overrides):
    kwargs = dict(
        sender="agent-a",
        recipient="agent-b",
        priority=Priority.P1,
        payload={"hello": "world"},
    )
    kwargs.update(overrides)
    return FleetMessage(**kwargs)


def test_priority_enum_values():
    assert [p.value for p in Priority] == ["P0", "P1", "P2"]


def test_message_generates_unique_ids():
    a = make_message()
    b = make_message()
    assert a.message_id != b.message_id
    assert a.trace_id != b.trace_id
    assert len(a.message_id) == 36  # uuid4 str form


def test_timestamp_defaults_to_utc_isoformat():
    message = make_message()
    assert "T" in message.timestamp
    assert message.timestamp.endswith("+00:00")


def test_string_priority_is_coerced():
    message = make_message(priority="P0")
    assert message.priority is Priority.P0


def test_unknown_priority_is_rejected():
    with pytest.raises(ValueError):
        make_message(priority="P9")


def test_non_priority_value_is_rejected():
    with pytest.raises(ValueError):
        make_message(priority=7)


def test_serialize_produces_compact_json_bytes():
    message = make_message()
    raw = message.serialize()
    assert isinstance(raw, bytes)
    decoded = json.loads(raw.decode("utf-8"))
    assert decoded["sender"] == "agent-a"
    assert decoded["priority"] == "P1"
    assert decoded["payload"] == {"hello": "world"}


def test_serialize_deserialize_round_trip():
    message = make_message()
    restored = FleetMessage.deserialize(message.serialize())
    assert restored.sender == message.sender
    assert restored.recipient == message.recipient
    assert restored.priority is message.priority
    assert restored.payload == message.payload
    assert restored.message_id == message.message_id
    assert restored.trace_id == message.trace_id
    assert restored.timestamp == message.timestamp


def test_deserialize_accepts_raw_string_priority():
    raw = json.dumps(
        {
            "sender": "a",
            "recipient": "b",
            "priority": "P2",
            "payload": {},
            "timestamp": "2024-01-01T00:00:00+00:00",
            "message_id": "m",
            "trace_id": "t",
        }
    ).encode("utf-8")
    assert FleetMessage.deserialize(raw).priority is Priority.P2
