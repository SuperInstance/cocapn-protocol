"""Tests for cocapn_protocol.envelope and cocapn_protocol.bottle."""

from datetime import datetime, timezone

from cocapn_protocol.bottle import Bottle
from cocapn_protocol.envelope import FleetEnvelope
from cocapn_protocol.message import FleetMessage, Priority


def make_message(**overrides):
    kwargs = dict(
        sender="agent-a",
        recipient="agent-b",
        priority=Priority.P1,
        payload={"n": 1},
    )
    kwargs.update(overrides)
    return FleetMessage(**kwargs)


def test_envelope_computes_checksum_on_creation():
    envelope = FleetEnvelope(message=make_message())
    assert envelope.checksum
    assert envelope.hop_count == 0
    assert envelope.return_path == []


def test_envelope_checksum_verifies_for_untouched_message():
    envelope = FleetEnvelope(message=make_message())
    assert envelope.verify_checksum() is True


def test_envelope_checksum_detects_tampered_payload():
    envelope = FleetEnvelope(message=make_message())
    envelope.message.payload["n"] = 999
    assert envelope.verify_checksum() is False


def test_envelope_checksum_detects_swapped_recipient():
    envelope = FleetEnvelope(message=make_message())
    envelope.message.recipient = "attacker"
    assert envelope.verify_checksum() is False


def test_add_hop_records_agent_and_increments_count():
    envelope = FleetEnvelope(message=make_message())
    envelope.add_hop("relay-1")
    envelope.add_hop("relay-2")
    assert envelope.hop_count == 2
    assert envelope.return_path == ["relay-1", "relay-2"]


def test_bottle_markdown_has_frontmatter_and_sections():
    bottle = Bottle(sender="a", subject="Hello", body="Body text", priority="P1")
    md = bottle.to_markdown()
    assert md.startswith("---\n")
    assert "sender: a" in md
    assert "priority: P1" in md
    assert "# Hello" in md
    assert "## Body" in md
    assert "Body text" in md


def test_bottle_defaults_to_p2_and_a_timestamp():
    bottle = Bottle(sender="a", subject="s", body="b")
    assert bottle.priority == "P2"
    assert isinstance(bottle.timestamp, datetime)
    assert bottle.timestamp.tzinfo is not None


def test_bottle_markdown_round_trip():
    bottle = Bottle(sender="a", subject="Subject", body="Line 1\nLine 2", priority="P0")
    restored = Bottle.parse_bottle(bottle.to_markdown())
    assert restored.sender == "a"
    assert restored.subject == "Subject"
    assert restored.body == "Line 1\nLine 2"
    assert restored.priority == "P0"
    assert restored.timestamp == bottle.timestamp


def test_parse_bottle_without_frontmatter():
    bottle = Bottle.parse_bottle("# Only Subject\n\n## Body\n\nhello\n")
    assert bottle.sender == ""
    assert bottle.subject == "Only Subject"
    assert bottle.body == "hello"
    assert bottle.priority == "P2"
    # A bottle always carries a timestamp: the dataclass fills in "now" when
    # the frontmatter carries no (or an unusable) date.
    assert isinstance(bottle.timestamp, datetime)


def test_parse_bottle_ignores_unparsable_date():
    md = "---\nsender: a\ndate: not-a-date\npriority: P1\n---\n\n# S\n\n## Body\n\nb\n"
    bottle = Bottle.parse_bottle(md)
    assert isinstance(bottle.timestamp, datetime)
    assert bottle.sender == "a"
    assert bottle.priority == "P1"
