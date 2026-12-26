"""Tests for cocapn_protocol.channel."""

import pytest

from cocapn_protocol.channel import Channel, InMemoryChannel


def test_channel_is_abstract():
    with pytest.raises(TypeError):
        Channel()


def test_in_memory_channel_is_fifo():
    channel = InMemoryChannel()
    channel.send(b"one")
    channel.send(b"two")
    assert channel.receive() == b"one"
    assert channel.receive() == b"two"


def test_in_memory_channel_receive_on_empty_raises():
    channel = InMemoryChannel()
    with pytest.raises(IndexError):
        channel.receive()


def test_in_memory_channel_notifies_subscribers():
    channel = InMemoryChannel()
    seen = []
    channel.subscribe(seen.append)
    channel.send(b"payload")
    assert seen == [b"payload"]
    assert channel.receive() == b"payload"


def test_in_memory_channel_supports_multiple_subscribers():
    channel = InMemoryChannel()
    first, second = [], []
    channel.subscribe(first.append)
    channel.subscribe(second.append)
    channel.send(b"x")
    assert first == [b"x"]
    assert second == [b"x"]


def test_channel_requires_the_full_interface():
    """A partial implementation must not be instantiable."""

    class OnlySend(Channel):
        def send(self, msg):
            pass

    with pytest.raises(TypeError):
        OnlySend()
