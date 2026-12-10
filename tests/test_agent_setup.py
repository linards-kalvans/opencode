from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
AGENT_FILES = {
    "research-quick": ROOT / "agents" / "research-quick.md",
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
SPECIALIST_STAGE_PATHS = {
    "data-profiler": '"analysis/*/profile/**": allow',
    "stats-researcher": '"analysis/*/stats/**": allow',
    "feature-engineer": '"analysis/*/features/**": allow',
    "model-trainer": '"analysis/*/models/**": allow',
    "report-writer": '"analysis/*/reports/**": allow',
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
        ("research-quick", "primary"),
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


def test_default_agent_is_dev_lead() -> None:
    config = load_config()
    assert config["default_agent"] == "dev-lead"
    assert config["agent"]["pm-arch"]["mode"] == "primary"
    assert config["websearch"]["provider"] == "tavily"


def test_opencode_registers_research_lead() -> None:
    config = load_config()
    research_lead = config["agent"]["research-lead"]
    assert research_lead["mode"] == "primary"
    assert "description" in research_lead
    assert "prompt" in research_lead or AGENT_FILES["research-lead"].exists()


def test_research_lead_permissions_are_scoped() -> None:
    config = load_config()
    permission = config["agent"]["research-lead"]["permission"]
    assert permission["bash"]["*"] == "allow"
    assert permission["edit"] == "allow"
    assert permission["task"]["*"] == "deny"
    for agent_name in [
        "data-profiler",
        "stats-researcher",
        "feature-engineer",
        "model-trainer",
        "report-writer",
        "recovery",
    ]:
        assert permission["task"][agent_name] == "allow"


def test_specialists_have_pre_authorized_edits_and_stage_instructions() -> None:
    for agent_name, stage_rule in SPECIALIST_STAGE_PATHS.items():
        text = read_text(AGENT_FILES[agent_name])
        assert "  edit: allow" in text
        stage = stage_rule.split("/")[2]
        assert f"analysis/<task-slug>/{stage}/" in text


def test_specialists_have_open_read_and_discovery_permissions() -> None:
    for agent_name in SPECIALIST_STAGE_PATHS:
        text = read_text(AGENT_FILES[agent_name])
        for permission in [
            "read: allow",
            "glob: allow",
            "grep: allow",
            "list: allow",
        ]:
            assert permission in text, f"{permission} missing in {agent_name}"


def test_data_profiler_bash_default_deny_precedes_explicit_allows() -> None:
    text = read_text(AGENT_FILES["data-profiler"])
    bash_start = text.index("  bash:")
    bash_default_deny = text.index('"*": deny', bash_start)

    for command in [
        "python *",
        "uv *",
        "pytest *",
        "duckdb *",
        "ls *",
        "cat *",
        "head *",
        "tail *",
        "wc *",
        "grep *",
        "find *",
    ]:
        allow_rule = text.index(f'"{command}": allow')
        assert bash_start < bash_default_deny < allow_rule
    assert "python -m jupyter nbconvert --execute" in text


def test_home_directory_access_is_pre_authorized() -> None:
    permission = load_config()["permission"]
    assert permission["read"] == "allow"
    assert permission["edit"] == "allow"
    assert permission["webfetch"] == "allow"
    assert permission["websearch"] == "allow"
    assert permission["external_directory"] == {
        "*": "ask",
        "/home/linards": "allow",
        "/home/linards/**": "allow",
        "/data/applications/home/linards": "allow",
        "/data/applications/home/linards/**": "allow",
        "/tmp": "allow",
        "/tmp/*": "allow",
        "/tmp/**": "allow",
    }
    for agent_name in ["pm-arch", "research-quick", "research-lead"]:
        assert load_config()["agent"][agent_name]["permission"]["edit"] == "allow"
    scoped_delivery_agents = {"acceptance-engineer", "delivery-engineer", "functional-evaluator"}
    for path in (ROOT / "agents").glob("*.md"):
        if path.stem not in scoped_delivery_agents:
            assert "external_directory:" not in read_text(path)
    assert "  edit: deny" in read_text(ROOT / "agents" / "code-reviewer.md")


def test_specialists_define_blocked_handoffs_and_evidence() -> None:
    for agent_name in SPECIALIST_STAGE_PATHS:
        text = read_text(AGENT_FILES[agent_name])
        assert "canonical `status: blocked` handoff" in text
        assert "evidence" in text


def test_stats_uses_locked_plan_not_same_session_preregistration() -> None:
    text = read_text(AGENT_FILES["stats-researcher"])
    assert "lock the analysis plan before execution" in text
    assert "external timestamped approval" in text


def test_feature_and_model_prompts_define_pipeline_handoff() -> None:
    assert "pipeline interface artifact" in read_text(AGENT_FILES["feature-engineer"])
    assert "Do not recreate preprocessing" in read_text(AGENT_FILES["model-trainer"])


def test_model_trainer_uses_structure_aware_evaluation() -> None:
    text = read_text(AGENT_FILES["model-trainer"])
    assert "random or stratified cross-validation" in text
    assert "temporal, grouped, or repeated-measure data" in text
    assert "random-CV generalization" in text


def test_report_writer_allows_research_lead_context_citation() -> None:
    text = read_text(AGENT_FILES["report-writer"])
    assert "(research-lead.requirements)" in text
    assert "handoff field and evidence item" in text
    assert "data-profiler.evidence[1]" in text


def test_agents_md_documents_boundaries_and_worktrees() -> None:
    text = read_text(DOC_FILES["AGENTS"])
    assert "research-lead" in text
    assert "data-profiler" in text
    assert "scikit-learn" in text
    assert "deep learning" in text
    assert "git worktree" in text


def test_handoff_contract_defines_status_and_evidence() -> None:
    text = read_text(DOC_FILES["handoff"])
    for required_text in [
        "summary",
        "assumptions",
        "methods",
        "key_findings",
        "artifacts",
        "risks",
        "recommended_next_steps",
        "Canonical output YAML",
        "`status`",
        "`completed`",
        "`blocked`",
        "`evidence`",
        "`command`",
        "`stdout_location`",
    ]:
        assert required_text in text


def test_example_prompts_cover_all_agents() -> None:
    text = read_text(DOC_FILES["prompts"])
    for agent_name in AGENT_FILES:
        assert agent_name in text, f"missing example prompt for {agent_name}"


def test_research_modes_use_requested_models_and_delegation_boundaries() -> None:
    config = load_config()
    for name in ["research-quick", "research-lead"]:
        agent = config["agent"][name]
        assert agent["mode"] == "primary"
        expected = "openai/gpt-6.2-sol" if name == "research-lead" else "openai/gpt-6.1-terra"
        assert agent["model"] == expected
        assert parse_frontmatter(AGENT_FILES[name])["model"] == agent["model"]
        assert agent["prompt"] == "{file:./agents/" + name + ".md}"
        assert agent["permission"]["gpd-*"] == "deny"
    quick_permission = config["agent"]["research-quick"]["permission"]
    assert quick_permission["task"] == {"*": "deny"}
    assert quick_permission["bash"] == "allow"
    for name in SPECIALIST_STAGE_PATHS:
        assert parse_frontmatter(AGENT_FILES[name])["model"].startswith("opencode-go/")


def test_deep_research_defines_supervised_milestones() -> None:
    lead = read_text(AGENT_FILES["research-lead"])
    assert "analysis/<task-slug>/progress.md" in lead
    assert "Task may block until completion" in lead
    assert "Independently verify decisive results" in lead
    assert "Incorporate user corrections" in lead
    assert "without sign-off" in lead
    contract = read_text(DOC_FILES["handoff"])
    assert "## Deep-research milestone protocol" in contract
    assert "stage-local `checkpoint.md`" in contract
    for name in SPECIALIST_STAGE_PATHS:
        assert "deep-research milestone protocol" in read_text(AGENT_FILES[name])
