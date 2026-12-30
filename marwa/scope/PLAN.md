# Frozen test plan

We inspected all earlier cases and outputs. The 32 cases from the contrast study are now development data. Of those, 14 had been answered, ten were answerable but deferred and eight had no valid option. The other 180 are regression checks. We chose the prompts, language checks and cutoffs with access to those results.

The independent test author supplied a new set of 32 Hindi inputs across eight families. The policy developer received only its location, design, counts and SHA-256 `299b2c8c47f799062c09cbe604f60488ddeb218b1010a6e123ad16cdf91841e9` before this commit. Freeze the code before opening that file. Do not tune on the fresh cases.

- Retain all earlier releases. Run new GPU checks on all 69 earlier deferrals. For fresh rows run all earlier methods and the new checks together. No answer key or family is passed to the models.
- Mark the part left after finding the common prefix and suffix of the two English options. Show a single marked option in context. Use two questions, each with both answer-label orders. Use mean log odds after reversing label order. These checks can score both candidates negatively, so use their relative rank only for the main fallback.
- Check known roles, words, timing, quantity and other contrasts. Recognize complete lower and upper bound phrases before comparing the individual words. If a bound occurs and exactly one option fits, both previous single-candidate judgments must prefer it and its average menu support must beat neither. See [the exact rule](policy.py).
- Otherwise require a compatible choice, both new comparisons favoring it by at least one nat each, both translation directions agreeing with at least one gap of 0.25 nats per token, and mean support of at least 0.55 over six menu orders. Also require either a previous ordinary or glossary preference or a completed prior translation uniquely supporting it under the old two-way entailment check.
- Abstain otherwise. Count every incorrect release as a false positive, including any release when neither option fits. Report correct, incorrect, abstentions, answerable coverage and releases on neither-valid pairs separately. Compare the earlier method, rank alone after prior releases, removing the rank requirement, and the frozen policy. Reindex both options and verify the same semantic choices.

All language model judgments use the same model weights and can share mistakes. This experiment tests selection of prepared written translations.
