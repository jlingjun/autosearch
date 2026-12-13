---
name: research-question-finder
description: Use when the user wants research directions, hypotheses, or a literature-grounded starting point for a topic — Chinese triggers include 找研究方向, 选题, 提出假设, 文献调研, 这个领域还有什么可做的, 从这个想法能往下做什么. Runs the InternAgent discovery pipeline over arXiv, Semantic Scholar, and Crossref — domain survey, context collection, hypotheses, critique, literature evidence, evolution, ranking — and keeps a Markdown research-notes memory so directions already tried are not repeated. Not for writing a paper or running experiments.
---

# Research Question Finder

Reproduce the InternAgent discovery pipeline with the tools at hand: map the domain, collect context, propose hypotheses, critique them, gather literature evidence, evolve them, rank them.

**Output language: Chinese.** Everything the user sees and everything written to `research-notes/` — the Context Brief, hypothesis cards, the ranked table, index entries — is in Chinese. Paper titles and quoted source text stay in their original language. The prompt templates in `references/` stay in English (they are model-facing, ported verbatim from InternAgent); their outputs are rendered in Chinese.

Two rules carry most of the value:

- **Snowball the search.** One query per source misses most of a field. Each new query is derived from titles already retrieved, and the queries run until the paper bank stops growing.
- **Every claim carries a citation.** A hypothesis with no paper behind it is an opinion.

## Shell discipline

Run shell commands confined (no `sandbox_permissions`). Escalate to wider access only after a command actually fails with a sandbox denial — never pre-emptively. If confined shell stays broken in this session, fall back to `web_fetch` on the API URLs in `references/apis.md` instead of asking for wider access per call.

**Windows caveat:** inside the confined shell, `curl.exe` and `Invoke-WebRequest` fail on every HTTPS URL (`schannel: AcquireCredentialsHandle failed: SEC_E_NO_CREDENTIALS`) because Schannel cannot acquire credentials under the sandbox's restricted token. This is NOT a sandbox outage and NOT a reason to escalate: the scripts use Python's stdlib `urllib` (bundled OpenSSL), which reaches arXiv/S2/Crossref fine in the same sandbox. Judge connectivity by running `scripts/academic_search.py` itself, never by probing with curl or PowerShell.

## Layout

`research-notes/` in the workspace root:

```
research-notes/
├── index.md          # SHARED memory — one line per hypothesis across all runs; grep this first
├── sources/          # SHARED paper cache — src-<id>.md, one per paper, never re-fetched
├── searches.md       # SHARED log — every query ever issued, with hit counts
└── runs/             # one folder per run — nothing here is ever overwritten
    └── <YYYY-MM-DD-HHMM>-<slug>/
        ├── brief.md      # this run's Context Brief
        └── hypotheses/   # this run's cards, h-NNN.md
```

Three files are shared across runs on purpose: `sources/` is a cache (same paper id = same file, so a later run never re-downloads a paper), `index.md` and `searches.md` are append-only memory. Everything a run produces — its brief, its cards, its scratch work — goes inside its own `runs/<timestamp>-<slug>/` folder, created at the start of the run. Never edit or delete a previous run's folder.

`index.md` is the memory that makes the second run better than the first. Copy `assets/notes-template/` to create it the first time.

Paths inside this skill — `references/`, `scripts/`, `assets/` — are relative to the skill's own directory.

## Steps

### 0 · Load Prior Work

Create this run's folder first: `research-notes/runs/<YYYY-MM-DD-HHMM>-<slug>/` (slug = a few words from the topic). Everything this run produces goes inside it.

Grep the topic across `research-notes/`, then read the shared `index.md`. Group every prior hypothesis into three buckets and keep this shape:

```
## Prior Work
### Pursued
- [h-2026-03-01-002] <one line> — <why it matters>
### Watching
- [h-2026-03-01-007] <one line> — <what would settle it>
### Dropped — do not repeat
- [h-2026-02-11-004] <one line>
  Why to avoid: <the reason it was dropped>
```

The "Dropped" bucket is injected verbatim into step 3. It is the cheapest source of value in the whole pipeline.

**Done when:** every prior hypothesis touching the topic sits in exactly one bucket, and each dropped one carries a reason.

### 1 · Map the Domain

Use the survey procedure in `references/survey.md`. In short: define the task attributes, issue one keyword query, then snowball — generate the next query from the ten papers already found, up to ten rounds, until the bank reaches the target size. Run the queries concurrently across arXiv, Semantic Scholar, and Crossref with `scripts/academic_search.py`. Dedupe by title. Score each paper 1-10. Write one `sources/src-<id>.md` per paper holding background, contributions, methods, and challenges.

Deep read has a fixed budget: full text for the top 10 by score (fetch with `scripts/fetch_paper.py`; same as InternAgent), every other paper gets its four sections extracted from the abstract and is marked `read: abstract only`. Sections extracted from an abstract are thin on limitations and challenges; say so in the Context Brief when that is the case.

