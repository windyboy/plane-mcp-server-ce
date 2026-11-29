"""Tools for Plane MCP Server."""

import os
from collections.abc import Callable

from fastmcp import FastMCP

from plane_mcp.app_session import session_auth_available
from plane_mcp.middleware import PlaneToolVisibilityMiddleware
from plane_mcp.tools.cycles import register_cycle_tools
from plane_mcp.tools.initiatives import register_initiative_tools
from plane_mcp.tools.intake import register_intake_tools
from plane_mcp.tools.labels import register_label_tools
from plane_mcp.tools.milestones import register_milestone_tools
from plane_mcp.tools.modules import register_module_tools
from plane_mcp.tools.pages import register_page_tools
from plane_mcp.tools.pql import register_pql_tools
from plane_mcp.tools.projects import register_project_tools
from plane_mcp.tools.roles import register_role_tools
from plane_mcp.tools.states import register_state_tools
from plane_mcp.tools.users import register_user_tools
from plane_mcp.tools.work_item_activities import register_work_item_activity_tools
from plane_mcp.tools.work_item_attachments import register_work_item_attachment_tools
from plane_mcp.tools.work_item_comments import register_work_item_comment_tools
from plane_mcp.tools.work_item_links import register_work_item_link_tools
from plane_mcp.tools.work_item_properties import register_work_item_property_tools
from plane_mcp.tools.work_item_relation_definitions import register_work_item_relation_definition_tools
from plane_mcp.tools.work_item_relations import register_work_item_relation_tools
from plane_mcp.tools.work_item_types import register_work_item_type_tools
from plane_mcp.tools.work_items import register_work_item_tools
from plane_mcp.tools.work_logs import register_work_log_tools
from plane_mcp.tools.workspaces import register_workspace_tools

# These endpoints have no equivalent on Plane Community Edition (neither the
# public /api/v1 API nor the internal app API).  Keeping them out of MCP
# discovery is more useful than exposing tools that can only return a 404.
# See CE_COMPAT.md for the endpoint-by-endpoint evidence.
CE_UNAVAILABLE_TOOLS = frozenset(
    {
        "get_features",
        "update_workspace_features",
        "update_project_features",
        "get_project_worklog_summary",
        "get_project_estimate",
        "list_project_estimate_points",
        "create_project_estimate",
        "update_project_estimate",
        "delete_project_estimate",
        "link_estimate_to_project",
        "create_project_estimate_points",
        "update_project_estimate_point",
        "delete_project_estimate_point",
        "count_work_items",
        "remove_work_item_relation",
        "list_work_item_relation_definitions",
        "create_work_item_relation_definition",
        "update_work_item_relation_definition",
        "delete_work_item_relation_definition",
        "list_work_logs",
        "create_work_log",
        "update_work_log",
        "delete_work_log",
        "list_initiatives",
        "create_initiative",
        "retrieve_initiative",
        "update_initiative",
        "delete_initiative",
        "list_initiative_projects",
        "manage_initiative_projects",
        "list_milestones",
        "create_milestone",
        "retrieve_milestone",
        "update_milestone",
        "delete_milestone",
        "manage_milestone_work_items",
        "list_milestone_work_items",
        "list_roles",
        "retrieve_role",
        # Work-item<->page links do not exist on CE (no app route either).
        "attach_page_to_work_item",
        "list_work_item_pages",
        "detach_page_from_work_item",
        "list_work_item_types",
        "create_work_item_type",
        "import_work_item_types_to_project",
        "resolve_work_item_type",
        "retrieve_work_item_type",
        "update_work_item_type",
        "delete_work_item_type",
        "get_work_item_property_value",
        "set_work_item_property_value",
        "delete_work_item_property_value",
    }
)

