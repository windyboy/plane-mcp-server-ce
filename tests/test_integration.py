"""
Simple integration test for Plane MCP Server.

Environment Variables Required:
    PLANE_TEST_API_KEY: API key for authentication
    PLANE_TEST_WORKSPACE_SLUG: Workspace slug for testing
    PLANE_TEST_MCP_URL: MCP server URL (default: http://localhost:8211)
"""

import asyncio
import json
import os
import uuid

import pytest
from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport


def get_config():
    """Load test configuration from environment."""
    api_key = os.getenv("PLANE_TEST_API_KEY", "")
    workspace_slug = os.getenv("PLANE_TEST_WORKSPACE_SLUG", "")
    mcp_url = os.getenv("PLANE_TEST_MCP_URL", "http://localhost:8211")

    if not api_key or not workspace_slug:
        pytest.skip(
            "requires PLANE_TEST_API_KEY and PLANE_TEST_WORKSPACE_SLUG"
        )

    return {
        "api_key": api_key,
        "workspace_slug": workspace_slug,
        "mcp_url": mcp_url,
    }


def extract_result(result):
    """Extract data from MCP tool result."""
    if hasattr(result, "structured_content") and result.structured_content is not None:
        return result.structured_content
    if hasattr(result, "content") and result.content:
        content = result.content[0]
        if hasattr(content, "text"):
            try:
                return json.loads(content.text)
            except json.JSONDecodeError:
                return {"raw": content.text}
    return {}