Without a shell, fetch the API URLs in `references/apis.md` directly instead.

**Done when:** `sources/` holds at least 12 files (at least the top 10 full-text, the rest marked `abstract only`), and `searches.md` lists every query with its hit count.

### 2 · Collect Context

Run the context-collection prompt in `references/context-and-hypotheses.md` with the user's goal and the source files. It produces five sections: Request Analysis, Gathered Context, Key Relevant Findings, Identified Opportunities, Investigation Summary.

The prompt's own boundary holds here: this step gathers the foundation, and the hypotheses come in the next step.

**Done when:** a written Context Brief with all five sections exists, and every factual claim in it names a source id.

### 3 · Propose Hypotheses

Run the generation prompt in `references/context-and-hypotheses.md` with the goal, domain, constraints, background, the literature list, and the Prior Work block from step 0.

Five hypotheses by default. Each one states a falsifiable claim and a rationale.

**Done when:** five hypotheses exist, each with a falsifiable claim and a rationale, and no two say the same thing in different words.

### 4 · Critique

Run the critique prompt in `references/critique-and-evolve.md` on each hypothesis separately. Five aspects, one severity per finding.

**Done when:** every hypothesis carries at least one finding, each tagged with an aspect and a severity, and each names a concrete weakness rather than a general reservation.

### 5 · Gather Evidence

Run the evidence procedure in `references/evidence.md`: derive queries from the hypothesis and from its major critiques, search, score each paper 0.0-1.0 for relevance, label it supports / contradicts / neutral / unclear, keep everything at or above 0.6, then synthesize.

**Done when:** every hypothesis has an evidence list where each entry carries title, year, relevance score, verdict, and URL, plus a synthesis paragraph that names where the evidence runs out.

### 6 · Evolve

Run the evolution prompt in `references/critique-and-evolve.md` with the original hypothesis, its critiques, and its evidence.

**Done when:** every hypothesis has an evolved version and an explicit list of what changed and why.

### 7 · Rank

Run the ranking prompt in `references/ranking-and-method.md`: four weighted criteria, a score per criterion, and a rationale for each score.

**Done when:** a ranked table exists where every row carries a weighted score and a per-criterion rationale.

### 8 · Deliver and Write Back

1. Write the Context Brief to `runs/<this-run>/brief.md`.
2. Write one card per ranked hypothesis to `runs/<this-run>/hypotheses/h-NNN.md` (ids are run-local; the folder makes them unique).
3. Append one row per hypothesis to the shared `index.md`, each row carrying the run folder path so the card can be found.
4. Append the queries and hit counts to the shared `searches.md`, prefixed with the run folder name.
5. Show the user the ranked table, then expand the top two cards in full.

Card shape:

```markdown
---
id: h-002
run: runs/2026-03-01-1430-long-context
title: <简短名称>
status: pursue | watching | drop
score: 8.3
---

## 假设
## 批判
## 证据
## 演化后
## 评分
## 来源
```

**Done when:** every ranked hypothesis has a file on disk, `index.md` has one row each, and the table shown to the user matches the files.

## Optional Branches

**Method formalization.** When the goal is to design or improve an algorithm rather than to explain a phenomenon, turn each surviving hypothesis into an implementable method using the method-development prompt in `references/ranking-and-method.md`: notation, mathematics, pseudocode, complexity, feasibility, one or two contributions.

**Written report.** When the user wants prose instead of cards, assemble the report using the writing discipline in `references/writing.md`: outline, sections, polish, merge, and renumbered references.

**Parallel execution.** InternAgent runs critique, evolution, and evidence gathering across hypotheses concurrently. With a subagent tool available, dispatch subagents for steps 4-6 — at most 3 running at once (batch the rest; a larger fan-out can fail as a group on provider concurrency limits, which costs more than it saves). Without a subagent tool, run them in sequence.

## Tools

| Tool | Use |
|---|---|
| `scripts/academic_search.py` | Multi-source search: arXiv + Semantic Scholar + Crossref, concurrent, deduped, JSON out |
| `scripts/fetch_paper.py` | Resolve a paper's PDF (Unpaywall, then publisher page) and extract its text |
| `references/apis.md` | Raw API URLs and response shapes, for when no shell is available |

`fetch_paper.py` resolves PDFs through Unpaywall and publisher pages only.

## Reference

| File | Holds |
|---|---|
| `references/context-and-hypotheses.md` | Context-collection prompt, generation prompt, creativity tiers |
| `references/critique-and-evolve.md` | Critique prompt, evolution prompt, severity handling |
| `references/evidence.md` | Query generation, relevance scoring, evidence synthesis |
| `references/survey.md` | Domain survey: attribute definition, snowballing, paper scoring, deep read |
| `references/ranking-and-method.md` | Ranking criteria and prompt, method-development prompt |
| `references/writing.md` | Report discipline, citation numbering, reference assembly |
| `references/apis.md` | arXiv, Semantic Scholar, Crossref, Unpaywall endpoints |
