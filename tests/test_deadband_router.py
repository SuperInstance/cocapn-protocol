"""Tests for cocapn_protocol.deadband_router."""

from cocapn_protocol.bottle import Bottle
from cocapn_protocol.deadband_router import Channel, DeadbandRouter


class RecordingChannel(Channel):
    def __init__(self):
        self.sent = []

    def send(self, bottle):
        self.sent.append(bottle)


class ExplodingChannel(Channel):
    def __init__(self):
        self.sent = []

    def send(self, bottle):
        raise RuntimeError("transport down")


def bottle(priority="P0", subject="s"):
    return Bottle(sender="a", subject=subject, body="b", priority=priority)


def test_p0_is_sent_immediately():
    router = DeadbandRouter()
    channel = RecordingChannel()
    router.route(bottle("P0"), {"agent": channel})
    assert len(channel.sent) == 1


def test_p1_is_queued_until_tick():
    router = DeadbandRouter()
    channel = RecordingChannel()
    router.route(bottle("P1"), {"agent": channel})
    assert channel.sent == []
    router.tick({"agent": channel})
    assert len(channel.sent) == 1


def test_tick_drains_the_queue():
    router = DeadbandRouter()
    channel = RecordingChannel()
    router.route(bottle("P1"), {"agent": channel})
    router.route(bottle("P1"), {"agent": channel})
    router.tick({"agent": channel})
    assert len(channel.sent) == 2
    router.tick({"agent": channel})
    assert len(channel.sent) == 2


def test_p2_is_batched_until_flush():
    router = DeadbandRouter()
    channel = RecordingChannel()
    router.route(bottle("P2"), {"agent": channel})
    router.route(bottle("P2"), {"agent": channel})
    assert channel.sent == []
    router.flush_p2_batch({"agent": channel})
    assert len(channel.sent) == 2


def test_p2_batch_is_not_sent_twice():
    router = DeadbandRouter()
    channel = RecordingChannel()
    router.route(bottle("P2"), {"agent": channel})
    router.flush_p2_batch({"agent": channel})
    router.flush_p2_batch({"agent": channel})
    assert len(channel.sent) == 1


def test_p2_is_fanned_out_to_every_route():
    router = DeadbandRouter()
    first, second = RecordingChannel(), RecordingChannel()
    router.route(bottle("P2"), {"a": first, "b": second})
    router.flush_p2_batch({"a": first, "b": second})
    assert len(first.sent) == 1
    assert len(second.sent) == 1


def test_send_errors_are_dropped_not_raised():
    router = DeadbandRouter()
    router.route(bottle("P0"), {"agent": ExplodingChannel()})
    router.route(bottle("P1"), {"agent": ExplodingChannel()})
    router.tick({"agent": ExplodingChannel()})
    router.route(bottle("P2"), {"agent": ExplodingChannel()})
    router.flush_p2_batch({"agent": ExplodingChannel()})


def test_empty_route_table_is_a_no_op():
    router = DeadbandRouter()
    router.route(bottle("P0"), {})
    router.tick({})
    router.flush_p2_batch({})
