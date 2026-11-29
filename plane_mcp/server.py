"""FastMCP server factories for the supported transports."""

from __future__ import annotations

from fastmcp import FastMCP

from plane_mcp.app_session import is_community_edition
from plane_mcp.auth import PlaneHeaderAuthProvider
from plane_mcp.instructions import CE_SERVER_INSTRUCTIONS, SERVER_INSTRUCTIONS
from plane_mcp.middleware import PlaneLoggingMiddleware
from plane_mcp.tools import register_tools


def _create_mcp(transport: str, *, auth: PlaneHeaderAuthProvider | None = None) -> FastMCP:
    ce_mode = is_community_edition()
    mcp = FastMCP(
        f"Plane MCP Server ({transport})",
        instructions=CE_SERVER_INSTRUCTIONS if ce_mode else SERVER_INSTRUCTIONS,
        auth=auth,
    )
    mcp.add_middleware(PlaneLoggingMiddleware())
    register_tools(mcp, ce_mode=ce_mode)
    return mcp


def get_header_mcp() -> FastMCP:
    return _create_mcp("header-http", auth=PlaneHeaderAuthProvider(required_scopes=["read", "write"]))


def get_stdio_mcp() -> FastMCP:
    return _create_mcp("stdio")
