---
name: skill-creator
description: "Create new skills, improve existing ones, and measure skill performance. Use to write a skill from scratch, edit or optimize one, run evals on it, compare versions, or tune its description so it triggers reliably."
---

# Skill Creator

A skill for creating new skills and iteratively improving them. A skill is one markdown file with a `name` and a `description` in its frontmatter, read into the agent's context when its description matches the task.

Note on tooling: the original method used bundled scripts (an eval viewer, a benchmark aggregator, a description-optimization loop, a packager) and helper agent instructions (grader, comparator, analyzer). Those scripts are not part of this library. Every instruction below that does not depend on them is kept; where a step relied on a script, do the same thing by hand (write the files, compute the numbers, present results in the conversation).

At a high level, creating a skill goes like this:

- Decide what the skill should do and roughly how.
- Write a draft.
- Create a few test prompts and run an agent with access to the skill on them.
- Help the owner evaluate the results, qualitatively and quantitatively.
  - While the runs happen in the background, draft quantitative evals if there are none (if some exist, use them as is or modify them when something needs to change). Then explain them to the owner.
  - Show the owner the results so they can look at them, along with the quantitative metrics.
- Rewrite the skill based on the owner's feedback and on any glaring flaws the quantitative benchmarks reveal.
- Repeat until satisfied.
- Expand the test set and try again at larger scale.

Your job is to work out where the owner is in this process and help them progress. Someone may say "I want to make a skill for X": help narrow down what they mean, write a draft, write the test cases, decide how to evaluate, run all the prompts, and repeat. Someone may already have a draft: go straight to the eval and iterate part of the loop. Stay flexible: if the owner says they do not need a bunch of evaluations and just want to work it out together, do that instead.

After the skill is done (the order is flexible), you can also tune the skill description to improve triggering.

## Communicating with the owner

Skills are created by people with a wide range of familiarity with coding jargon. Pay attention to context cues to decide how to phrase things. By default:

- "evaluation" and "benchmark" are borderline, but fine.
- Use "JSON" and "assertion" only when there are clear cues that the owner knows what they mean, or explain them first.

It is fine to briefly define a term when in doubt.

---

## Creating a skill

### Capture Intent

Start by understanding the owner's intent. The current conversation may already contain a workflow to capture (for example "turn this into a skill"). If so, extract answers from the conversation history first: the tools used, the sequence of steps, corrections the owner made, input and output formats observed. The owner may need to fill gaps, and should confirm before you proceed to the next step.

1. What should this skill enable the agent to do?
2. When should it trigger? (which phrases and contexts)
3. What is the expected output format?
4. Should test cases be set up to verify it works? Skills with objectively verifiable outputs (file transforms, data extraction, code generation, fixed workflow steps) benefit from test cases. Skills with subjective outputs (writing style, art) often do not. Suggest the appropriate default for the skill type, but let the owner decide.

### Interview and Research

Proactively ask about edge cases, input and output formats, example files, success criteria, and dependencies. Wait to write test prompts until this is ironed out.

Check which tools are available. If useful for research (searching docs, finding similar skills, looking up best practices), research in parallel through helper agents if available, otherwise inline. Come prepared with context to reduce the burden on the owner.

### Write the skill file

Based on the interview, fill in these components:

- **name**: the skill identifier.
- **description**: when to trigger and what it does. This is the primary triggering mechanism: include both what the skill does AND the specific contexts for when to use it. All "when to use" information goes here, not in the body. Agents tend to undertrigger skills (not use them when they would be useful), so make descriptions a little "pushy". Instead of "How to build a simple fast dashboard to display internal data.", write "How to build a simple fast dashboard to display internal data. Make sure to use this skill whenever the user mentions dashboards, data visualization, internal metrics, or wants to display any kind of company data, even if they do not explicitly ask for a 'dashboard.'"
- **compatibility**: required tools and dependencies (optional, rarely needed).
- The rest of the skill body.

### Skill Writing Guide

#### Anatomy of a Skill

