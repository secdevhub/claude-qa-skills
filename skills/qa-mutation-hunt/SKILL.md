---
name: qa-mutation-hunt
description: >
  Hand-rolled mutation testing for money and decision code, in any language and
  build tool, with no plugin and no new dependency. Write a catalogue of
  one-line mutants (a changed operator, constant, rounding mode or boundary),
  machine-check that every file:line and original text matches the tree, apply
  them one at a time against the tests that should cover them, and record
  KILLED / SURVIVED / NOT COVERED. Then write the smallest test that kills each
  survivor and prove it fails with the mutant and passes without. Use when asked
  "if this calculation were wrong by one character, would any test notice?", for
  a test-quality audit of pricing, tax, interest, fee, discount, rounding or
  eligibility code, or before trusting a green suite on code that moves money.
---

# /qa-mutation-hunt — would any test notice a one-character change?

A green suite only proves the tests pass, not that they would fail if the code were wrong.
This skill measures that directly: change the code by one small step, run the tests that
claim to cover it, and see whether any of them turns red.

Everything here is by hand: a text substitution on one line, a test run, a revert. No
mutation-testing plugin is needed, and none may be added to the project.

If a `LOCAL.md` sits next to this file, read it first: it holds this project's test command, filter syntax, test-count hook and known traps. Never copy it into a public report.

## Inputs
- `$ARGUMENTS` = the area to hunt in (a package, a module, or "all money code"). Optional: a cap on mutants, a list of files to skip.
- Constraints to confirm before starting: may you push or open a pull request? (default: no, commit locally only); how much disk and memory may builds use; may two builds run at once? (default: one at a time).

## Step 0 — Preconditions (cheap)
1. Read the project's own test-run instructions. Find the command that runs only the fast unit tests of one module, and the way to filter by test class.
2. Free disk space. A build per mutant is cheap, but the first build in a fresh checkout can be large. Write down the threshold at which you stop and report.
3. Work on a branch or worktree where a stray edit cannot reach anyone else. Confirm `git status` is clean.

## Step 1 — Choose targets (money and decisions only)
Pick code where a wrong result costs money or makes a wrong yes/no decision:
- amounts: price, tax, fee, discount, interest, depreciation, exchange-rate conversion, salary or settlement totals;
- rounding and scale (the digit after the cut decides everything);
- thresholds and boundaries: "at least", "more than", caps, floors, tiers, grace periods, eligibility ages;
- allocation and splitting: remainders, last-instalment fixes, pro-rata;
- sign and direction: refund versus charge, gain versus loss, debit versus credit.

Skip getters, mapping code, logging, formatting and anything with no business meaning.
List, for each class, whether any unit test mentions it by name. Classes with no test at all are
the cheapest wins: they are almost always NOT COVERED (unless a tested caller reaches them), so spend your effort on writing the first test.

## Step 2 — Write the catalogue
One row per mutant, kept in a script or table you can run, not in prose. Fields:

| Field | Meaning |
|---|---|
| id | stable, e.g. `PRC-07` (area prefix + number) |
| file:line | exactly one line |
| original | the exact text on that line that will be replaced (must occur once on the line) |
| mutant | the replacement text |
| why | the real-world bug this stands for, in one sentence |
| tests | the tests that ought to kill it |
| guess | your pre-run guess: `KILL?`, `WEAK` or `UNCOVERED` |

Mutant types worth writing by hand (each is a common real defect):
- relational operator flip at a boundary: `>=` to `>`, `<` to `<=` (the off-by-one that decides whether the edge value pays);
- arithmetic operator swap: `+` to `-`, `*` to `/`, `subtract` to `add`;
- a term dropped from a sum or a chain: `.add(tax)` removed;
- constant nudged: `100` to `10`, `12` to `13`, `0.5` to `0.05`;
- rounding mode changed: `HALF_UP` to `DOWN` or `FLOOR`; scale changed: 4 digits to 2;
- `min` to `max`, `max` to `min` on a cap or floor;
- sign lost: drop an `abs()` or a negation;
- wrong variable of the right type (gross used where net belongs);
- default or fallback value changed (the branch used when configuration is missing);
- condition negated, or a guard clause removed;
- loop or index off by one in an accumulation.

Rules for a good mutant: it compiles; it is one line; it changes behaviour for some input a user could
really supply; it is not a duplicate of another mutant on the same line.
Two mutants may share a line only if their `mutant` texts differ.

## Step 3 — Machine-check the catalogue before running anything
Write a `verify` command in the catalogue script. For every row it must confirm that the file exists,
that line N exists, that `original` occurs on that line, and that it occurs **exactly once**.
Run it after every edit to the catalogue and again right before the run: line numbers drift when
anyone commits. A catalogue with one mismatch is not ready; fix the row, do not skip it.
Give the same script `apply ID` (replace once, write the file back otherwise byte-identical, same line endings)
and `render` (markdown table). Keep this script outside the repository.

