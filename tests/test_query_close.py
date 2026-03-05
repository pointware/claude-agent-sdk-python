"""Tests for Query.close() cross-task safety."""

from unittest.mock import AsyncMock, Mock

import pytest

from claude_agent_sdk._internal.query import Query


class _FakeCancelScope:
    def __init__(self):
        self.cancel = Mock()


class _FakeTaskGroup:
    def __init__(self, error: Exception | None = None):
        self.cancel_scope = _FakeCancelScope()
        self._error = error

    async def __aexit__(self, exc_type, exc, tb):
        if self._error:
            raise self._error


@pytest.mark.anyio
async def test_close_ignores_cross_task_runtimeerror_and_closes_transport():
    transport = AsyncMock()
    query = Query(transport=transport, is_streaming_mode=True)
    query._tg = _FakeTaskGroup(
        RuntimeError("Attempted to exit cancel scope in a different task")
    )

    await query.close()

    query._tg = None
    transport.close.assert_awaited_once()


@pytest.mark.anyio
async def test_close_propagates_unexpected_runtimeerror_but_closes_transport():
    transport = AsyncMock()
    query = Query(transport=transport, is_streaming_mode=True)
    query._tg = _FakeTaskGroup(RuntimeError("unexpected task group error"))

    with pytest.raises(RuntimeError, match="unexpected task group error"):
        await query.close()

    transport.close.assert_awaited_once()