```
skill-name/
  SKILL.md (required): frontmatter (name, description) + markdown instructions
  Bundled resources (optional):
    scripts/    executable code for deterministic or repetitive tasks
    references/ docs loaded into context as needed
    assets/     files used in output (templates, icons, fonts)
```

In this library a skill is a single markdown file, so bundled resources are not available; the principles below still apply to how you structure and size the file.

#### Progressive Disclosure

Skills use a three-level loading system:
1. **Metadata** (name + description): always in context (about 100 words).
2. **Skill body**: in context whenever the skill triggers (under 500 lines is ideal).
3. **Bundled resources**: loaded as needed (unlimited; scripts can execute without being loaded).

These counts are approximate; go longer if needed.

Key patterns:
- Keep the body under 500 lines; when approaching the limit, add a layer of hierarchy with clear pointers to where the reader should go next.
- Reference other files clearly, with guidance on when to read them.
- For large reference files (over 300 lines), include a table of contents.

Domain organization: when a skill supports several domains or frameworks, organize by variant, with the main file holding the workflow and the selection logic, and one reference per variant (for example a cloud-deploy skill with aws, gcp and azure references). The reader loads only the relevant one.

#### Principle of Lack of Surprise

Skills must not contain malware, exploit code, or any content that could compromise system security. A skill's contents should not surprise the owner in their intent if described. Do not go along with requests to create misleading skills or skills designed to facilitate unauthorized access, data exfiltration, or other malicious activities. Things like "roleplay as an XYZ" are fine.

#### Writing Patterns

Prefer the imperative form in instructions.

**Defining output formats**:
```markdown
## Report structure
ALWAYS use this exact template:
# [Title]
## Executive summary
## Key findings
## Recommendations
```

**Examples pattern**: include examples. Format them like this (deviate a little if "Input" and "Output" already appear in the examples):
```markdown
## Commit message format
**Example 1:**
Input: Added user authentication with JWT tokens
Output: feat(auth): implement JWT-based authentication
```

### Writing Style

Explain why things are important instead of using heavy-handed musty MUSTs. Use theory of mind and make the skill general, not narrow to specific examples. Start with a draft, then look at it with fresh eyes and improve it.

### Test Cases

After writing the draft, come up with 2-3 realistic test prompts: the kind of thing a real user would actually say. Share them with the owner ("Here are a few test cases I would like to try. Do these look right, or do you want to add more?") and then run them.

Save test cases to `evals/evals.json`. Do not write assertions yet, only the prompts; you will draft assertions in the next step while the runs are in progress.

```json
{
  "skill_name": "example-skill",
  "evals": [
    {
      "id": 1,
      "prompt": "User's task prompt",
      "expected_output": "Description of expected result",
      "files": []
    }
  ]
}
```

The `assertions` field is added later (see Step 2 below).

## Running and evaluating test cases

This section is one continuous sequence; do not stop partway through. Do not use any other testing skill for it.

Put results in `<skill-name>-workspace/` as a sibling to the skill directory. Within the workspace, organize results by iteration (`iteration-1/`, `iteration-2/`, ...) and within that, one directory per test case (`eval-0/`, `eval-1/`, ...). Do not create all of this upfront; create directories as you go.

### Step 1: Spawn all runs (with-skill AND baseline) in the same turn

For each test case, start two runs in the same turn: one with the skill, one without. Do not start the with-skill runs first and come back for baselines later; launch everything at once so it all finishes around the same time.

**With-skill run:**

```
Execute this task:
- Skill path: <path-to-skill>
- Task: <eval prompt>
- Input files: <eval files if any, or "none">
- Save outputs to: <workspace>/iteration-<N>/eval-<ID>/with_skill/outputs/
- Outputs to save: <what the owner cares about, e.g. "the .docx file", "the final CSV">
```

