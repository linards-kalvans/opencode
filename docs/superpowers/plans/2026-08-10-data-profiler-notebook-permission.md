# Data Profiler Notebook Permission Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Permit the Data Profiler to execute profiling notebooks while keeping its Bash policy deny-by-default.

**Architecture:** OpenCode resolves matching Bash permissions by the last matching rule. The agent frontmatter therefore places the catch-all deny before command-specific allows, which override it only for approved commands. A static test asserts that order and an instruction identifies the approved notebook-execution command.

**Tech Stack:** Markdown YAML frontmatter, pytest.

---

### Task 1: Guard the notebook-execution permission contract

**Files:**
- Modify: `tests/test_agent_setup.py`
- Modify: `agents/data-profiler.md`

- [ ] Add a failing pytest assertion that the catch-all `"*": deny` appears after `bash:` and before every explicit Bash allow, and that the agent text includes `python -m jupyter nbconvert --execute`.
- [ ] Run `pytest tests/test_agent_setup.py::test_data_profiler_bash_default_deny_precedes_explicit_allows -q`; it must fail because the notebook execution instruction does not yet exist, while the deny-before-allows condition already holds.
- [ ] Keep the catch-all Bash deny before the existing explicit allows. Add the approved notebook execution instruction without adding new command permissions.
- [ ] Rerun the focused test; it must pass.

### Task 2: Validate the scoped configuration change

**Files:**
- Modify: none

- [ ] Run `pytest tests/test_agent_setup.py -q`. The new regression test must pass; report the approved unrelated Research Lead shell-policy failure if it remains.
- [ ] Run `python -m json.tool opencode.json >/dev/null` and `git diff --check`; both must exit successfully.
