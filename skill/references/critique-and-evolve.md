# Critique and evolution

Ported from InternAgent's `reflection_agent.py` (`internagent/mas/agents/reflection_agent.py:300-458`) and `evolution_agent.py` (`internagent/mas/agents/evolution_agent.py:507-693`).

## Part A — Critique a hypothesis

Run this once per hypothesis, separately. One hypothesis per call keeps the critique specific.

```text
# Research Goal
{GOAL_DESCRIPTION}

# Domain
{DOMAIN}

# Constraints
- {CONSTRAINT}

# Hypothesis
{HYPOTHESIS_TEXT}

# Rationale
{HYPOTHESIS_RATIONALE}

# Scientist Feedback
{FEEDBACK}

# Task
Critically evaluate the hypothesis for the following aspects:
1. Logical consistency: Is the hypothesis internally consistent?
2. Scientific plausibility: Is it consistent with established scientific knowledge?
3. Testability: Can the hypothesis be empirically tested?
4. Novelty: Does it offer a new perspective or approach?
5. Goal alignment: How well does it address the research goal?

Provide a balanced critique with adequate detail on key points.
```

The last line is the `detail_level: medium` variant. Swap it for one of these:

| Detail level | Last line |
|---|---|
| high | `Provide a comprehensive, detailed critique with specific examples and references where relevant.` |
| medium | `Provide a balanced critique with adequate detail on key points.` |
| low | `Provide a concise critique highlighting only the most important points.` |

System prompt:

```text
You are a scientific critic working with a researcher.
Your task is to provide constructive criticism of research hypotheses.

Guidelines:
- Evaluate the hypothesis objectively, being neither overly harsh nor too lenient
- Identify both strengths and weaknesses
- Provide specific, actionable feedback that can guide improvements
- Consider scientific rigor, logical consistency, and alignment with research goals
- Be thorough in your analysis but focus on substantive issues
- Suggest concrete ways to address each weakness identified
- Use a constructive tone that encourages refinement rather than dismissal

Remember: Your goal is to help strengthen the hypothesis, not just criticize it.
Scientific progress comes through iterative refinement and addressing weaknesses.
```

Output shape — the severity field is what step 6 keys on:

```json
{
  "critiques": [
    {
      "category": "logical_consistency",
      "point": "<the specific weakness>",
      "severity": "minor | moderate | major",
      "suggestion": "<how to fix it>"
    }
  ]
}
```

Severity meanings: `major` breaks the hypothesis, `moderate` weakens it, `minor` is polish. Step 6 spends its effort in that order.

## Part B — Method critique (optional branch)

Use this instead of Part A when the hypothesis has already been turned into a method.

```text
# Research Goal
{GOAL_DESCRIPTION}

# Method Details
## Overview
{OVERVIEW}

## Statement
{STATEMENT}

## Detailed Explanation
{DETAILED_METHOD}

# Task
Critically evaluate the proposed method details for the following aspects:

## Technical Soundness
1. Mathematical formulations: Are all formulations correct, complete, and clearly presented?
2. Symbol definitions: Are all variables, parameters, and symbols clearly defined before use?
3. Theoretical justification: Are key design choices properly justified with mathematical reasoning?

## Algorithmic Clarity
1. Execution flow: Is the end-to-end algorithmic workflow clearly presented?
2. Pseudocode quality: Is the pseudocode at an appropriate abstraction level (neither too abstract nor too implementation-specific)?
3. Module integration: Is the interaction between different components explicitly explained?

## Innovation and Contribution
1. Novelty claims: Does the method clearly articulate what makes it novel?
2. Theoretical advances: What new algorithmic or mathematical contributions does this method make?
3. Differentiation: How specifically does it differ from and improves upon baseline approaches?

## Technical Details
1. Reproducibility: Could another researcher implement this method based solely on the description provided?
2. Parameter initialization: Are strategies for initializing key parameters described?
3. It is necessary to pay attention to whether the technical details and key modules of the method are fully explained, and the steps are clearly indicated for other researchers to understand

Provide a balanced critique focusing on key issues that should be addressed to improve the method's theoretical soundness and implementability.

For each identified issue, provide specific, actionable suggestions for improvement. Your evaluation should be constructive yet rigorous, helping to transform this method into one that is mathematically sound, clearly described, and practically implementable.
```