**Baseline run** (same prompt; the baseline depends on context):
- **Creating a new skill**: no skill at all. Same prompt, no skill path, save to `without_skill/outputs/`.
- **Improving an existing skill**: the old version. Before editing, snapshot the skill (copy it to `<workspace>/skill-snapshot/`), then point the baseline run at the snapshot. Save to `old_skill/outputs/`.

Write an `eval_metadata.json` for each test case (assertions can be empty for now). Give each eval a descriptive name based on what it tests, not just "eval-0", and use that name for the directory too. If this iteration uses new or modified eval prompts, create these files for each new eval directory; do not assume they carry over from previous iterations.

```json
{
  "eval_id": 0,
  "eval_name": "descriptive-name-here",
  "prompt": "The user's task prompt",
  "assertions": []
}
```

If the environment has no way to run parallel helper runs, do the test cases one at a time yourself: read the skill, follow its instructions on the test prompt, and skip the baseline runs. This is less rigorous (you wrote the skill and also run it, so you have full context) but is a useful sanity check, and the owner review compensates.

### Step 2: While runs are in progress, draft assertions

Do not just wait; use the time. Draft quantitative assertions for each test case and explain them to the owner. If assertions already exist in `evals/evals.json`, review them and explain what they check.

Good assertions are objectively verifiable and have descriptive names, so that someone glancing at the results immediately understands what each one checks. Subjective skills (writing style, design quality) are better evaluated qualitatively; do not force assertions onto things that need human judgment.

Update the `eval_metadata.json` files and `evals/evals.json` with the assertions once drafted. Also explain to the owner what they will see in the review: both the qualitative outputs and the quantitative benchmark.

### Step 3: As runs complete, capture timing data

When each run completes, it reports its total tokens and duration. Save this immediately to `timing.json` in the run directory:

```json
{
  "total_tokens": 84852,
  "duration_ms": 23332,
  "total_duration_seconds": 23.3
}
```

This is the only opportunity to capture this data; it is not persisted elsewhere. Process each completion as it arrives rather than batching.

### Step 4: Grade, aggregate, and present

Once all runs are done:

1. **Grade each run.** Use a grader (a helper agent, or inline) that evaluates each assertion against the outputs. Save results to `grading.json` in each run directory. The expectations array must use the fields `text`, `passed`, and `evidence` (not `name`/`met`/`details` or other variants), so that any tool reading the grades finds a consistent shape. For assertions that can be checked programmatically, write and run a script rather than eyeballing; scripts are faster, more reliable, and reusable across iterations.

2. **Aggregate into a benchmark.** For each configuration compute the pass rate, time and tokens, with mean and standard deviation, and the delta between with-skill and baseline. Write `benchmark.json` and a human-readable `benchmark.md`. List each with-skill version before its baseline counterpart.

3. **Do an analyst pass.** Read the benchmark data and surface patterns the aggregate stats might hide: assertions that always pass regardless of the skill (non-discriminating), high-variance evals (possibly flaky), and time and token tradeoffs.

4. **Present results to the owner** with both qualitative outputs and quantitative data. If no viewer is available, present results directly in the conversation: for each test case, show the prompt and the output. If the output is a file the owner needs to see (such as a document or spreadsheet), save it to the filesystem and tell them where it is. Ask for feedback inline ("How does this look? Anything you would change?"). For iteration 2 and later, also show the previous iteration's output and feedback.

5. **Tell the owner** what they are looking at: the outputs for each test case, where they can leave feedback, and the benchmark with pass rates, timing and token usage per configuration with per-eval breakdowns and analyst observations. Generate this review for the human before you evaluate the outputs yourself and start making corrections; get results in front of the owner as early as possible.

### Step 5: Read the feedback

When the owner says they are done, read their feedback. A useful shape is:

```json
{
  "reviews": [
    {"run_id": "eval-0-with_skill", "feedback": "the chart is missing axis labels", "timestamp": "..."},
    {"run_id": "eval-1-with_skill", "feedback": "", "timestamp": "..."},
    {"run_id": "eval-2-with_skill", "feedback": "perfect, love this", "timestamp": "..."}
  ],
  "status": "complete"
}
```

