"""Tests for stateless HTTP mode.

Verifies that the header HTTP app works correctly with stateless_http=True,
which prevents unbounded session accumulation in
StreamableHTTPSessionManager._server_instances.
"""

import asyncio

import httpx
import pytest

from plane_mcp.server import get_header_mcp


@pytest.fixture()
def header_mcp():
    """Build a header-auth MCP server."""
    return get_header_mcp()


class TestStatelessHttpHeader:
    """Verify header-auth HTTP app works in stateless mode."""

    def test_header_app_creates_with_stateless_flag(self, header_mcp):
        """http_app(stateless_http=True) should return a valid ASGI app."""
        app = header_mcp.http_app(stateless_http=True)
        assert app is not None

    def test_header_mcp_endpoint_responds(self, header_mcp):
        """The /mcp endpoint should accept POST requests in stateless mode."""
        app = header_mcp.http_app(stateless_http=True)

        async def initialize():
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
                return await client.post("/mcp", json={"jsonrpc": "2.0", "method": "initialize", "id": 1})

        response = asyncio.run(initialize())
        assert response.status_code in (401, 403)
