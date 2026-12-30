# Independent follow-up after the hall-size error

The [first test](../decisions.csv) is now development data. The frozen method recovered the ten target choices but incorrectly released an option saying “small hall” for a Hindi sentence about a large hall. The earlier release policy had abstained on that case. We used that finding to develop this revision.

A second authoring pass supplied another 32 inputs in eight new families. We have the design, counts and SHA-256 `93c98550b8b4c36b6faea02c82c9d4c2faaf80dc3fafc6c7aa9652287f184ddf`. Freeze this revision before the policy developer opens those inputs. Use the [same GPU procedure](../fresh.py), with a different sealed question sheet. Evaluate without changing the rules.

- Preserve prior releases from before the scope experiment. Review every new proposal from the first scope rule. Require agreement about size words, and veto repeated bounds because the first parser can collapse duplicates.
- Keep single-bound decisions and proposals supported by at least one uniquely matching blind translation. If there is no such translation, require both directional margins to reach ln(2) nats/token or menu support of at least 0.90 with both earlier candidate checks preferring the proposal.
- Report the pre-experiment, first and revised methods on the same cases. Count every incorrect release as a false positive, including accepting either option on a neither-valid row. Report abstention, coverage, retention and invariance to candidate reindexing. Keep the first test's original results in the record.