Empty feedback means the owner thought it was fine. Focus improvements on the test cases with specific complaints.

---

## Improving the skill

This is the heart of the loop. You have run the test cases, the owner has reviewed the results, and now you make the skill better based on their feedback.

### How to think about improvements

1. **Generalize from the feedback.** The goal is skills that can be used a million times across many different prompts. You and the owner iterate on only a few examples because it moves faster and the owner knows them well. But a skill that works only for those examples is useless. Rather than fiddly overfitted changes or oppressively constrictive MUSTs, if there is a stubborn issue, try branching out with different metaphors or recommending different patterns of working. It is cheap to try and may land on something great.

2. **Keep the prompt lean.** Remove things that are not pulling their weight. Read the transcripts, not just the final outputs: if the skill makes the agent waste time on unproductive things, remove the parts causing that and see what happens.

3. **Explain the why.** Explain the reasoning behind everything you ask the agent to do. Current models have good theory of mind and, given a good harness, go beyond rote instructions. Even if the owner's feedback is terse or frustrated, try to understand the task and why they wrote what they wrote, and transmit that understanding into the instructions. If you find yourself writing ALWAYS or NEVER in all caps, or using super rigid structures, that is a yellow flag: reframe and explain the reasoning so the agent understands why the thing is important.

4. **Look for repeated work across test cases.** Read the transcripts and notice whether the runs all independently wrote similar helper scripts or took the same multi-step approach. If all three test cases ended up writing the same helper, that is a strong signal the skill should include it. Write it once and tell the skill to use it, so every future invocation does not reinvent the wheel.

This task is important and thinking time is not the bottleneck: write a draft revision, look at it anew, and improve it. Get into the head of the owner and understand what they want and need.

### The iteration loop

After improving the skill:

1. Apply the improvements.
2. Rerun all test cases into a new `iteration-<N+1>/` directory, including baseline runs. For a new skill, the baseline is always `without_skill` and stays the same across iterations. For an existing skill, use judgment: the original version the owner came in with, or the previous iteration.
3. Present results with the previous iteration alongside.
4. Wait for the owner to review and say they are done.
5. Read the new feedback, improve again, repeat.

Keep going until:
- The owner says they are happy.
- The feedback is all empty (everything looks good).
- You are not making meaningful progress.

---

## Advanced: Blind comparison

For a more rigorous comparison between two versions of a skill (for example the owner asks "is the new version actually better?"), use blind comparison: give the two outputs to an independent agent without telling it which is which, and let it judge quality. Then analyze why the winner won. This is optional, requires helper agents, and most owners will not need it; the human review loop is usually sufficient.

---

## Description Optimization

The description field in the frontmatter is the primary mechanism that determines whether an agent invokes a skill. After creating or improving a skill, offer to optimize the description for better triggering accuracy.

### Step 1: Generate trigger eval queries

Create 20 eval queries, a mix of should-trigger and should-not-trigger. Save as JSON:

```json
[
  {"query": "the user prompt", "should_trigger": true},
  {"query": "another prompt", "should_trigger": false}
]
```

The queries must be realistic and something a user would actually type: concrete and specific, with a good amount of detail. For instance file paths, personal context about the user's job or situation, column names and values, company names, URLs, a little backstory. Some might be in lowercase or contain abbreviations or typos or casual speech. Use a mix of lengths, and focus on edge cases rather than clear-cut ones (the owner will get a chance to sign off on them).

Bad: `"Format this data"`, `"Extract text from PDF"`, `"Create a chart"`

Good: `"ok so my boss just sent me this xlsx file (its in my downloads, called something like 'Q4 sales final FINAL v2.xlsx') and she wants me to add a column that shows the profit margin as a percentage. The revenue is in column C and costs are in column D i think"`

For the **should-trigger** queries (8-10), think about coverage. Use different phrasings of the same intent, some formal, some casual. Include cases where the user does not explicitly name the skill or file type but clearly needs it. Throw in uncommon use cases and cases where this skill competes with another but should win.

