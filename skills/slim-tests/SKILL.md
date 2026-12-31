---
name: slim-tests
description: Review existing tests in any project, find the useless or bloated ones (typically AI-written), and after the user approves, remove or shorten them without losing bug protection. Use whenever the user says "slim tests", "review these tests", "deslop tests", "test slop", "useless tests", "too many tests" or "are these tests any good", wants tests cleaned up on a branch, in a folder or before a PR, or asks for the rules for writing new tests (`/slim-tests rules`), even if they don't name this skill. Not for building a feature test-first, debugging one failing test, setting up a test runner, general code review, or speeding up CI config.
---

# Slim tests

AI agents add a test for every small change. Many only repeat the code: they break on refactors and catch nothing.
A deleted regression test is worse, because then a real bug ships. Be bold about junk and careful about evidence.

Ask of every test: **what realistic bug would make only this test fail?**

| Answer | Mark |
| --- | --- |
| None | DELETE |
| A bug that another test already catches | MERGE if it holds a case worth moving, otherwise DELETE |
| A good one, but the assertion would miss it | FIX |
| A good one, in far more code than it needs | TRIM |
| A good one, tested well | KEEP |

## Scope

- `/slim-tests`: test files added or changed on this branch: `git diff --name-only --diff-filter=ACMR "$(git merge-base
  HEAD <base>)"` plus untracked files. `<base>` is the branch PRs target, such as `origin/develop` or `origin/main`.
- `/slim-tests <path>`: that file or folder.
- `/slim-tests rules`: read `references/writing-tests.md`, answer from it, and stop.

## Workflow

1. **Record the baseline**, so the result can be measured and old failures aren't blamed on the cleanup. Run the
   scoped test files with coverage limited to the source they cover (Jest: `--coverage --collectCoverageFrom`). Note test count, lines,
   run time, coverage and failures. To tell old failures from new ones, run the
   same files on the merge-base in a temporary worktree.
2. **Read each test and the code it covers.** Read `references/criteria.md` first, and the
   project's own test rules (`CLAUDE.md`, `.claude/rules/`, docs for the area); they win over this skill. Judge the assertion, not the name: AI-written names often promise more than the test
   checks. Before calling something junk, read the comments around it and `git log` for the file; a ticket or crash there
   means it pins a real bug.
3. **Show the table and stop for a yes.** Deletions are the user's decision, so edit nothing before it. If the request
   already approves the edits, show the table and carry on. Approval covers the marks shown: ask again if one gets
   harsher.
4. **Edit in small batches**, running the file after each. Move an assertion to its new home before deleting the old one,
   so nothing is unprotected in between. Then remove mocks, helpers and imports nothing uses any more.
5. **Break the code on purpose** wherever a test was merged, or deleted because another covers it. Coverage shows that
   code ran, not that a bug would be caught. Copy the source file to a new folder from `mktemp -d`
   (other agents may share the usual temp folder), plant the bug the removed test would have caught,
   and check that a remaining test fails. Restore from the copy and compare the two: `git checkout` would also wipe
   the user's uncommitted work. If nothing failed, put the test back. Skip this only where there was no behaviour to
   protect, and say so.
6. **Verify and report.** Run the scoped tests, then the project's type check and lint. Report before and after: tests, lines, run time, coverage, plus each planted bug
   and the test that caught it.

## Output

Start the reply with the table, with no summary above it, then one line of counts. Give every test its own row (`it.each` is
one row), even when several share a reason: the user approves deletions test by test, and a grouped row like "4 constants
tests" hides what goes. For several files, put the file name in a row's first cell or use one table per file.

| Test | Mark | Reason | What still covers it |
| --- | --- | --- | --- |
| `returns null for a missing amount` | KEEP | A missing amount would show as ₹0 | - |
| `handles undefined` | DELETE | Same input, same check | `returns null for a missing amount` |

KEEP 1 · TRIM 0 · MERGE 0 · FIX 0 · DELETE 1

"What still covers it" names a test you have read. Write "nothing to protect" when there is no behaviour. If you can't
name a covering test and there is behaviour, the mark is not DELETE. Below the counts, add failing tests as possible
product bugs, and anything that needs a device check.

## Boundaries

- A failing test may have found a real bug. Read the code, say which side looks wrong, and leave both as they are.
  Deleting, skipping or weakening it to go green hides the bug.
- App code ends up exactly as it started. If a test shows the code is wrong, report it.
- Slow is not a reason to delete; suggest a faster setup instead.
- For a folder, aim for about 20% fewer tests with coverage within 2 points, so you don't stop after the easy ones. It
  is not a quota: if the tests are good, say so and stop.
- Unit tests can't prove scroll smoothness, memory use or native behaviour. Say what needs a device check.
- Don't claim faster CI without checking that CI runs these tests.
- Don't commit or push unless asked.
