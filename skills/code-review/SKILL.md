---
name: code-review
description: Use when reviewing a branch, pull request, or work-in-progress diff against repository standards and an originating spec.
---

Two-axis review of the diff between `HEAD` and a fixed point the user supplies:

- **Standards**: does the code conform to this repo's documented coding standards?
- **Spec**: does the code faithfully implement the originating issue / spec?

The local reviewer evaluates both axes separately and aggregates the findings without letting one axis mask the other.

## Process

### 1. Pin the fixed point

Whatever the user said is the fixed point (a commit SHA, branch name, tag, `main`, `HEAD~5`, etc.). If they didn't specify one, ask for it.

Capture the diff command once: `git diff <fixed-point>...HEAD` (three-dot, so the comparison is against the merge-base). Also note the list of commits via `git log <fixed-point>..HEAD --oneline`.

Before going further, confirm the fixed point resolves (`git rev-parse <fixed-point>`) and the diff is non-empty. A bad ref or empty diff should fail here, not inside the reviewer agent.

### 2. Identify the spec source

Look for the originating spec, in this order:

1. A spec path the user passed as an argument.
2. A spec under `docs/specs/` matching the branch or feature.
3. A plan under `docs/plans/` or task record under `.work/sdd/` matching the branch or feature.
4. An issue reference in commit messages, if the repo has an issue tracker configured.
5. If nothing is found, report "no spec available"; don't block review on tracker setup.

### 3. Identify the standards sources

Search the repo for every file that documents how code should be written. When `CODING_STANDARDS.md` or `CONTRIBUTING.md` exists, it must be on the list.

On top of whatever the repo documents, the Standards axis always carries the **smell baseline** below: a fixed set of Fowler code smells (_Refactoring_, ch.3) that applies even when a repo documents nothing. Two rules bind it:

- **The repo overrides.** A documented repo standard always wins; where it endorses something the baseline would flag, suppress the smell.
- **Always a judgement call.** Each smell is a labelled heuristic ("possible Feature Envy"), never a hard violation. Like any standard here, skip anything tooling already enforces.

Each smell reads *what it is* → *how to fix*; match it against the diff:

- **Mysterious Name**: a function, variable, or type whose name doesn't reveal what it does or holds. → rename it; if no honest name comes, the design's murky.
- **Duplicated Code**: the same logic shape appears in more than one hunk or file in the change. → extract the shared shape, call it from both.
- **Feature Envy**: a method that reaches into another object's data more than its own. → move the method onto the data it envies.
- **Data Clumps**: the same few fields or params keep travelling together (a type wanting to be born). → bundle them into one type, pass that.
- **Primitive Obsession**: a primitive or string standing in for a domain concept that deserves its own type. → give the concept its own small type.
- **Repeated Switches**: the same `switch`/`if`-cascade on the same type recurs across the change. → replace with polymorphism, or one map both sites share.
- **Shotgun Surgery**: one logical change forces scattered edits across many files in the diff. → gather what changes together into one module.
- **Divergent Change**: one file or module is edited for several unrelated reasons. → split so each module changes for one reason.
- **Speculative Generality**: abstraction, parameters, or hooks added for needs the spec doesn't have. → delete it; inline back until a real need shows.
- **Message Chains**: long `a.b().c().d()` navigation the caller shouldn't depend on. → hide the walk behind one method on the first object.
- **Middle Man**: a class or function that mostly just delegates onward. → cut it, call the real target direct.
- **Refused Bequest**: a subclass or implementer that ignores or overrides most of what it inherits. → drop the inheritance, use composition.

### 4. Review in read-only mode

Use the configured read-only `reviewer` agent when available. Otherwise, use an independent read-only review if the runtime permits it, or review the same evidence yourself and label it as a self-review. Give the reviewer the fixed-point diff, commit list, relevant standards, and spec path. Report the two axes separately as `## Standards` and `## Spec`; if no spec exists, say so rather than inventing one. No issue tracker is required.

The review request should include:

- The full diff command and commit list.
- The standards-source files found in step 3 and the smell baseline above.
- The spec contents or path, when available.
- A requirement to report concrete findings with file/line references, distinguish standards violations from judgement calls, identify missing or partial spec requirements and scope creep, and state `no spec available` when appropriate.

### 5. Aggregate

Present a one-line verdict first. Then report findings under `## Standards` and `## Spec` headings, preserving the distinction between the two axes. Each finding names severity and file/line. If there are no findings on an axis, say so. Do **not** merge or rerank findings, because the two axes are deliberately separate (see _Why two axes_).

End with a one-line summary: total findings per axis, and the worst issue _within each axis_ (if any). Don't pick a single winner across axes: that's the reranking the separation exists to prevent.

## Why two axes

A change can pass one axis and fail the other:

- Code that follows every standard but implements the wrong thing → **Standards pass, Spec fail.**
- Code that does exactly what the issue asked but breaks the project's conventions → **Spec pass, Standards fail.**

Reporting them separately stops one axis from masking the other.
