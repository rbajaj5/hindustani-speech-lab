# Test plan for the nine deferred translations

The earlier 32 transfer examples now count as development data. They contain 15 prior releases, nine answerable deferrals and eight pairs with no valid choice. We inspected the earlier records and tuned the vocabulary and decision rules on these data. Keep all 148 older examples as regression checks.

The independent test author prepared 32 new cases in eight families, half Romanized and half Devanagari, with eight neither-valid pairs. The only information supplied to the policy developer before this commit was the design, counts, location and SHA-256 seal `7613126025814558427e81d5c2d0feccc68a7c847ae9c2f0653970550d12a072`. Commit the code and plan before opening the test. Keep the thresholds and glossary unchanged thereafter.

1. Retain previous answers. Reuse older GPU evidence and run the glossary check on all prior abstentions. For fresh inputs collect the previous evidence and both versions of the check, without supplying targets or family names to the models.
2. Each model prompt sees a single candidate, with the new version including a glossary derived from the Hindi alone. Require both guided checks to favor the same option over its rival and each to give it a mean acceptance log odds of at least 2 across label orders. At least one guided check must give the rival negative mean log odds.
3. Both original candidate checks must also give the proposed choice at least 2. Require its average support in the prior six menus to exceed neither. Its rank may change with the glossary.
4. Apply [the bilingual checks](alignment.py) for grammatical roles, referents, time, numbers, questions, substitutions and other marked contrasts. If exactly one option fits, it must be the proposed choice. If both fit, require the original checks to prefer the same choice, both versions of both checks to reject the rival with negative scores and menu support of at least 0.80. Otherwise abstain.
5. Count every wrong release as a false positive, including any choice on neither-valid pairs. Compare with the previous method, the guided judgments alone and the same full rule without the glossary. Report correct, incorrect, withheld, answerable coverage and errors on neither-valid pairs separately for the fresh and development cohorts. Verify reindexing both options and the associated evidence preserves the result.

This is a written two-candidate selection task with a reject option. Shared language model weights mean the checks can fail together.
