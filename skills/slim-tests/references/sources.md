# Sources

Background for these rules. Reference material, not instructions; not needed during a run. Checked 2026-12-29.

## Opened

- **OpenClaw test-audit**: list the evidence before any edit; missing evidence means no deletion; break the code to
  confirm the remaining test fails, then restore it byte for byte. The rules are in its `references/audit.md` and
  `CAMPAIGN.md`. https://github.com/openclaw/openclaw/tree/main/.agents/skills/test-audit
- **Vincent Koc**: name the behaviour, show a believable bug that would fail the test, keep one strong owner per contract.
  https://vincent.build/openclaw-ci-cost-reduction/
- **lox**: keep a test only for observable behaviour and a credible regression; if redundancy is uncertain, plant a fault
  or keep the test. https://gist.github.com/lox/9ef443646a4f5a70eadcb09e9b872445
- **Matt Pocock, talk** (read as a third-party AI summary, not a transcript): design modules with small interfaces and
  test at the interface; reject tests that repeat a constant or can't fail.
  https://finance.biggo.com/podcast/4884c941b185405c
- **Kent C. Dodds, profile**: agents write checks for the change at hand, and a later pass removes the ones that outlived
  their purpose. https://ai.engineer/speakers/kent-c-dodds
- **Theo Browne, via Flavio Copes** (prompt 9): delete tests that can't fail, repeat what the types prove, test the
  framework, or check that a removed feature is still gone. https://flaviocopes.com/coding-agent-prompts/
- **Fin**: judge a suite by mutation score (does it catch planted bugs?) plus speed and determinism, rather than coverage
  alone. https://fin.ai/blog/should-you-rewrite-your-whole-test-suite
- **prune-tests**, a skill shared by a user in a comment on mattpocock/skills #364: merge only when behaviour, setup and
  outcome match; mock only external boundaries. The maintainer closed the request as not planned.
  https://github.com/mattpocock/skills/issues/364

## Not verified (X would not load; notes are from the person who asked for this skill)

- **Peter Steinberger**: cut the 20% least useful tests, keep coverage within 2%.
  https://x.com/steipete/status/2103148444701610233
- **Matt Pocock**: put "no tautological tests" in CODING_STANDARDS.md.
  https://x.com/mattpocockuk/status/2093068185830347088
- **Kent C. Dodds**: flat tests are clearer and shorter. https://x.com/kentcdodds/status/2008940437747409406
