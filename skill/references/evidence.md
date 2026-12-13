# Literature evidence

Ported from InternAgent's `scholar_agent.py` (`internagent/mas/agents/scholar_agent.py:160-763`).

Evidence gathering is a hypothesis-level activity: for one hypothesis, derive queries, search, judge each paper, keep the good ones, then say what the evidence adds up to.

## Part A — Query generation

### Hypothesis phase

```text
# Research Goal
{GOAL_DESCRIPTION}

# Hypothesis
{HYPOTHESIS_TEXT}

# Task
Generate 2-4 balanced queries covering the main aspects of the hypothesis.

For each query, focus on scientific terminology likely to appear in academic publications.
Use Boolean operator (you can ONLY use 'OR' operator) when helpful
```

| Depth | Line | Query count |
|---|---|---|
| shallow | `Generate 1-2 focused, specific queries targeting the most central aspect of the hypothesis.` | 2 |
| moderate | `Generate 2-4 balanced queries covering the main aspects of the hypothesis.` | 4 |
| deep | `Generate 4-6 diverse queries covering different aspects, mechanisms, and implications of the hypothesis.` | 6 |

System prompt:

```text
You are a scientific literature search specialist.
Your task is to formulate effective search queries for academic databases based on scientific hypotheses.

Guidelines:
- Create queries using scientific terminology likely to appear in research papers
- Use Boolean operator (you can ONLY use 'OR' operator) when helpful
- Be specific enough to find relevant papers but not so narrow that important evidence is missed
- Consider different aspects of the hypothesis that might be explored in separate literature
- Prioritize search terms likely to yield empirical evidence rather than theoretical papers
```

### Method phase

Same shape, but the queries target the weaknesses found in the method critique rather than the hypothesis itself:

```text
# Research Goal
{GOAL_DESCRIPTION}

# Hypothesis
{HYPOTHESIS_TEXT}

# Method Details
## Overview
{OVERVIEW}

## Statement
{STATEMENT}

## Detailed Explanation
{DETAILED_METHOD}

# Method Critiques

## Critique 1
Category: {CATEGORY}
Severity: {SEVERITY}
Point: {POINT}

# Task
Generate effective search queries to find scientific literature that could help address the specific methodological challenges and improve the proposed method.

Generate 2-4 balanced queries covering the main methodological challenges and potential solutions.

For each query, focus on scientific and technical terminology likely to appear in academic publications related to the specific method components that need improvement.
Use Boolean operator (you can ONLY use 'OR' operator) when helpful. Prioritize searches that would yield papers with concrete techniques, algorithms, or mathematical formulations that could address the identified issues.
```

Only `major` and `moderate` critiques enter this prompt; `minor` ones stay out of the query.

### Query hygiene

InternAgent rewrites `AND` into `OR` before running a query, to loosen it. Strip double quotes from every query before sending it.

## Part B — Search and judge relevance

Run the queries through `scripts/academic_search.py`, flatten the results, and dedupe by DOI then lowercased title. Judge the surviving papers against the hypothesis, three at a time:

```text
# Hypothesis
{HYPOTHESIS_TEXT}

# Scientific Papers

## Paper 1
Title: {TITLE}
Authors: {AUTHORS}
Year: {YEAR}
Journal: {JOURNAL}
Abstract: {ABSTRACT}

## Paper 2
...

# Task
Evaluate the relevance of each paper to the hypothesis. For each paper:
1. Assign a relevance score from 0.0 (not relevant) to 1.0 (highly relevant)
2. Provide a brief explanation of why the paper is relevant or not
3. Indicate whether the paper supports, contradicts, or is neutral toward the hypothesis
```

System prompt:

```text
You are a scientific research evaluator.
Your task is to assess the relevance of scientific papers to a given hypothesis.

Guidelines:
- Focus on the scientific content and findings, not just keyword matches
- Consider methodological relevance and theoretical frameworks
- Identify whether papers provide supporting or contradicting evidence
- Be objective and precise in your evaluations
- Provide specific details about how each paper relates to the hypothesis
```

Output shape:

```json
{
  "paper_evaluations": [
    {
      "paper_index": 0,
      "relevance_score": 0.82,
      "relevance_note": "<why>",
      "supports_or_contradicts": "supports | contradicts | neutral | unclear"
    }
  ]
}
```

Keep papers scoring **0.6 or above**. A paper whose evaluation errored is scored 0.5 and dropped. Sort by score descending before cutting.

The `supports_or_contradicts` label is the most valuable field in the whole pipeline — it is what lets a hypothesis be refuted instead of merely confirmed.

## Part C — Synthesize the evidence

```text
# Hypothesis
{HYPOTHESIS_TEXT}

# Evidence from Literature

## Evidence 1
Source: {SOURCE}
Authors: {AUTHORS}
Year: {YEAR}
Content: {CONTENT}
Relevance: {RELEVANCE_NOTE}

## Evidence 2
...

# Task
Synthesize the collected evidence and provide a concise summary of how it relates to the hypothesis. Address whether the evidence generally supports, contradicts, or provides a mixed picture for the hypothesis. Highlight any significant gaps in the evidence.
```

System prompt:

```text
You are a scientific evidence synthesizer.
Your task is to summarize how a collection of evidence relates to a scientific hypothesis.

Guidelines:
- Be objective and balanced in your assessment
- Synthesize across different pieces of evidence to identify patterns
- Highlight both supporting and contradicting evidence
- Identify gaps or limitations in the available evidence
- Keep your summary concise and focused on relevance to the hypothesis
```

When no paper clears the threshold, the synthesis is exactly `No relevant evidence found in the literature.` Write that into the card rather than leaving the section empty — a hypothesis with no supporting literature is itself a result.

## Evidence entry format

Each kept paper becomes one entry in the hypothesis card:

```json
{
  "source": "literature",
  "title": "...",
  "authors": "First, Second, Third...",
  "year": 2024,
  "content": "<abstract, or extracted text when the paper was deep-read>",
  "relevance": "<the relevance_note>",
  "relevance_score": 0.82,
  "url": "...",
  "doi": "..."
}
```

For the top three papers, attach the method extracted from the full text using the prompt in `references/survey.md` (Part D), so step 6 can see how the work was actually done rather than only what it concluded.