## Step 4 — Map each mutant to its covering tests
For each mutated class, list the test classes that reference it by name (search the test tree for the
class name as a whole word) and add the ones you know exercise it indirectly. If nothing references it, guess UNCOVERED and still run it: record NOT COVERED only from an executed-test count of zero or a line shown to be unreached. Do not assume coverage either way: a short search is cheaper than a wrong claim.
Exclude only tests that cannot assert on a calculation (architecture rules, pure rendering sweeps), and say so.

## Step 5 — Record the pre-run guess, then run
Write `KILL?` (a named test obviously pins this), `WEAK` (tests exist but none names this boundary or
rounding) or `UNCOVERED` (no test of the class) **before** any run. At the end compare guess to
measurement: the gap between them is the useful finding, because it shows where reading test names misleads.

Run order: `UNCOVERED` first, then `WEAK`, then `KILL?`. The `KILL?` group is the control: if mutants
you expected to die survive, your method is broken, not the tests.

## Step 6 — Run one mutant at a time
For each mutant, in a loop you script and can resume:
1. Confirm the production source folders are clean (no diff, no untracked files) and free disk is above your threshold.
2. Run the covering tests **without** the mutant once per distinct test set (the baseline). If the baseline
   is red, record which tests are red; a mutant only counts as killed by a test that was green at baseline.
