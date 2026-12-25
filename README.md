# QA Skills

Skills for Claude that check work the usual tests do not reach. Each one is a method you can repeat: it says what to
collect, which checks run before any conclusion is written, and it ends with a second reviewer who recomputes the result
without seeing your reasoning.

They were written after running each method for real and having an independent reviewer take the first result apart.
The checks that reviewer forced are now steps in the skill.

## The skills

| Skill | What it checks | What you get |
|---|---|---|
| [`qa-law-vs-code`](skills/qa-law-vs-code/SKILL.md) | Every rate, threshold, cap, day count and penalty a codebase attributes to law, against the current official source | A discrepancy sheet for a tax, labour or legal advisor. Report only: it never changes a value |
| [`qa-retention-autopsy`](skills/qa-retention-autopsy/SKILL.md) | Where and why viewers leave your short-form videos, and whether the "rules" drawn from analytics hold up | A rulebook where every rule is graded supported / weak / unsupported, with counter-examples, plus a safe-now and a test-first list |
| [`qa-defect-casefiles`](skills/qa-defect-casefiles/SKILL.md) | A repository's own fixed defects, the kind that compiled, passed and deployed while silently wrong, turned into teaching cases | Sanitised case files with a private appendix, each repro checked to really fail, ranked by where it teaches best |
| [`qa-synthetic-day`](skills/qa-synthetic-day/SKILL.md) | Whether the services of a multi-service system still agree after one simulated business day, edge cases included, on a local isolated stack | An invariant table (expected vs actual, read through each service's own API) and numbered findings with repro steps and numbers |
| [`qa-mutation-hunt`](skills/qa-mutation-hunt/SKILL.md) | Whether the tests on money and decision code would notice a one-character change (an operator, a constant, a rounding mode, a boundary), done by hand with no plugin | A catalogue with one verdict per mutant (killed / survived / not covered), a killing test for each survivor proved both ways, and separate lists of suspected product bugs and hard-coded constants |

## Why these exist

A first pass at any of these jobs produces confident, wrong answers.

- A law check called a value "ten times too high" when the real problem was that one flat number cannot represent a rule
  that differs by category. It called another value a default when the code used it as a ceiling, which reverses the
  risk.
- A retention analysis produced eighteen hook rules. After checking publish date, video length and sample size, none
  survived as a firm rule, and the "cliff" it had found sat at the same clock second in every video, which points at
  how the curve is measured and not at any script.
- A set of forty defect write-ups passed a keyword scan for private names. A full read still found one detail that
  identified the deployment, six code examples that did not demonstrate their bug, and three near misses written up as
  if they had happened in production.
- A simulated day passed thirteen checks between billing, stock and the ledger. The books agreed with each other because
  every side had recorded the same wrong thing; only a check tying what was billed to what physically left the shelf
  showed it.
- A mutation run on calculation code began with a guess, from test names, of which changes the tests would catch. The
  guess was wrong in both directions: most changes marked as weakly covered were caught, and nine that first looked
  like survivors had never been reached by any test, because a test matched the class by name without ever building
  it.

So the skills make you trace before you judge, label your sources and your evidence honestly, list the counter-examples
beside each claim, and hand the result to a reviewer before anyone acts on it.

## Install

As a plugin:

```
/plugin marketplace add secdevhub/claude-qa-skills
/plugin install qa-skills@secdevhub-qa-skills
```

Or copy one folder from `skills/` into your project's `.claude/skills/`.

Requirements: `qa-retention-autopsy` ships one helper, `confound.py`, which needs Python 3.8+ and no other packages.

## Project notes

Each skill reads a `LOCAL.md` beside its `SKILL.md` if you add one. Put your own specifics there: the names of your
annotations and stores, your regulators and source sites, your channels, your thresholds, your stack's start commands. Keep that file out of any
public copy. With a plugin install, copy the skill into `.claude/skills/` if you want a `LOCAL.md` beside it, because the plugin cache is replaced on update.

## Licence

MIT. See [LICENSE](LICENSE).
