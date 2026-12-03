# Submission evidence ledger

- Version 1.0: [run 1](https://github.com/Akash-gosain07/TaskForge/actions/runs/47134779975), [run 2](https://github.com/Akash-gosain07/TaskForge/actions/runs/47154916509), successful.
- Version 2.0: [run 4](https://github.com/Akash-gosain07/TaskForge/actions/runs/47156722185), successful at commit 92fa20d449218dc152e9a2d1751d5aa5dfdbf9b8. Evidence artifact ID 15753100467, SHA-256 799b6850b7c96f5475011a9f29e748aefecd1f013794ed649f56ff627d079e27 (GitHub-reported archive digest).
- Version 2.1: see latest workflow. Do not transfer older results to this version.

## Audit rationale

Prior acceptance checked aggregate rewards, not completeness of individual feature logs. Prior mutation testing used pytest exit codes alone and fixed seed 42. The new checks require per-case evidence, parse JUnit reports, reject missing or mismatched fingerprints, and exercise additional seeds. All changes need fresh CI confirmation.

## Novelty rationale and limitations

Click's Command, Group, Context and ParamType are existing primitives; the generated policies extend them. An AST collision check verifies absence of exact proposed module and symbol names at the pinned baseline. This is not proof that equivalent behavior has never been implemented upstream or by third parties. Manual semantic review is still required; do not advertise automated novelty proof.

## Submission instructions

Download the successful version's taskforge-evidence artifact from Actions, preserve the complete ZIP, and open report/index.html. Record the real workflow and dashboard in the demo video. Include the exact commit and workflow URL in the deck. The demo must not reveal credentials or claim results from a different revision.