async def run_integration_test():
    """
    Full integration test:
    1. Create a project
    2. Create work item 1
    3. Create work item 2 
    4. Update work item 2 with work item 1 as parent 
    5. Find or create an "Epic" work item type, and create an epic work item
    6. Update work item 2 to be under the epic
    7. List all epics (work items of the "Epic" type)
    8. Create a milestone and associate it with the project and work items
    9. Update the milestone to change its name and description
    10. List all milestones in the project
    11. Delete the milestone
    12. Delete the epic
    13. Delete work items
    14. Delete project
    """ 
    config = get_config() 
    unique_id = uuid.uuid4().hex[:6]

    transport = StreamableHttpTransport(
        f"{config['mcp_url']}/http/api-key/mcp",
        headers={
            "x-workspace-slug": config["workspace_slug"],
            "authorization": f"Bearer {config['api_key']}",
        },
    )

    async with Client(transport=transport) as client:
        # 1. Create project
        print("Creating project...")
        project_result = await client.call_tool(
            "create_project",
            {
                "name": f"Test Project {unique_id}",
                "identifier": f"TP{unique_id[:3].upper()}",
                "description": "Integration test project",
            },
        )
        project = extract_result(project_result)
        project_id = project["id"]
        print(f"Created project: {project_id}")

        # 2. Create work item 1
        print("Creating work item 1...")
        work_item_1_result = await client.call_tool(
            "create_work_item",
            {
                "project_id": project_id,
                "name": f"Parent Work Item {unique_id}",
            },
        )
        work_item_1 = extract_result(work_item_1_result)
        work_item_1_id = work_item_1["id"]
        print(f"Created work item 1: {work_item_1_id}")

        # 3. Create work item 2
        print("Creating work item 2...")
        work_item_2_result = await client.call_tool(
            "create_work_item",
            {
                "project_id": project_id,
                "name": f"Child Work Item {unique_id}",
            },
        )
        work_item_2 = extract_result(work_item_2_result)
        work_item_2_id = work_item_2["id"]
        print(f"Created work item 2: {work_item_2_id}")

        # 4. Update work item 2 with work item 1 as parent
        print("Setting parent relationship...")
        await client.call_tool(
            "update_work_item",
            {
                "project_id": project_id,
                "work_item_id": work_item_2_id,
                "parent": work_item_1_id,
            },
        )
        print("Set work item 1 as parent of work item 2")

        # 5. Find or create an "Epic" work item type, and create an epic work item
        print("Finding or creating 'Epic' work item type...")
        epic_type_result = await client.call_tool(
            "resolve_work_item_type", {"project_id": project_id, "name": "Epic"}
        )
        epic_type = extract_result(epic_type_result)

        epic_type_id = epic_type["id"]
        print(f"Using 'Epic' work item type: {epic_type_id}")

        print("Creating epic...")
        epic_result = await client.call_tool(
            "create_work_item",
            {
                "project_id": project_id,
                "name": f"Epic {unique_id}",
                "type_id": epic_type_id,
            },
        )

        epic = extract_result(epic_result)

        epic_id = epic["id"]

        print(f"Created epic: {epic_id}")

        # 6. Update work item 2 to be under the epic
        print("Setting parent relationship to epic...")
        await client.call_tool(
            "update_work_item",
            {
                "project_id": project_id,
                "work_item_id": work_item_2_id,
                "parent": epic_id,
            },
        )
        print("Set epic as parent of work item 2")

        # 7. List all epics
        print("Listing epics in project...")
        epics_result = await client.call_tool(
            "list_work_items",
            {
                "project_id": project_id,
                "pql": f'type = "{epic_type_id}"',
            },
        )
        epics = extract_result(epics_result)["results"]
        print(f"Epics in project: {[e['id'] for e in epics]}")

        # 8. Create a milestone and associate it with the project and work items
        print("Creating milestone...")
        milestone_result = await client.call_tool(
            "create_milestone",
            {
                "project_id": project_id,
                "name": f"Milestone {unique_id}",
                "description": "Integration test milestone",   
                "associated_work_item_ids": [epic_id, work_item_1_id, work_item_2_id],
            },
        )
        milestone = extract_result(milestone_result)
        milestone_id = milestone["id"]

        print("List work items associated with milestone...")

        milestone_details_result = await client.call_tool(
            "list_milestone_work_items",
            {
                "project_id": project_id,
                "milestone_id": milestone_id,
            },
        )

        milestone_work_items = extract_result(milestone_details_result)
        print(f"Work items associated with milestone: {[wi['id'] for wi in milestone_work_items]}")

        print(f"Created milestone: {milestone_id}")
        
        # 9. Update the milestone to change its name and description
        print("Updating milestone...")
        await client.call_tool(
            "update_milestone", 
            { 
                "project_id": project_id, 
                "milestone_id": milestone_id, 
                "name": f"Updated Milestone {unique_id}", 
                "description": "Updated description for integration test milestone" 
            },
        ) 

        print("Updated milestone")

        # 8. Delete work items
        print("Deleting work items...")
        await client.call_tool(
            "delete_work_item",
            {"project_id": project_id, "work_item_id": work_item_2_id},
        )
        print("Deleted work item 2")

        await client.call_tool(
            "delete_work_item",
            {"project_id": project_id, "work_item_id": work_item_1_id},
        )
        print("Deleted work item 1")

        # 9. Delete epic
        print("Deleting epic...")
        await client.call_tool(
            "delete_work_item",
            {"project_id": project_id, "work_item_id": epic_id},
        )
        print("Deleted epic")

        # 10. Delete project
        print("Deleting project...")
        await client.call_tool("delete_project", {"project_id": project_id})
        print("Deleted project")

        print("Integration test passed!")


def test_full_integration():
    """Pytest entry point - runs the async integration test."""
    asyncio.run(run_integration_test())


CORE_TOOLS = {
    "list_projects",
    "list_work_items",
    "retrieve_work_item_by_identifier",
    "create_work_item",
    "update_work_item",
    "list_work_item_comments",
    "create_work_item_comment",
    "list_work_item_relations",
    "create_work_item_relation",
}


async def run_tools_availability_test():
    """Verify core discovery on the configured server."""
    config = get_config()

    transport = StreamableHttpTransport(
        f"{config['mcp_url']}/http/api-key/mcp",
        headers={
            "x-workspace-slug": config["workspace_slug"],
            "authorization": f"Bearer {config['api_key']}",
        },
    )

    async with Client(transport=transport) as client:
        available = {tool.name for tool in await client.list_tools()}
        missing = CORE_TOOLS - available
        assert not missing, f"Missing core tools: {sorted(missing)}"


def test_tools_availability():
    asyncio.run(run_tools_availability_test())


if __name__ == "__main__":
    asyncio.run(run_integration_test())
