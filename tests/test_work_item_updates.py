"""Exercise MCP work-item updates through the SDK's HTTP boundary."""

import asyncio
import json
from types import SimpleNamespace

import pytest
from fastmcp import FastMCP
from plane import PlaneClient

from plane_mcp.tools import work_items


@pytest.fixture
def work_item_server(monkeypatch):
    client = PlaneClient(base_url="https://plane.example.test", api_key="test-key")
    state = {
        "id": "issue-1",
        "name": "original",
        "assignees": ["user-1"],
        "labels": ["label-1"],
        "parent": "parent-1",
    }
    requests = []

    def response(data):
        return SimpleNamespace(
            status_code=200,
            content=json.dumps(data).encode(),
            headers={"content-type": "application/json"},
            json=lambda: data,
        )

    def get(url, **kwargs):
        expanded = {
            **state,
            "assignees": [{"id": user_id} for user_id in state["assignees"]],
            "labels": [{"id": label_id, "name": label_id} for label_id in state["labels"]],
        }
        return response(expanded)

    def patch(url, **kwargs):
        payload = kwargs["json"]
        requests.append(payload)
        state.update(payload)
        return response(state.copy())

    monkeypatch.setattr(client.work_items.session, "get", get)
    monkeypatch.setattr(client.work_items.session, "patch", patch)
    monkeypatch.setattr(work_items, "get_plane_client_context", lambda: (client, "space"))
    mcp = FastMCP("test")
    work_items.register_work_item_tools(mcp, supports_pql=False)
    tools = {tool.name: tool.fn for tool in asyncio.run(mcp.list_tools())}
    return tools, state, requests


@pytest.mark.parametrize(
    ("arguments", "expected"),
    [
        ({"name": "renamed"}, {"name": "renamed"}),
        ({"point": 0}, {"point": 0}),
        ({"sort_order": 0.0}, {"sort_order": 0.0}),
        ({"is_draft": False}, {"is_draft": False}),
        ({"assignees": []}, {"assignees": []}),
        ({"labels": []}, {"labels": []}),
        ({"description_stripped": "text"}, {"description_html": "<p>text</p>"}),
    ],
)
def test_update_work_item_sends_only_supplied_fields(work_item_server, arguments, expected):
    tools, state, requests = work_item_server

    tools["update_work_item"](project_id="project-1", work_item_id="issue-1", **arguments)

    assert requests == [expected]
    assert state["parent"] == "parent-1"
    if "assignees" not in expected:
        assert state["assignees"] == ["user-1"]
    if "labels" not in expected:
        assert state["labels"] == ["label-1"]


@pytest.mark.parametrize(
    ("tool", "arguments", "field", "expected"),
    [
        ("manage_work_item_assignee", {"add_user_id": "user-2"}, "assignees", ["user-1", "user-2"]),
        ("manage_work_item_assignee", {"remove_user_id": "user-1"}, "assignees", []),
        ("manage_work_item_label", {"add_label_id": "label-2"}, "labels", ["label-1", "label-2"]),
        ("manage_work_item_label", {"remove_label_id": "label-1"}, "labels", []),
    ],
)
def test_manage_work_item_members_preserves_other_fields(work_item_server, tool, arguments, field, expected):
    tools, state, requests = work_item_server

    tools[tool](project_id="project-1", work_item_id="issue-1", **arguments)

    assert requests == [{field: expected}]
    assert state[field] == expected
    assert state["parent"] == "parent-1"
    other = "labels" if field == "assignees" else "assignees"
    assert state[other] == ["label-1" if other == "labels" else "user-1"]
