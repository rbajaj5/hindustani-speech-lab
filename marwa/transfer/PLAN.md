# Frozen test of recovery on kirtan sentences

The previous 32 kirtan cases are now development data, including 14 answerable deferrals and eight where neither choice fits. The earlier 116 cases are regression checks. The vocabulary, numerical thresholds, question checks and rules were developed with access to these cases and scores.

A separate author supplied 32 fresh written Hindi inputs in eight new families, with 24 answerable and eight neither-valid cases. The policy developer knows the design and SHA-256 digest `8cc246768067ea06ba7424815a312fdd9bfe6f79a2c63a1b494802b74941ffb1`. Commit this plan and the inference and decision code before opening the file. Run the previous policy and new procedure on the same fresh evidence. Keep the rules fixed.

1. Preserve all previous releases. For a new release check question type, selected vocabulary, numerals, focus, comparison and the earlier role grammar where applicable. A passed check only establishes partial compatibility.
2. Score each candidate separately on the GPU using two prompts and both orders of the two labels. Require both mean accept log odds to reach 2 and exceed the rival under each prompt. The six-order menu must give at least 0.50 and a 0.05 lead over both alternatives.
3. Normally require both translation directions to agree with the candidate, with at least one gap of 0.25 nats/token. When both candidates pass the linguistic checks also require menu support of at least 0.90 and negative log odds for the rival under both prompts.
4. Allow conflicting likelihoods when exactly one option passes and the source specifies a contrasting question head, focus or comparison. The single-candidate checks and menu in step 2 must still agree.
5. A separate question rule may override the judgments in steps 2–4. Require one compatible option, a recognized question head that the rival lacks, a margin of at least 0.50 nats/token in each translation direction, the same head in at least two completed translations and mean neither support below 0.10.
6. Otherwise abstain. See [policy.py](policy.py) and [slots.py](slots.py) for exact definitions. All language model checks share weights.

Count any wrong release as a false positive, including a choice where neither fits. Report previous and new choices, wrong releases, correct releases, abstentions, releases on neither-valid rows and coverage of answerable rows for each cohort. Include an isolated single-candidate comparison and verify invariance to reindexing the two candidates. No music, recorded speech or free-form translation quality is evaluated.
