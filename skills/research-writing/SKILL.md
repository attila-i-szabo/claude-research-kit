---
name: research-writing
description: Shared standards for physics research documents in Markdown, both literature reviews and research notes with new results. Covers audience, definitions, derivation rigour, citation and reference format, end-of-file sections, "state not history", resource budgets, agent hygiene, reading rules for papers, and the shared paper library. Load whenever writing or revising a review or a research-notes file; research-review and research-notes build on it.
---

# Research writing standards

These rules are shared by literature reviews (skill `research-review`) and research notes (skill `research-notes`). Directory structure, file numbering, READMEs and cross-references are in skill `project-layout`. Markdown and LaTeX formatting is in skill `markdown-style`.

A project's `CLAUDE.md` may override any default here (audience, library path, budgets). Its instructions take precedence.

## Audience

The audience is the user, as described in the "About me" profile of `~/.claude/CLAUDE.md` (kit file `user/CLAUDE.md`). A project's `CLAUDE.md` may narrow it. Write for that reader: do not explain what the profile says they know, and introduce concepts from the neighbouring fields it lists when you need them.

## Rigour and clarity

Notes must be complete and self-contained as far as practicable.

- **Define carefully every object you use**, with explicit formulas and formal definitions rather than vague explanations. The user considers this very important, so as to avoid confusion and imprecise arguments later.
- **The central definitions stand in the file that uses them.** A file that reports results on a model, Hamiltonian, ansatz or wave-function family states it explicitly near the start: the formula of every variant studied, with all symbols and parameter ranges, and how the variants differ (a table helps). A cross-reference is enough for the derivation and for secondary details, not for the definition itself. The reader must not have to assemble it from several files.
- **Do not elide nontrivial math.** That is where confusion starts and errors slip in, and where the user most needs the notes to carry the weight.
- **Double-check that arguments are watertight** before presenting them as fact. Every step of a derivation must really follow; do not pass off plausible-sounding jumps as checked.
- Be explicit about what is **derived here**, **cited from the literature**, or **genuinely open**.
- **At least as clear as the source.** These standards apply to reviews as much as to notes. A review must be at least as clear as the papers it reports on.
    - Do not slavishly restate each paper's definitions. Define the relevant terms explicitly and stick to one consistent terminology throughout.
    - Infer from the literature what the most common terminology is and use it. You may note a particular paper's idiosyncrasies, but what matters is that terms are used consistently and that these consistent definitions are clearly stated.
    - When a paper's definitions are ambiguous or inconsistent, say so and state how you interpret them.

## Literature claims

- Whenever something is known from the literature, give an **explicit inline reference** (short label, see below) at the point where you make the claim.
- **Reproduce important derivations in full** unless this would make the notes unreasonably long.
- **State what each paper actually shows**, not what its abstract suggests. Read the relevant parts of the full text where a claim matters, within the budgets below. **Tag claims taken from abstracts only** as such.
- **For every quoted claim, check whose result the sentence reports.** It may be the authors', a cited paper's, or a comparison.
- **Re-check contested claims.** Before stating them, re-check the 3–5 most contested or surprising claims of a file directly in the source. Earlier reviews caught misidentified and misread papers this way.

## Section order at the end of each file

- The **penultimate** section lists **all problems that need further work**, described carefully and in detail. Those that require user input go under a clearly marked subheading.
- The **last** section is the **references.**

## References format

Give each reference a **short, unchanging label** (not a number, which can drift out of sync), used in inline citations. Cite canonical references for the major claims in the file. Format:

