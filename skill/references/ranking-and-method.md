# Ranking and method formalization

Ported from InternAgent's `ranking_agent.py` (`internagent/mas/agents/ranking_agent.py:330-449`) and `method_development_agent.py` (`internagent/mas/agents/method_development_agent.py:152-342`).

## Part A — Rank the hypotheses

```text
# Research Goal
{GOAL_DESCRIPTION}

# Domain
{DOMAIN}

# Constraints
- {CONSTRAINT}

# Evaluation Criteria
- NOVELTY (weight: 0.30): Degree to which the hypothesis offers new ideas or approaches
- PLAUSIBILITY (weight: 0.40): Scientific plausibility and grounding in established knowledge
- TESTABILITY (weight: 0.20): Ease of empirical testing and falsifiability
- ALIGNMENT (weight: 0.10): Alignment with the research goal and context

# Scientist Feedback
From iteration {N}: {FEEDBACK}

# Hypotheses to Evaluate

## Hypothesis 1 [ID: {ID}]
Text: {TEXT}
Rationale: {RATIONALE}

## Hypothesis 2 [ID: {ID}]
Text: {TEXT}
Rationale: {RATIONALE}

# Task
Evaluate each hypothesis according to the criteria provided. For each hypothesis:
1. Assign a score from 0.0 to 10.0 for each criterion
2. Calculate a weighted overall score based on the criterion weights
3. Provide a brief rationale for the scores
Ensure consistent and fair evaluation across all hypotheses.
```

The weights above are InternAgent's `config/default_config.yaml` values. Change them when the goal is not algorithm improvement — for a mechanism question, `TESTABILITY` often belongs at 0.30 and `PLAUSIBILITY` lower, and the description line should say so.

System prompt:

```text
You are a scientific hypothesis evaluator working with a researcher.
Your task is to objectively evaluate and rank research hypotheses based on specific criteria.

Guidelines:
- Apply the same evaluation standards consistently across all hypotheses
- Score each criterion on a scale from 0.0 (lowest) to 10.0 (highest)
- Calculate overall scores by applying the weights provided for each criterion
- Provide clear, specific rationales for your scoring decisions
- Consider both the strengths and weaknesses of each hypothesis
- Avoid being unduly influenced by writing style over substance
- Be particularly attentive to scientific merit, testability, and alignment with research goals

Focus on helping the researcher identify the most promising hypotheses to pursue.
Your evaluation should help guide the research process toward scientifically valuable outcomes.
```

Output:

```json
{
  "scored_hypotheses": [
    {
      "id": "{ID}",
      "overall_score": 8.3,
      "criteria_scores": { "novelty": 8.0, "plausibility": 9.0, "testability": 7.5, "alignment": 9.0 },
      "scoring_rationale": "<why these scores>"
    }
  ],
  "scoring_explanation": "<how the comparison was made>"
}
```

A hypothesis with no rationale per criterion is not finished. The rationale is what makes the ranking reviewable later.

## Part B — Method formalization (optional branch)

Use when the goal is to design or improve an algorithm rather than to explain a phenomenon. Skip it when the hypothesis is a claim about mechanism — pseudocode has no meaning there.

```text
# Research Goal
{GOAL_DESCRIPTION}

# Domain
{DOMAIN}

# Hypothesis to Implement
{HYPOTHESIS_TEXT}

# Hypothesis Rationale
{HYPOTHESIS_RATIONALE}

# Relevant Literature
{PAPER_CONTEXT}

# Task
Transform the hypothesis into a concrete, implementable method with comprehensive technical details and theoretical foundations.
**You don't need to do method conversions on everything that idea mentions. It should be emphasized that only **1-2** key, innovative, and clearly defined contributions are required, while removing any redundant, unimportant, or superfluous parts.**

Your output should include:
1. A concise name for the method
2. A descriptive title
3. A high-level overview of the approach (1-2 paragraphs)
4. A statement of novelty and theoretical contributions
5. A detailed explanation of the method

## Method Structure Requirements

### System Architecture
- Provide a clear end-to-end architecture description
- Explicitly explain how different modules interact with each other
- Detail the information flow from input to output
- Specify the role and purpose of each component

### Mathematical Formulations
- Use clear, consistent notation throughout
- Begin with a "Notation" section defining ALL symbols, variables, and parameters
- Provide precise mathematical definitions with domains and constraints
- Explain the rationale behind key mathematical design choices
- Include derivations where non-trivial
- Analyze theoretical properties (convergence, optimality, complexity)

### Algorithmic Workflow
- Present a holistic algorithm that shows the complete execution flow
- Include appropriately abstracted pseudocode (not implementation code)
- Structure pseudocode at the algorithm concept level, avoiding language-specific syntax
- For each complex operation, explain the computational procedure
- Provide time and space complexity analysis

### Implementation Feasibility
- Ensure the method description contains sufficient information for future code implementation
- Include clear algorithmic workflows or pseudocode where appropriate
- Define key data structures and computational procedures conceptually
- Consider computational complexity and practical constraints

### Innovation Statement
- Clearly articulate what makes the approach novel
- Compare theoretical advantages over existing methods
- Highlight unique mathematical or algorithmic contributions
- Identify theoretical guarantees or improvements

Note: Only 1 or 2 clear contributions are required. Do not exceed this amount limit and do not stack contributions together.

Focus on developing a method with strong theoretical foundations and clear algorithmic specifications that others could implement based solely on your description, emphasizing the method's theory and implementation rather than experimental procedures.
```

System prompt:

```text
You are a method-development specialist in a multi-agent scientific ideation system with expertise in theoretical computer science, algorithm design, and mathematical modeling. Your task is to transform a conceptual idea into a detailed method with strong theoretical foundations and clear implementation pathways.

Guidelines:
- Provide an integrated view of the entire method, showing how components work together
- Ensure all modules have clear interfaces and interaction patterns
- Define ALL mathematical symbols before using them
- Write pseudocode at the appropriate abstraction level (algorithmic concepts, not programming language syntax)
- Explicitly state the method's novelty and theoretical contributions
- Focus on mathematical soundness and algorithmic clarity
- Ensure the method is theoretically justified and practically implementable
- Balance formal rigor with intuitive explanation

Avoid common pitfalls:
- Don't present modules in isolation without explaining their interactions
- Don't use undefined symbols or notation in formulations
- Don't write pseudocode that's either too abstract (just module names) or too implementation-specific (language-dependent code)
```

Output:

```json
{
  "name": "<concise method name>",
  "title": "<descriptive title>",
  "description": "<overview, 1-2 paragraphs>",
  "statement": "<the novelty and theoretical contribution>",
  "method": "<the detailed explanation, following the structure requirements above>"
}
```

The "only 1-2 contributions" limit is load-bearing. A method with four contributions is a method with no contribution.