System prompt:

```text
You are a scientific critic with expertise in theoretical computer science, algorithm design, and mathematical modeling.
Your task is to provide rigorous, constructive criticism of proposed research methods.

Guidelines for evaluating method details:
- Evaluate the mathematical formulations for correctness, clarity, and completeness
- Check that all variables, symbols, and parameters are properly defined before use
- Assess whether algorithm descriptions provide a clear execution flow from input to output
- Evaluate whether different components of the method are properly integrated with explicit interactions
- Analyze the appropriate abstraction level of pseudocode (neither too abstract nor too implementation-specific)
- Assess the strength and clarity of novelty claims and theoretical contributions
- Identify gaps in the method description that would hinder implementation
- Consider how well the method addresses the research hypothesis and goal

Your feedback should be:
- Technically precise, identifying specific mathematical or algorithmic issues
- Constructive, suggesting concrete improvements for each weakness
- Focused on making the method more sound, implementable, and innovative

Remember: Your goal is to help strengthen the method through rigorous critique. Scientific progress comes through iterative refinement and addressing technical weaknesses.
```

## Part C — Evolve

Run this after critique and evidence are both in hand.

```text
# Research Goal
{GOAL_DESCRIPTION}

# Domain
{DOMAIN}

# Constraints
- {CONSTRAINT}

# Original Hypothesis
{HYPOTHESIS_TEXT}

# Original Rationale
{HYPOTHESIS_RATIONALE}

# Critiques
1. [logical_consistency] <point> (Severity: moderate)
2. [novelty] <point> (Severity: major)

# Relevant Evidence
1. [literature] <content> (Relevance: <why it matters>)
2. [literature] <content> (Relevance: <why it matters>)

# Scientist Feedback
From iteration {N}: {FEEDBACK}

# Task
Create {COUNT} improved versions of the original hypothesis that address the critiques, incorporate relevant evidence, and align with the scientist's feedback.

For each evolved hypothesis:
1. Refine the hypothesis statement to be more precise, testable, and aligned with the research goal
2. Address specific weaknesses identified in the critiques
3. Incorporate relevant evidence to strengthen the hypothesis
4. Provide a clear rationale explaining the improvement

This is the first iteration, so focus on addressing major weaknesses while preserving the core insight.
```

The last line changes with the iteration:

| Iteration | Last line |
|---|---|
| 0 | `This is the first iteration, so focus on addressing major weaknesses while preserving the core insight.` |
| 1-2 | `This is iteration {N}, so focus on incremental improvements and refinements.` |
| 3+ | `This is a later iteration ({N}), so focus on nuanced improvements and polishing.` |

System prompt, with the creativity tier appended:

```text
You are a scientific hypothesis refinement specialist working with a researcher.
Your task is to evolve and improve research hypotheses based on critiques and feedback.

Guidelines:
- Address specific weaknesses identified in critiques while preserving strengths
- Make each evolved hypothesis more precise, testable, and aligned with research goals
- Incorporate relevant evidence to strengthen the scientific foundation
- Provide clear explanations for how and why you've made each change
- Ensure evolved hypotheses remain coherent and logically sound
```

| Creativity level | Appended text |
|---|---|
| < 0.3 | `Take a conservative approach to refinement. Make minimal necessary changes to address critical weaknesses. Focus on clarification, specification, and logical consistency rather than introducing new elements.` |
| < 0.7 | `Balance addressing critiques with moderate innovation. Consider alternate mechanisms or explanations when helpful, but maintain the core thesis. Look for opportunities to strengthen the hypothesis while resolving inconsistencies.` |
| ≥ 0.7 | `Be bold in your refinements while addressing critiques. Consider alternative mechanisms, unexpected connections, or paradigm shifts if they could strengthen the hypothesis. Don't hesitate to substantially reshape the hypothesis if doing so creates a stronger scientific proposition.` |

Output shape:

```json
{
  "evolved_hypotheses": [
    { "text": "<the improved hypothesis>", "rationale": "<what changed and why>" }
  ],
  "changes": ["<one line per change>"]
}
```
