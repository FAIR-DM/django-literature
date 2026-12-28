"""Tests that the Demo workflow runs the commands the documentation lists.

The workflow skips ``npm install`` and ``mvp_tailwind build`` and serves with
``--noreload`` on purpose: the walk reads no stylesheet. Every other command is the
documented one, in the documented order (FS-018 US-5 scenario 1, US-1 scenario 1).
"""

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "demo.yml"
DOCUMENTED_IN = {
    "docs/ui/installation.md": "Try the demo project",
    "docs/contributing/development-environment.md": "Run the demo project",
}
MANAGE_COMMAND_RE = re.compile(r"manage\.py\s+(?P<command>[a-z_]+)")
SKIPPED_BY_THE_WORKFLOW = {"mvp_tailwind"}


def manage_commands(text):
    """Return the ``manage.py`` subcommands in *text*, in order."""
    return [match.group("command") for match in MANAGE_COMMAND_RE.finditer(text)]


def section(path, heading):
    """Return the text under *heading* in a Markdown file, up to the next heading."""
    text = (REPO_ROOT / path).read_text(encoding="utf-8")
    start = re.search(rf"^#+ {re.escape(heading)}\s*$", text, re.MULTILINE)
    assert start, f"{path} has no section {heading!r}"
    following = re.search(r"^#+ ", text[start.end() :], re.MULTILINE)
    return (
        text[start.end() : start.end() + following.start()]
        if following
        else text[start.end() :]
    )


class TestDemoWorkflowFollowsTheDocumentation:
    @pytest.mark.parametrize("path", DOCUMENTED_IN)
    def test_every_command_the_workflow_runs_is_documented_in_the_same_order(
        self, path
    ):
        workflow = manage_commands(WORKFLOW.read_text(encoding="utf-8"))
        documented = manage_commands(section(path, DOCUMENTED_IN[path]))
        documented = [c for c in documented if c not in SKIPPED_BY_THE_WORKFLOW]

        assert workflow == documented

    @pytest.mark.parametrize("path", DOCUMENTED_IN)
    def test_the_documentation_lists_the_commands_the_workflow_depends_on(self, path):
        documented = manage_commands(section(path, DOCUMENTED_IN[path]))

        assert {"migrate", "seed_demo", "runserver"} <= set(documented)
