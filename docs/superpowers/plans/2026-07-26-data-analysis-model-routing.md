# Data-Analysis Model Routing Implementation Plan

> **For agentic workers:** Execute inline in this session. User explicitly requested no TDD. This is a configuration-only change; validate configuration syntax and exact values instead.

**Goal:** Route data-analysis specialists to local Qwen or the selected OpenCode Go models while retaining GPT-5.6 for the research lead.

**Architecture:** Each agent stores its model assignment in YAML frontmatter. Change only that field in the five specialist files; leave prompts, permissions, sampling parameters, and pre-existing uncommitted changes intact.

**Tech Stack:** OpenCode agent Markdown configuration; JSON validation via Python.

---

### Task 1: Update specialist model frontmatter

**Files:**
- Modify: `agents/data-profiler.md:4`
- Modify: `agents/stats-researcher.md:4`
- Modify: `agents/feature-engineer.md:4`
- Modify: `agents/model-trainer.md:4`
- Modify: `agents/report-writer.md:4`

- [ ] **Step 1: Preserve data-profiler local routing**

Keep this existing frontmatter value unchanged:

```yaml
model: llamapcpp/qwen35-a3b
```

- [ ] **Step 2: Route statistics work to Go GLM**

Set this frontmatter value in `agents/stats-researcher.md`:

```yaml
model: opencode-go/glm-5.2
```

- [ ] **Step 3: Route feature and model implementation to Go Kimi Code**

Set this frontmatter value in both `agents/feature-engineer.md` and
`agents/model-trainer.md`:

```yaml
model: opencode-go/kimi-k2.7-code
```

- [ ] **Step 4: Route evidence synthesis to Go Qwen**

Set this frontmatter value in `agents/report-writer.md`:

```yaml
model: opencode-go/qwen3.7-plus
```

### Task 2: Validate assignments without altering existing work

**Files:**
- Verify: `agents/research-lead.md:4`
- Verify: `agents/data-profiler.md:4`
- Verify: `agents/stats-researcher.md:4`
- Verify: `agents/feature-engineer.md:4`
- Verify: `agents/model-trainer.md:4`
- Verify: `agents/report-writer.md:4`
- Verify: `opencode.json`

- [ ] **Step 1: Verify exact routed model values**

Run:

```bash
rg -n '^model:' agents/research-lead.md agents/data-profiler.md agents/stats-researcher.md agents/feature-engineer.md agents/model-trainer.md agents/report-writer.md
```

Expected values:

```text
research-lead: openai/gpt-5.6
data-profiler: llamapcpp/qwen35-a3b
stats-researcher: opencode-go/glm-5.2
feature-engineer: opencode-go/kimi-k2.7-code
model-trainer: opencode-go/kimi-k2.7-code
report-writer: opencode-go/qwen3.7-plus
```

- [ ] **Step 2: Validate main configuration JSON**

Run:

```bash
python -m json.tool opencode.json >/dev/null
```

Expected result: exit code 0 with no stdout.

- [ ] **Step 3: Inspect scoped diff**

Run:

```bash
git diff -- agents/data-profiler.md agents/stats-researcher.md agents/feature-engineer.md agents/model-trainer.md agents/report-writer.md
```

Expected result: only intended `model:` frontmatter changes; no unrelated agent prompt or permission edits.
