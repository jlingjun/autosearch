# Domain survey

Ported from InternAgent's `survey_agent.py` (`internagent/mas/agents/survey_agent.py:220-559`) and `scholar_agent.py`'s method extractor (`internagent/mas/agents/scholar_agent.py:695-762`).

The survey maps a domain before any hypothesis exists. It produces the paper pool that every later step draws on.

## Part A — Query generation

### Define the task attributes

```text
You are a researcher working on: {DOMAIN}. Define task attributes using Input(...) Output(...). Just return the attribute itself.
```

The reply is parsed as `Input("...")` / `Output("...")`. It anchors every later query. When the user has already said what goes in and what comes out, use their words instead of running this.

### First query

```text
You are a researcher doing literature review on {GOAL_DESCRIPTION}. Propose keywords for Semantic Scholar. Return KeywordQuery('...') only.
```

### Snowball queries

This is the part that matters. Each new query is derived from the ten papers already retrieved, not from the original goal alone.

```text
You are a researcher studying {DOMAIN}. Generate a new query based on current results. Input={INPUT} Output={OUTPUT}. Papers so far: {PAPER_TITLES}. Previous queries: {QUERY_LIST}. Return ONLY the new query.
```

Without an Input/Output description:

```text
You are a researcher studying {DOMAIN}. Generate new query based on: {PAPER_TITLES}. Previous queries: {QUERY_LIST}. Return ONLY the query.
```

`{PAPER_TITLES}` is the first ten entries of the paper bank, rendered as:

```
paperId: 0
title: <title>

paperId: 1
title: <title>
```

Loop until the bank reaches the target size (InternAgent uses 50) or ten rounds pass. Then run every generated query concurrently through `scripts/academic_search.py`, dedupe by title against what is already in the bank.

Every query and its hit count gets appended to `research-notes/searches.md`.

## Part B — Score the pool

Score ten papers per call. Use the first variant when the Input/Output attributes exist:

```text
You are a precise and reliable literature-review scoring assistant.

Read each paper in the list below and assign a score to each one individually.
Each paper is a dictionary containing: id, title, and content.

Scoring criteria:
1. Relevance to the domain: {DOMAIN}
2. Input/Output match:
   - Input: {INPUT}
   - Output: {OUTPUT}
3. Empirical novelty of the method
4. Interestingness and meaningfulness

Instructions:
- Score each paper independently.
- Use a scoring scale from 1 to 10 (10 = excellent match).
- Do NOT add new papers. Do NOT modify IDs.
- Return only a JSON object where:
    keys = paper.id
    values = numeric scores

The papers to score are:
{PAPERS}

Return JSON only.
```

Without Input/Output attributes:

```text
You are a precise and reliable literature-review scoring assistant.

Read each paper in the list below and assign a score to each one individually.
Each paper is a dictionary containing: id, title, and content.

Scoring criteria:
1. Relevance to the target topic
2. Novelty
3. Empirical strength
4. Meaningfulness

Instructions:
- Score each paper independently.
- Use a scoring scale from 1 to 10.
- Do NOT add new papers. Do NOT modify IDs.
- Return only a JSON object where:
    keys = paper.id
    values = numeric scores

The papers to score are:
{PAPERS}

Return JSON only.
```

`{PAPERS}` is a list of `{"id", "title", "content"}`, where content falls back to the abstract when the full text is not available.

Output is a flat object mapping paper id to score. A paper the model does not return a score for keeps the default of 1.

## Part C — Deep read

Take the top papers by score that carry a URL or a DOI. Full text for the top 10 (same as InternAgent) — fetch with `scripts/fetch_paper.py`, then extract the four sections below. For every other paper in the pool, extract the same four sections from the abstract alone and mark the file `read: abstract only`. Limitations and future work rarely appear in abstracts, so treat abstract-only Challenges sections as weak evidence and say so downstream.

Extraction prompt:

```text
Analyze the following paper text: {TEXT}
Extract background, contributions, methods, challenges. Return JSON.
```

Output:

```json
{
  "background": "...",
  "contributions": "...",
  "methods": "...",
  "challenges": "..."
}
```

Write one file per paper to `research-notes/sources/src-<id>.md`:

```markdown
---
id: src-arxiv-2301.12345
title: "..."
authors: "..."
year: 2023
doi: "..."
url: "..."
citations: 42
score: 8
read: full-text        # or: abstract only
---

## Background
## Contributions
## Methods
## Challenges

## Extracted text
<the full text, truncated>
```

`read: abstract only` matters. It tells step 2 which claims rest on a full paper and which rest on an abstract, and lets step 5 flag the difference.

Fetch only URLs that came from the search APIs (`pdf_url`, `url`, or DOI resolution). Never construct or guess an arXiv ID to fill a gap — a wrong ID fetches a real but unrelated paper, and a wrong paper in `sources/` poisons every later step. When a paper has no resolvable URL, keep it as `abstract only`.

## Part D — Method extraction

For the three most relevant papers in step 5, extract how the work was done, not only what it concluded. This is what lets an evolved hypothesis borrow a mechanism rather than a result.

```text
**Core Tasks**
Analyze the methodology of the provided research paper with an emphasis on uncovering the authors' thought process, reasoning, and logical progression. Your analysis should detail not only what methods were used but also the reasoning behind these choices, the evolution of ideas, and how experimental evidence supports or refutes their hypotheses. Base your analysis strictly on the paper's content while providing relevant context where necessary.

To complete this core task, You are responsible for analyzing the **Methodological Reasoning and Evolution** section of the research paper, focusing on how the authors developed and refined their approach. Your response should include:

1. **Step-by-Step Refinement**
   - Identify any experiments or analyses that led to modifications in their approach.
   - How did the authors logically connect initial observations to the design of specific algorithms, architectures, or training paradigms?

2. **Formal Representations**
   - Extract and analyze key equations or mathematical formalisms that illustrate critical methodological steps.
   - Use LaTeX formatting where necessary to present equations clearly.

3. **Logical Progression**
   - Detail the progression of ideas, showing how each step builds upon the previous one.
   - Highlight any major shifts in methodology and the reasoning behind them.

### Additional Guidelines:
- Ensure your analysis is deeply rooted in the paper's text; do not generate technical details that are not explicitly mentioned.
- Focus on the chain of thought, step-by-step reasoning, and logical evolution of ideas as conveyed by the authors.
- When referring to specific experimental findings (e.g., a table, section, or figure), provide detailed descriptions and analyses rather than summarizing with just a label.
- While the structure can be flexible, your response should clearly illustrate how the authors moved from initial observations to conclusions through systematic reasoning and experimental validation.
- Use technical precision, and where applicable, include relevant mathematical notation and comparisons to prior work as reported in the paper.
- Present your analysis in Markdown format for clarity and readability. Use a level-one heading (# ) at the beginning to emphasize your current analysis topic, but do not use level-one headings elsewhere.
- The Previous Analysis of the research paper are also provided for your reference.

# Input Paper:
{PAPER_TEXT}
```

When the paper has no text, the reply is `No content available for methodology analysis.`