# These capabilities exist on CE but only via the internal *app* API, which needs
# a browser session (BaseSessionAuthentication) and rejects a PAT with 401.  They
# are hidden on CE by default, and exposed only when app-session credentials are
# configured (PLANE_SESSION_EMAIL/PASSWORD or PLANE_SESSION_COOKIE), in which case
# the tools route through plane_mcp.app_session.  See CE_COMPAT.md.
CE_SESSION_TOOLS = frozenset(
    {
        "manage_work_item_archive",
        "list_archived_work_items",
    }
)

# Pages are exposed through the ``page(action=...)`` resource tool. The previous
# per-operation names remain callable as compatibility aliases but are hidden
# from discovery by PlaneToolVisibilityMiddleware — mirroring the official
# Plane MCP migration, where old tool names stay invokable while undiscoverable.
PAGE_ALIAS_TOOLS = frozenset(
    {
        "list_pages",
        "retrieve_page",
        "create_page",
        "update_page",
        "update_page_content",
        "archive_page",
        "unarchive_page",
        "delete_page",
    }
)
PAGE_RESOURCE_TOOL = "page"

# Tools for day-to-day work on existing projects. Edition and session checks
# still determine which of these are available on the current server.
CORE_DISCOVERY_TOOLS = frozenset(
    {
        "get_me",
        "list_projects",
        "get_project_members",
        "list_states",
        "list_labels",
        "list_work_items",
        "search_work_items",
        "retrieve_work_item",
        "retrieve_work_item_by_identifier",
        "create_work_item",
        "update_work_item",
        "manage_work_item_assignee",
        "manage_work_item_label",
        "list_work_item_comments",
        "create_work_item_comment",
        "list_work_item_relations",
        "create_work_item_relation",
        PAGE_RESOURCE_TOOL,
    }
)


def _discovery_filter(*, ce_mode: bool, has_session: bool) -> Callable[[str], bool]:
    profile = os.getenv("PLANE_MCP_TOOL_PROFILE", "").strip().lower() or ("core" if ce_mode else "full")
    hidden = PAGE_ALIAS_TOOLS
    if ce_mode and not has_session:
        hidden = hidden | {PAGE_RESOURCE_TOOL}

    if profile == "full":
        return lambda name: name not in hidden
    if profile == "core":
        visible = CORE_DISCOVERY_TOOLS - hidden
        if not ce_mode:
            visible = visible | {"delete_work_item", "get_pql_reference", "resolve_work_item_type"}
        return lambda name: name in visible
    raise ValueError("PLANE_MCP_TOOL_PROFILE must be 'full' or 'core'")


def register_tools(mcp: FastMCP, *, ce_mode: bool) -> None:
    """Register tools and configure discovery for the selected edition."""
    has_session = ce_mode and session_auth_available()
    mcp.add_middleware(PlaneToolVisibilityMiddleware(_discovery_filter(ce_mode=ce_mode, has_session=has_session)))

    register_project_tools(mcp)
    register_work_item_tools(mcp, supports_pql=not ce_mode)
    register_work_item_activity_tools(mcp)
    register_work_item_attachment_tools(mcp)
    register_work_item_comment_tools(mcp)
    register_work_item_link_tools(mcp)
    register_work_item_relation_definition_tools(mcp)
    register_work_item_relation_tools(mcp)
    register_work_log_tools(mcp)
    register_cycle_tools(mcp)
    register_user_tools(mcp)
    register_module_tools(mcp)
    register_initiative_tools(mcp)
    register_intake_tools(mcp)
    register_label_tools(mcp)
    register_page_tools(mcp)
    register_work_item_property_tools(mcp)
    register_work_item_type_tools(mcp)
    register_state_tools(mcp)
    register_workspace_tools(mcp)
    register_milestone_tools(mcp)
    register_role_tools(mcp)
    register_pql_tools(mcp)

    if ce_mode:
        unavailable = CE_UNAVAILABLE_TOOLS if has_session else CE_UNAVAILABLE_TOOLS | CE_SESSION_TOOLS
        for tool_name in unavailable:
            mcp.local_provider.remove_tool(tool_name)