3. Apply the mutant (the script's `apply`), run the same tests, then revert **in a `finally` path** (`git checkout -- <file>`).
4. Confirm the production source folders are clean again. If they are not, stop the whole run and report.
5. Append one line of result (id, verdict, counts, names of killing tests, seconds) to a results file outside the repo.
Run it in the background, never two builds at once, and never kill a build process you did not start.

## Verdicts
- **KILLED**: at least one test that passed at baseline failed with the mutant.
- **SURVIVED**: tests that cover the class ran, and all passed, with the mutant in place.
- **NOT COVERED**: no test ran. This includes: no test reaches the class, directly or through a caller; the filter matched nothing;
  the run executed zero tests; the build served the result from cache.
- **INVALID**: the mutant does not compile. It says nothing about the tests; fix or drop it.
- **EQUIVALENT**: no input can tell the mutant from the original (see below). Excluded from the kill rate.

**"Zero tests ran" must never count as survived.** A run filter that matches nothing can still exit 0,
so exit codes prove nothing. Read the executed-test count from the build's own test report or from a
small listener script kept outside the repo, and treat a count of zero as NOT COVERED.
A subtler case: tests ran and passed, but none of them ever constructs or calls the mutated class
(they merely import a type from its file). Check before calling that a survivor; if no test reaches
the line, the honest verdict is NOT COVERED with the reason stated.

Kill rate per area = KILLED / (KILLED + SURVIVED + NOT COVERED), counted over the measured run only, before any new test is added; INVALID and EQUIVALENT are left out of the denominator. If you re-run after Step 7, report that rate separately and label it. Report the three counts separately as well, never only the percentage.

## Equivalent mutants
A mutant is equivalent when no input distinguishes it: `x >= 0` to `x > 0` where the zero case adds zero
either way; swapping two terms of a commutative sum; changing a value that is immediately overwritten.
Argue it in one sentence in the report and exclude it. Do not write a test for it, and do not count it as a survivor.
When in doubt, try to build a distinguishing input for five minutes; if you find one it is not equivalent.

## Step 7 — Write the smallest killing test for each survivor
- Smallest means one new test method, or one new small class where none exists, using the project's existing test style and mocks.
- Choose values so the mutant and the original differ visibly: for a boundary, test the boundary value itself
  and one step either side; for rounding, use an input whose next digit is exactly 5 (and one just below);
  for a cap, an input just over it; for a sum with a dropped term, make every term non-zero and different.
- Assert exact figures with a decimal comparison (compare numerically, not by string), never `isNotNull` or a wide tolerance.
- One test may kill several mutants; list every mutant it is meant to kill in its display name or comment.
  Never put mutant ids or ticket numbers in the production code.
- **Prove it both ways**: apply the mutant, the new test must fail; revert, the new test must pass.
  Record both results. A test that was never seen failing is not a killing test.
- Only add test code. If the only way to kill a mutant is to change production code, report it and move to the next survivor.

## Step 8 — Separate real product bugs from test gaps
While reading code you will see behaviour that looks wrong rather than untested. Do not fix it in this run.
For each suspicion write the exact input, the expected figure, the figure the code gives, and what the
two readings are (defect, or deliberate design). Then write one test that pins the actual behaviour and
state plainly whether the suspicion was proved, refuted or is a policy question. Keep bugs, test gaps and
hard-coded-constant findings in three separate lists in the report.

## Guards (do not skip)
- **Never commit a mutant.** Before every commit, `git diff --cached --name-only` must list nothing outside your test folders and the report (for a Maven/Gradle layout, `git diff --cached --stat -- 'src/main' '*/src/main/*'` must print nothing). Commit only new tests and the report.
- Run the catalogue script from outside the repository so a crashed run cannot leave it half-applied inside.
- After an interrupted run, `git status` and `git diff` before anything else; revert stray edits by file.
- Do not push or open a pull request unless you were told you may; CI minutes are a real cost.
- Do not change build files, add dependencies or edit CI to make a mutant run.

## Independent check
Have someone who did not write the mutants (a fresh agent or a person, given the catalogue and results, not your reasoning) re-run a sample: at least five mutants chosen by them, covering each verdict, plus every
new killing test both ways. Disagreement on any verdict means the harness is suspect; fix it before reporting.

## Report
One file, in this order: status and counts; method in five lines; catalogue table with the final verdict
column; kill rate per area; survivors and the new test that kills each; real-bug list (input, expected, actual);
hard-coded-constant list; "not run and why" with exact numbers; how to re-run. State what you did not
measure (equivalent mutants unproven, integration tests skipped, code never reached).

## Traps (each one cost time)
1. **A test filter that matches nothing exits 0.** Always read the executed-test count.
2. **The build cache can replay a test result.** A replayed run executes nothing; disable the cache for mutant
   runs or the count will read zero and the mutant will look uncovered, or worse, look green.
3. **Baseline first, per distinct test set.** A test that was already red turns every mutant into a false kill.
4. **Mutated source left behind** after a crash, a timeout or an abort breaks the next run and may get committed. Revert in a `finally`, check the tree after every run.
5. **New test files in the tree during a run.** An untracked file fails any clean-tree check not scoped to production folders, and
   a test that does not compile breaks every later mutant. Draft tests outside the tree; move them in after the last mutant.
6. **Build output folders may be excluded** from your tools. Read results through a listener script or the build's console, not by opening report folders.
7. **Line numbers drift** the moment anyone commits. Re-run `verify` immediately before applying.
8. **A line that contains the original text twice** makes a blind replace ambiguous. The checker must demand exactly one occurrence.
9. **Rewriting a file can change its trailing newline or line endings.** The apply step must write back exactly what it read, otherwise the revert shows a diff that is not yours.
10. **Rounding mutants need the right input.** If every test value is an exact multiple, `HALF_UP` and `DOWN` agree and the mutant survives for a reason that is about the data, not the assertions.
11. **Default and fallback branches** run only when configuration is missing. Tests that always stub the configuration never reach them; a mutant there survives until a test leaves the value unset.
12. **Named is not covered.** A test class that mentions the production class (a type import, a constructor check) does not necessarily execute the mutated line.
13. **Mocks hide arithmetic.** If the money value comes straight from a stubbed collaborator and is only passed through, a mutant in the arithmetic is never exercised; the test must feed raw inputs and assert the computed output.
14. **Strict mock frameworks** fail a test on an unused stub, which can make a mutant look killed for the wrong reason. Check the failure message of each kill, not only the count.
15. **Integration tests** need services (a database) you may not have; do not run them, and say so. A mutant whose only covering test is an integration test is NOT COVERED by unit tests, not a survivor.
16. **Two build processes at once** corrupt each other's outputs and exhaust memory. One at a time, and pause (do not loop on retry) if memory pressure fails a build.
17. **Equivalent mutants inflate the survivor list.** Look for them while writing the catalogue, not after.
18. **A shell wait loop that greps the process list can match itself** and never end; wait on the process id instead.
19. **Local hooks or pre-commit guards** may block a write or a commit. Read the message, satisfy it, and never bypass it.
20. **Report the pre-run guess next to the measurement.** Without it you cannot say whether the audit changed anyone's mind.
21. **A first killing test often does not kill.** If the mutant swaps one lookup for a neighbour (floor to ceiling, previous to next), the test must put the two neighbours at different values and ask for a point where they disagree; with equal values both lookups agree and the mutant stays green. Run the proof, read the result, adjust the data, run it again.
22. **Scope the clean-tree check to production folders** once you start adding tests. New untracked test files are expected; a stray edit in production code is not.
23. **A "mocks of everything" fixture is the quickest way to a first test**, but copy the project's existing fixture for the class rather than inventing constructor arguments; the construction order is where hand-written fixtures fail to compile.
24. **Rate the cost honestly.** With an incremental build a mutant usually costs seconds to a minute, so a few hundred is an afternoon of machine time, not days. Plan the disk and memory budget, not the clock.

## Done when
- the catalogue verified clean before the run and the production source unchanged after it;
- every mutant has exactly one verdict, or is listed under "not run" with the reason and a count;
- every survivor and every uncovered mutant has a killing test proved both ways, or an explicit reason it does not;
- no production file is in the diff, and the report states how to re-run.
