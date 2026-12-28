---
name: skill-creator
description: "Writes or revises a factory skill as one markdown file with name and description frontmatter, a \"Use when\" trigger, and tight instructions. Use when asked to create, improve or review a skill definition."
---

# Skill Creator

A factory skill is one markdown file. An agent reads it and follows it. Write it so a capable agent can act without asking questions it could have answered from the file.

## Process

1. Capture intent: what the skill enables, the situations that should trigger it, the output form, and what success looks like. Take answers from the conversation first. Ask only about real gaps, one question at a time.
2. Draft the file using the format below.
3. Test on two or three realistic prompts: one that should trigger the skill and one near miss that should not. Note where the agent guessed, skipped a step or wandered.
4. Revise by generalizing from the failures. Do not add a rule for each single failure. Remove any text that did not change behavior.
5. Recheck the description against the near-miss prompts.

## File format

    ---
    name: <lowercase-hyphenated-name>
    description: <one line under 220 characters: what it does, then "Use when ...">
    ---

    # <Title>
    One or two sentences of purpose.

    ## Workflow or steps
    ## Rules
    ## Pitfalls
    ## Checklist (optional)

Frontmatter has exactly two keys, `name` and `description`. Add no other keys.

## Writing the description

The description is the only text the factory reads to decide whether to load the skill, so it carries every trigger. Name the task and the concrete signals: file types, tool names, phrases a user would say. Be direct enough that the skill is not missed: "Use when the user asks to ..., even without naming the tool." Avoid vague phrases such as "helps with data".

## Writing the body

- Use imperative sentences: "Run the health check first", not "You may want to consider a health check".
- Give the reason for a rule in one clause. An agent follows a reason better than a capitalized command. Avoid ALWAYS and NEVER in capitals.
- State exact commands, paths and the output format the agent must produce. Include one short example at most.
- State each rule in one place. Repetition spends context without adding behavior.
- Use a table for mappings, a numbered list for steps, and prose for reasoning.
- Keep the file under about 500 lines. Past that, cut low-value detail.

## Single-file rule

Bundle nothing else. Scripts, reference tables, templates and evaluation harnesses do not belong in a factory skill. If a step needs a command, state the command. If it needs domain knowledge, point the agent to the knowledge tools: `knowledge_context(topic)`, `knowledge_search(question, region)` and `knowledge_read(node)`.

## Testing

- Write prompts the way a real user would: concrete details, short and long versions, an occasional typo.
- Check behavior, not exact wording. Did it trigger? Did it follow the steps? Did it avoid forbidden actions?
- Keep about ten positive and ten negative prompts. Rerun them after each change.

## Pitfalls

- A description that only names the topic and never says when to use the skill.
- Rules that conflict with each other across sections.
- A skill that embeds one project's names, paths or data. Generalize every example.

## Checklist

- Frontmatter has exactly `name` and `description`
- Description is under 220 characters and includes "Use when"
- No vendor-specific tool names or local paths
- No company, client or personal names, hosts or credentials
- Steps are imperative and rules carry reasons
- File size checked
