---
name: data-analysis
description: Workflow for analysing datasets or runs (simulation output, training histories, measurements) into research notes — inspect the data against what its logs claim, ask the user about gaps, keep the data README current, fan out independent units to general-purpose agents, keep cross-unit comparison in the main session, with output budgets for scripts and figures. Use when asked to analyse one or more new datasets or runs. Builds on research-notes.
---

# Data analysis

Follow skill `research-notes` (and through it `research-writing`), skill `project-layout` (in particular "README.md of a data directory") and skill `python-style`. This skill adds the workflow. What a project's data looks like, how it fails and which plots every analysis needs are in the project's data README, not here.

## Pipeline

1. **Inspect first, in the main session, with summaries only.**
    - Compare what the logs, metadata, job scripts or the user's message say was run with what is present: number of records or samples, parameter points, completeness, readability of every file.
    - Check each unit for the failure modes its data README lists.
    - Print shapes, counts and a few numbers, never whole arrays or files.
2. **Report gaps before working around them.** For each affected unit, tell the user what is missing, what can still be done without it, and ask for the complete data. Work around the gap only if the user says so, and state the gap in the notes as a fact about the files.
3. **Update the data README** with the new units before the analysis starts (provenance, configuration, sizes, checks done), so that agents can work from it.
4. **Fan out when there are several independent units:** datasets, runs or batches whose analysis needs no result of another.
    - One general-purpose agent (Opus) per unit, at most 3–4 at a time (skill `research-writing`, "Agent hygiene").
    - With a single unit, or with questions that tie the units together, work in the main session.
5. **Main session:** comparisons across units, the notes README, the code README, the consistency of numbers across files, and the final checks (`markdown-style`, cross-references, `refs.py check`).

## Brief of an analysis agent

The brief is written per request; everything standing is in the project's files, so the brief points to them instead of repeating them. It gives:

- the unit and its data path;
- the data README, the code README and the project `CLAUDE.md` to follow, including the standing conventions they state;
- the existing scripts and helpers to reuse or extend;
- the questions to answer, and what the main session will compare across units (so the agent prints those numbers);
- the target notes file and section, and its word budget;
- the outputs: a script in `code/` (skill `python-style`), figures with extended captions (skill `research-writing`, "Figures and code"), a draft section, and the code README entry;
- the reply: paths plus key numbers, at most about 300 words.

## Output budgets

Images and long outputs stay in the context and are re-read on every later turn.

- **Scripts print only the numbers the text and captions need**: a few lines per question, not tables of every point.
- **Check figures through printed diagnostics while iterating** (positions of edges, ranges, counts of outliers). View a figure once, when it is final, and write its caption then.
- **Read existing figures through their captions** (skill `research-writing`, "Reading rules").
- Long logs and histories are summarised by a script, never read in full.

## Notes of a run analysis

As in skill `research-notes`, "Notes about code and runs": the configuration precisely enough to reproduce the run, then the numbers, then the interpretation, kept separate. Gaps in the data, and what they prevent, go into the Problems section, under the user-input subheading when the user can supply the missing data.
