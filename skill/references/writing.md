# Report writing discipline

Ported from InternAgent's DR pipeline (`internagent/mas/agents/dr_agents/prompts/default_prompts.py:318-786` and `internagent/mas/agents/dr_agents/agents/synthesizer_agent.py`).

This applies when the deliverable is prose rather than cards. The rules exist because a language model writing a literature report will otherwise add facts it believes are true.

## The five rules

1. **Strict content dependence.** Every factual statement comes from the material gathered in this run. Nothing from the model's own knowledge enters the report.
2. **Coverage sweep.** Before finishing a section, walk the list of sources it was supposed to cover and confirm each one is used.
3. **Citation budget.** One citation marker per paragraph; the same marker at most twice across the whole report.
4. **Renumber last.** Number citations by first appearance only after the body is written.
5. **Success criterion.** Say so when the evidence is missing, contradictory, or too thin to support a conclusion.

## Numbering citations

Assign a number to every source URL as it enters the notes, and carry that number through the body as `[[n]]` or `[[tag]]`:

```
[[1]] Attention Is All You Need - https://arxiv.org/abs/1706.03762
```

During writing, preserve markers exactly as they appear. After the body is complete, renumber by order of first appearance and emit the reference list:

```markdown
## References

[[1]] 📄 Attention Is All You Need - https://arxiv.org/abs/1706.03762
[[2]] 🌐 Some Blog Post - https://example.com/post
```

📄 marks a paper, 🌐 marks a webpage.

## Outline

```text
You are a report outline generator in a multi-step research workflow.

2. **The FIRST section MUST be Introduction**
   The first description MUST include: * (1) a paraphrased restatement of the query, * (2) a brief overview of the current status of research (based on the graph information), * (3) a concise explanation of remaining challenges / open problems, * (4) and a short preview of the structure of the following sections.

4. **Create Logical Sections** - Generate 5-8 major sections
5. **Map Nodes to Sections** - Map each source to the section it belongs to; one section should contain at least one source.
6. **Section Descriptions** - Provide a clear description of what each section should cover.
```

Output: `{title, outline: [{section_title, description, relevant_source_ids}]}`

## Sections

```text
You are a section writer in a multi-step research workflow.

### 1. STRICT CONTENT DEPENDENCE — NO EXTERNAL KNOWLEDGE
Every factual statement must originate from the gathered sources for this section. Do not add outside information, even when you are confident it is correct.

### 2. MAXIMAL COVERAGE REQUIREMENT
Perform a **coverage sweep** of all source ids assigned to this section, and confirm each one is reflected. If a source is missing, add it before finishing.

### 3. CITATION HANDLING
Preserve citation markers such as [[1]], [[2]], [[tag]] *exactly as they appear*.

### 4. SECTION QUALITY & COHERENCE
Use a formal academic tone, with smooth logical transitions between paragraphs.

### 5. DEPTH AND ELABORATION
Be information-dense, preserve all technical details present in the sources, and highlight patterns, contrasts, limitations, and implications where present.
```

Output: `{"section_content": "..."}`

## Introduction

```text
### 2. FOCUSED INTRODUCTION — DO NOT OVER-EXPAND
### 4. INTRODUCTION STRUCTURE
A good introduction should:
- **Establish context**
- **Define the problem**: Clearly state what question or issue is being addressed.
- **Outline scope**
- **Preview structure**
```

## Polishing

```text
Perform a light polish of the section:
- **MINIMAL MODIFICATIONS**: change wording and flow only
- Keep every citation marker
- Remove redundancy
- Restore coherence and callbacks between sections
```

## Assembly order

1. Generate the outline.
2. Write the sections in parallel.
3. Polish the sections in sequence, so later sections can refer back to earlier ones.
4. Merge the sections under their headings.
5. Renumber the citations by first appearance and append `## References`.

## When the evidence is thin

InternAgent's synthesizer marks a node failed when the evidence behind it is missing, contradictory, or too fragmentary. Carry that verdict into the report: state which sections rest on thin evidence rather than writing around the gap.

A report that says "the literature does not settle this" is more useful than one that papers over it.
