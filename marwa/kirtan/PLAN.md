# Test plan for kirtan at gurdwaras

The earlier 32 held-out cases are now **development data**. We inspected all earlier examples, including the 84 regression cases. We tuned the vocabulary, scope checks and cutoffs on development data. In the 27 former abstentions, 19 have one valid option and 8 have none. Success means recovering the former and continuing to defer on the latter.

A separate author prepared 32 new written examples about rāgīs performing kirtan at gurdwaras. The policy developer has seen the scope, counts and digest only. The test file is sealed with SHA-256 `a12868cd263e02129fb6d3a2a0a3b7803faf77e0503ae016a35e87a1982bdd9a`. Freeze these rules in Git before opening that file or running inference. Evaluate once without tuning on the new examples.

- Keep any answer released by the earlier selector.
- For a new release require exactly one candidate to pass the bilingual checks in [meaning.py](meaning.py). They cover a limited vocabulary and a few constructions.
- Require that candidate to have lower mean response token loss in both translation directions. At least one advantage must be ≥0.25 nats/token. Its probability averaged over six menu orders must be ≥0.40, leading both its rival and neither by ≥0.05.
- Alternatively, for a who/whom question with the specified Hindi markers, require the unique compatible option to be the sole bidirectional entailment match at the old threshold in at least two of three completed, nonempty translation outputs. The model prompts share weights, so this is corroboration from correlated outputs.
- Abstain otherwise. Blank-source likelihood is diagnostic only.

Report correct, wrong, abstained, and releases on neither-valid rows for each set. Any wrong release is a false positive, including a release where neither fits. Report coverage among answerable items separately. Reindex both options and verify the same semantic choices. Include a lexical-only comparison since the checks alone can solve the development set. The unit is a written two-option choice with a reject option. There is no audio test or claim of zero risk beyond these cases.
