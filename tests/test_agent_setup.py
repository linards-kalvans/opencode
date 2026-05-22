from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
AGENT_FILES = {
    "research-lead": ROOT / "agents" / "research-lead.md",
    "data-profiler": ROOT / "agents" / "data-profiler.md",
    "stats-researcher": ROOT / "agents" / "stats-researcher.md",
    "feature-engineer": ROOT / "agents" / "feature-engineer.md",
    "model-trainer": ROOT / "agents" / "model-trainer.md",
    "report-writer": ROOT / "agents" / "report-writer.md",
}
DOC_FILES = {
    "AGENTS": ROOT / "AGENTS.md",
    "milestones": ROOT / "docs" / "milestones.md",
    "handoff": ROOT / "docs" / "agent-contracts" / "data-analysis-handoff.md",
    "templates": ROOT / "docs" / "agent-contracts" / "report-templates.md",
    "prompts": ROOT / "docs" / "agent-contracts" / "example-prompts.md",
}


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def parse_frontmatter(path: Path) -> dict[str, str]:
    text = read_text(path)
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    assert match, f"missing frontmatter in {path.name}"
    data: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if not line.strip() or ":" not in line:
            continue
        key, value = line.split(":", 1)
        data[key.strip()] = value.strip()
    return data


def load_config() -> dict:
    return json.loads(read_text(ROOT / "opencode.json"))


def test_required_files_exist() -> None:
    missing = [str(path.relative_to(ROOT)) for path in [*AGENT_FILES.values(), *DOC_FILES.values()] if not path.exists()]
    assert not missing, f"missing files: {missing}"


@pytest.mark.parametrize(
    ("agent_name", "expected_mode"),
    [
        ("research-lead", "primary"),
        ("data-profiler", "subagent"),
        ("stats-researcher", "subagent"),
        ("feature-engineer", "subagent"),
        ("model-trainer", "subagent"),
        ("report-writer", "subagent"),
    ],
)
def test_agent_frontmatter(agent_name: str, expected_mode: str) -> None:
    frontmatter = parse_frontmatter(AGENT_FILES[agent_name])
    assert frontmatter.get("description"), f"description missing in {agent_name}"
    assert frontmatter.get("mode") == expected_mode
    assert frontmatter.get("model"), f"model missing in {agent_name}"


def test_opencode_registers_research_lead() -> None:
    config = load_config()
    research_lead = config["agent"]["research-lead"]
    assert research_lead["mode"] == "primary"
    assert "description" in research_lead
    assert "prompt" in research_lead or AGENT_FILES["research-lead"].exists()


def test_agents_md_documents_boundaries_and_worktrees() -> None:
    text = read_text(DOC_FILES["AGENTS"])
    assert "research-lead" in text
    assert "data-profiler" in text
    assert "scikit-learn" in text
    assert "deep learning" in text
    assert "git worktree" in text


def test_handoff_contract_has_required_sections() -> None:
    text = read_text(DOC_FILES["handoff"])
    for section in [
        "summary",
        "assumptions",
        "methods",
        "key_findings",
        "artifacts",
        "risks",
        "recommended_next_steps",
    ]:
        assert f"`{section}`" in text


def test_example_prompts_cover_all_agents() -> None:
    text = read_text(DOC_FILES["prompts"])
    for agent_name in AGENT_FILES:
        assert agent_name in text, f"missing example prompt for {agent_name}"
