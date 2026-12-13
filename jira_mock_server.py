"""
Mock Jira MCP server (in-memory, no real Jira needed).

Install:  pip install "mcp[cli]"
Run:      python jira_mock_server.py
Inspect:  mcp dev jira_mock_server.py
"""

from datetime import datetime, timezone
from typing import Optional
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("cohort4-marks")

# --------------------------------------------------------------------------
# In-memory data
# --------------------------------------------------------------------------

STATUS_TRANSITIONS = {
    "To Do": ["In Progress"],
    "In Progress": ["To Do", "In Review", "Done"],
    "In Review": ["In Progress", "Done"],
    "Done": ["To Do"],
}
PRIORITIES = ["Lowest", "Low", "Medium", "High", "Highest"]
ISSUE_TYPES = ["Task", "Bug", "Story", "Epic"]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


ISSUES: dict[str, dict] = {
    "PROJ-1": {
        "key": "PROJ-1",
        "project": "PROJ",
        "summary": "Login page throws 500 on empty password",
        "description": "Submitting the login form with an empty password returns a server error.",
        "type": "Bug",
        "status": "To Do",
        "priority": "High",
        "assignee": "alice",
        "reporter": "bob",
        "labels": ["auth", "backend"],
        "comments": [],
        "created": "2026-12-01T09:00:00+00:00",
        "updated": "2026-12-01T09:00:00+00:00",
    },
    "PROJ-2": {
        "key": "PROJ-2",
        "project": "PROJ",
        "summary": "Add dark mode toggle to settings",
        "description": "Users want a dark theme option in the settings page.",
        "type": "Story",
        "status": "In Progress",
        "priority": "Medium",
        "assignee": "bob",
        "reporter": "carol",
        "labels": ["frontend", "ux"],
        "comments": [
            {
                "id": 1,
                "author": "carol",
                "body": "Design mockups are attached to the epic.",
                "created": "2026-12-03T14:30:00+00:00",
            }
        ],
        "created": "2026-12-02T10:15:00+00:00",
        "updated": "2026-12-03T14:30:00+00:00",
    },
    "PROJ-3": {
        "key": "PROJ-3",
        "project": "PROJ",
        "summary": "Upgrade Postgres to v16",
        "description": "Plan and execute the database upgrade during the maintenance window.",
        "type": "Task",
        "status": "Done",
        "priority": "Low",
        "assignee": "alice",
        "reporter": "alice",
        "labels": ["infra"],
        "comments": [],
        "created": "2026-11-20T08:00:00+00:00",
        "updated": "2026-12-05T17:45:00+00:00",
    },
}

_counters: dict[str, int] = {"PROJ": 3}


def _get_issue(issue_key: str) -> dict:
    issue = ISSUES.get(issue_key.upper())
    if not issue:
        raise ValueError(f"Issue {issue_key} does not exist")
    return issue


def _summary(issue: dict) -> dict:
    """Compact view used in search results."""
    return {
        "key": issue["key"],
        "summary": issue["summary"],
        "type": issue["type"],
        "status": issue["status"],
        "priority": issue["priority"],
        "assignee": issue["assignee"],
    }


# --------------------------------------------------------------------------
# Tools
# --------------------------------------------------------------------------


@mcp.tool()
def search_issues(
    project: Optional[str] = None,
    status: Optional[str] = None,
    assignee: Optional[str] = None,
    text: Optional[str] = None,
    max_results: int = 20,
) -> dict:
    """Search issues with simple filters (a lightweight stand-in for JQL).

    Args:
        project: Project key, e.g. "PROJ".
        status: Exact status, e.g. "To Do", "In Progress", "In Review", "Done".
        assignee: Assignee username.
        text: Case-insensitive substring matched against summary and description.
        max_results: Maximum number of issues to return.
    """
    results = []
    for issue in ISSUES.values():
        if project and issue["project"].lower() != project.lower():
            continue
        if status and issue["status"].lower() != status.lower():
            continue
        if assignee and (issue["assignee"] or "").lower() != assignee.lower():
            continue
        if text:
            haystack = f"{issue['summary']} {issue['description']}".lower()
            if text.lower() not in haystack:
                continue
        results.append(_summary(issue))

    return {"total": len(results), "issues": results[:max_results]}


@mcp.tool()
def get_issue(issue_key: str) -> dict:
    """Get full details of an issue, including comments.

    Args:
        issue_key: Issue key, e.g. "PROJ-1".
    """
    return _get_issue(issue_key)


@mcp.tool()
def create_issue(
    project: str,
    summary: str,
    description: str = "",
    issue_type: str = "Task",
    priority: str = "Medium",
    assignee: Optional[str] = None,
    labels: Optional[list[str]] = None,
) -> dict:
    """Create a new issue.

    Args:
        project: Project key, e.g. "PROJ".
        summary: Short title of the issue.
        description: Longer description.
        issue_type: One of Task, Bug, Story, Epic.
        priority: One of Lowest, Low, Medium, High, Highest.
        assignee: Username to assign the issue to.
        labels: Optional list of labels.
    """
    if issue_type not in ISSUE_TYPES:
        raise ValueError(f"issue_type must be one of {ISSUE_TYPES}")
    if priority not in PRIORITIES:
        raise ValueError(f"priority must be one of {PRIORITIES}")

    project = project.upper()
    _counters[project] = _counters.get(project, 0) + 1
    key = f"{project}-{_counters[project]}"
    now = _now()

    issue = {
        "key": key,
        "project": project,
        "summary": summary,
        "description": description,
        "type": issue_type,
        "status": "To Do",
        "priority": priority,
        "assignee": assignee,
        "reporter": "mock-user",
        "labels": labels or [],
        "comments": [],
        "created": now,
        "updated": now,
    }
    ISSUES[key] = issue
    return {"created": True, "issue": issue}


@mcp.tool()
def transition_issue(issue_key: str, new_status: str) -> dict:
    """Move an issue to a new status, following the workflow rules.

    Allowed transitions:
      To Do -> In Progress
      In Progress -> To Do | In Review | Done
      In Review -> In Progress | Done
      Done -> To Do

    Args:
        issue_key: Issue key, e.g. "PROJ-1".
        new_status: Target status.
    """
    issue = _get_issue(issue_key)
    current = issue["status"]
    allowed = STATUS_TRANSITIONS[current]

    match = next((s for s in allowed if s.lower() == new_status.lower()), None)
    if not match:
        raise ValueError(
            f"Cannot move {issue['key']} from '{current}' to '{new_status}'. "
            f"Allowed: {allowed}"
        )

    issue["status"] = match
    issue["updated"] = _now()
    return {"key": issue["key"], "from": current, "to": match}


@mcp.tool()
def add_comment(issue_key: str, body: str, author: str = "mock-user") -> dict:
    """Add a comment to an issue.

    Args:
        issue_key: Issue key, e.g. "PROJ-1".
        body: Comment text.
        author: Username of the commenter.
    """
    issue = _get_issue(issue_key)
    comment = {
        "id": len(issue["comments"]) + 1,
        "author": author,
        "body": body,
        "created": _now(),
    }
    issue["comments"].append(comment)
    issue["updated"] = comment["created"]
    return {"key": issue["key"], "comment": comment}


if __name__ == "__main__":
    mcp.run()  # stdio transport