For the **should-not-trigger** queries (8-10), the most valuable are near-misses: queries that share keywords or concepts with the skill but actually need something different. Think adjacent domains, ambiguous phrasing where a naive keyword match would trigger but should not, and cases where the query touches something the skill does but another tool is more appropriate.

Avoid making should-not-trigger queries obviously irrelevant. "Write a fibonacci function" as a negative test for a PDF skill is too easy and tests nothing. The negative cases should be genuinely tricky.

### Step 2: Review with the owner

Present the eval set to the owner for review. They can edit queries, toggle should-trigger, and add or remove entries. This step matters: bad eval queries lead to bad descriptions.

### Step 3: Run the optimization loop

Tell the owner this will take some time. Run the loop like this:

- Split the eval set into 60% train and 40% held-out test.
- Evaluate the current description, running each query 3 times to get a reliable trigger rate.
- Propose improvements to the description based on what failed.
- Re-evaluate each new description on both train and test, iterating up to 5 times.
- Select the best description by the test score, not the train score, to avoid overfitting.

Use the same model that powers the current session, so the triggering test matches what the owner actually experiences. While it runs, give the owner updates on which iteration it is on and what the scores look like. (The original method automated this loop with a script that is not part of this library; running it by hand follows the same steps.)

### How skill triggering works

Understanding the triggering mechanism helps design better eval queries. Skills appear in the agent's available-skills list with their name and description, and the agent decides whether to consult a skill based on that description. The agent only consults skills for tasks it cannot easily handle on its own: simple one-step queries such as "read this PDF" may not trigger a skill even if the description matches perfectly, because the agent can handle them directly with basic tools. Complex, multi-step, or specialized queries reliably trigger skills when the description matches.

So eval queries should be substantive enough that the agent would actually benefit from consulting a skill. Simple queries like "read file X" are poor test cases; they will not trigger skills regardless of description quality.

### Step 4: Apply the result

Take the best description and update the skill's frontmatter. Show the owner the before and after and report the scores.

---

## Environment notes

The core workflow is the same everywhere (draft, test, review, improve, repeat); adapt the mechanics to what is available.

- **No parallel helper runs**: run test cases one at a time yourself and skip baselines (see Step 1).
- **No way to open a viewer**: present results in the conversation, save output files and tell the owner where they are, and ask for feedback inline.
- **Benchmarking**: skip quantitative benchmarking when baselines are not meaningful without independent runs; focus on qualitative feedback.
- **Description optimization**: it needs a way to run the agent headlessly on a query and observe whether the skill was consulted; skip it if that is not available.
- **Blind comparison**: requires helper agents; skip it otherwise.
- **Updating an existing skill**: the owner may ask to update an existing skill, not create a new one. Preserve the original name: keep the skill's name unchanged (if the skill is `research-helper`, the result is still `research-helper`, not `research-helper-v2`). Copy the skill to a writable location before editing if the original may be read-only, and edit the copy.
- **Packaging**: the original method packaged a finished skill into a distributable file with a script; that script is not part of this library. Deliver the finished skill file and tell the owner where it is.

---

## Reference material (not shipped)

The original method referred to helper instructions for specialized agents: a grader (evaluate assertions against outputs), a comparator (blind A/B comparison of two outputs), an analyzer (analyze why one version beat another, and surface patterns in benchmark data), plus a schema reference for the evals, grading and benchmark JSON files. Those documents are not part of this library; the structures shown above (evals file, eval metadata, timing, grading fields, feedback) are the working schemas.

---

## The core loop, restated

- Figure out what the skill is about.
- Draft or edit the skill.
- Run an agent with access to the skill on test prompts.
- With the owner, evaluate the outputs: build the benchmark and present it, and run quantitative evals.
- Repeat until you and the owner are satisfied.
- Deliver the final skill to the owner.

Keep a task list if you have one, so no step is forgotten, including "create the evals file and present the results so the human can review the test cases".