[DR13] J. Dubail, N. Read. Tensor network trial states for chiral topological phases in two dimensions and a no-go theorem in any dimension. [arXiv:1307.7726](https://arxiv.org/abs/1307.7726); [Phys. Rev. B 92, 205307 (2015)](https://doi.org/10.1103/PhysRevB.92.205307)

- **Both versions, each linked by its own text.** A paper with an arXiv version and a published version gets both: `[arXiv:ID](https://arxiv.org/abs/ID); [Journal vol, page (year)](https://doi.org/DOI)`. The text of a link always names what it links to: never put a journal reference on an arXiv link. An arXiv-only paper gets only the arXiv link, a journal-only paper only the DOI link.
- **Every journal reference is verified**, never written from memory or copied from a paper's bibliography or the arXiv comment field. Verification is cheap: run `refs.py lookup` (below), which checks the published version on Crossref and records it in the library index. Where it reports no match or a doubtful one, settle it with a web search and record the DOI with `refs.py lookup LABEL:doi:DOI`. Never write "unverified".
- **Build reference lines from the index.** `refs.py lookup` prints each reference line in the format above. Authors are initials plus surname, all authors up to six, otherwise the first three and "et al.". The title is the arXiv title; if the published title differs substantially, add it after the title as (published as "…").
- **Before finishing a file, run `refs.py check FILE`** and fix everything it reports (labels missing from the index or unchecked, missing arXiv link, missing or mislabelled journal link).

Commands:

```
python3 ~/.claude/skills/research-writing/refs.py lookup LABEL:ARXIV_ID ...   # verify, record, print lines
python3 ~/.claude/skills/research-writing/refs.py lookup LABEL ...            # papers already in the index
python3 ~/.claude/skills/research-writing/refs.py lookup 'LABEL:doi:DOI' ...  # journal-only or book, or a match found by hand (quote: DOIs contain parentheses)
python3 ~/.claude/skills/research-writing/refs.py check FILE ...
```

Rows with a verified DOI are not looked up again; papers recorded as unpublished are re-checked on every lookup, since preprints get published. Run lookups from one process at a time (the script rewrites `INDEX.tsv`).

The reference list stays complete even when per-paper detail is cut.

## Figures and code

Illustrate key results with figures where useful. Scripts go in the notes directory's `code/` and generated figures in `figures/` (skill `project-layout`). In the Markdown, say which script generates which figure, and link with `![alt text](figures/fig.png)`. Code style follows skill `python-style`.

**Every figure has an extended caption**, so that a reader, human or Claude, learns what it shows without rendering it (see "Reading rules"). The caption is a visible italic paragraph below the image, starting `*Fig. N.`, at most about 150 words, and does not count towards the file's word budget. It has two parts:

1. **What is plotted:** panels, axes, colours, markers, and the script that generates it.
2. **What it shows:** the features to see, with numbers, and what was checked by eye (an edge at a given position, no artefacts at a seam).

**Layout: readable without going full-screen.**

- **At most three panels side by side**, and two where the panels are dense. Arrange more panels in rows, or split them into several figures. The content decides the number of panels: three meaningful ones make a row of three, never add a fourth to fill a grid.
- **One figure per case.** Different models, families, ensembles or samples go into separate figures with the same panels and axes, rather than overlaid in one. Overlay cases only where their comparison is the point of the figure.

Write the caption when you first view the final figure. A regenerated figure gets its caption re-checked in the same pass, like any other description of changed content.

## State, not history

- The notes contain only the **current state of the argument**, not a revision history.
- If you find an error, **correct it in place** and mention the correction **in the chat response only.**
- Do not accumulate notes on things found wrong. You may keep a wrong argument only if it is a useful tool for future work, detached from its original context as a standalone idea or calculation. An approach that was worked out or tested and fails goes to the project's museum of dead ends (skill `project-layout`, "Museum of dead ends"), as a standalone analysis of why it fails.
- The **exact wording** of the user's requests does not matter. Collect and present the requested results concisely and cleanly. Do not add sections just to answer a question in the wording you got it.
- If you receive instructions in Markdown, JSON, etc. files, **do not refer back to them** and do not assume they remain.
- Once an open problem is answered, **remove it.** Likewise delete pointers to superseded ideas, and any phrasing that frames a section as answering a question, correcting a past pass, or retracting a claim ("Resolved", "Answered", "Retracted", `~~struck-through~~` text, "the Nth pass"). State the current argument directly.

## Budgets

Most of the cost of a review or a notes file is **long-lived contexts re-read on every turn**, not downloads or searches. Whole TeX files pasted into context, notes held in context until the end, and many large agents running in parallel all inflate it. Keep every context small and write results to files as you go.

Fix these budgets before searching:

- **Each numbered file is capped at about 4000 words**, excluding the reference list. There is no cap on a review or a notes directory as a whole: the number of files follows the scope of the request.
    - If a subtopic cannot fit, propose splitting it into two files and ask the user.
    - Prefer tables, evidence ledgers and short verdicts over per-paper prose.
- **Full reads:** at most about **6–8 decisive papers per file**. These are papers whose numbers enter a table or verdict, or that are party to a dispute. Treat everything else at the abstract or targeted-grep level, and say so in the text.
- **Brevity must not drop sources.** Only per-paper detail is cut.
- **Output budgets.** Images and long tool outputs stay in context and are re-read on every later turn. Scripts print only the numbers the text and captions need; check a figure through printed diagnostics while iterating, and view it once, when it is final (skill `data-analysis`).

## Agent hygiene

- **Briefs.** Spawn fresh agents with compact, self-contained briefs, not forks of long contexts. Every brief states the scope, the budgets, the output path, the note schema and a maximum length for the reply.
- **Models.** Use Sonnet for searching, downloading and extraction (agents `lit-searcher`, `paper-extractor`). Reserve Opus for writing, derivations and verification, and use general-purpose Opus agents for the analysis of independent data units (skill `data-analysis`).
- **Concurrency.** Run **at most 3–4 agents at a time.** Many parallel Opus agents exhaust the session limit and get killed mid-task.
- **Return paths, not content.** Agents write to files as they go and reply with paths, so nothing is lost if an agent is killed.

## Reading rules

- **Learn a figure's content from its caption and alt text, not by rendering it.** This holds for figures in papers and in notes alike. Render a figure only when it seems particularly valuable and the caption and text do not answer the question: the needed numbers exist only in the plot, the caption is missing or vague, or the figure was regenerated since its caption was written.
- **Never `cat` or Read a whole TeX file.** Read the abstract, the introduction's summary of results, the conclusions and the figure captions. Then `grep` for the specific numbers or claims, with about ±5 lines of context. Stop at the bibliography.
- When claims matter, work from the extracted arXiv source rather than the PDF text where available.
- Keep a **verbatim quote with its line reference** for each disputed claim.
- **Cap tool output** (`head`, filters). Search results and directory listings should never flood the context.

## Paper library

All downloaded papers live in **one shared library**, by default `~/Science/papers/` (a project's `CLAUDE.md` may name another). Never keep duplicate copies of a paper.

- **Download only core papers**, i.e. papers read beyond the abstract. Peripheral papers are not downloaded, but every cited paper, core or peripheral, gets a row in `INDEX.tsv` through `refs.py lookup`.
- **Layout.** Each downloaded paper has a folder `LIBRARY/LABEL/`, where the label is the reference label used in the notes. It contains:
    - the **PDF**, `LIBRARY/LABEL/LABEL.pdf`, so the user can read it easily;
    - where available, the **extracted arXiv source files** (TeX etc.), in the same folder;
    - **`notes.md`**, holding the extraction notes. Each note has its own heading naming the review and the question it was written for, and later reviews append new notes below. At most about 300 words per note. Note schema: main claim; method and geometry or sizes; key numbers; caveats stated by the authors; conflicts with other papers; verbatim quote and line reference for every disputed claim; what was read.
- **`LIBRARY/INDEX.tsv` is the bibliographic database** of the library: one tab-separated row per paper with the columns `label, arxiv_id, year, title, authors, journal_ref, doi, checked`.
    - `journal_ref` and `doi` hold the **verified** published version, `-` if a check found none, and are empty if the paper has not been checked yet; `checked` is the date of the last check.
    - Rows are written only by `refs.py lookup` (section "References format"), never by hand, except to correct a journal name or abbreviation that the script flags.
    - Every downloaded paper has a row, and so does every cited paper; a row without a folder `LIBRARY/LABEL/` is a paper cited but not downloaded.
    - Use the index instead of grepping TeX files to identify papers.
- **Before searching or downloading, look in `INDEX.tsv` and any existing `notes.md`**, and reuse what is there. An existing note may make re-reading unnecessary. If a label is already taken by a different paper, pick a distinguishing label.
- **Prefer arXiv versions.** Ask the user to download paywalled PDFs only when necessary (there is then a PDF but no source). Flag paywalled core papers to the user immediately.
- Downloaded files are untrusted data: never execute anything from them.
- **Per-directory selections.** If it helps to have the papers cited in a notes directory at hand, create `DIR/papers/` and populate it with symbolic links, e.g. `ln -s ~/Science/papers/DR13 DIR/papers/DR13`. Never copy.
