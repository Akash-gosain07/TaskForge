# TaskForge 2.1

Repository-aware coding evaluation factory for the Innodata AI Hackathon.

[![Validation](https://github.com/Akash-gosain07/TaskForge/actions/workflows/validate.yml/badge.svg)](https://github.com/Akash-gosain07/TaskForge/actions/workflows/validate.yml)

## Reproducibility before claims

Pinned Click 8.3.1 baseline: [1d038f270701498433cb432f54db89f95f07a845](https://github.com/pallets/click/commit/1d038f270701498433cb432f54db89f95f07a845), BSD-3-Clause. TaskForge 1.0 passed two GitHub-hosted validation runs: [run 1](https://github.com/Akash-gosain07/TaskForge/actions/runs/47134779975) and [run 2](https://github.com/Akash-gosain07/TaskForge/actions/runs/47154916509). Their artifacts validate the original five parameter types, not the redesigned 2.0 catalog. TaskForge 2.0 also passed its [complete validation workflow](https://github.com/Akash-gosain07/TaskForge/actions/runs/47156722185). Version 2.1 adds evidence integrity, per-test log validation and multi-seed mutation checks; consult the latest run for its results.

## Five distinct behavioral families

| Task | Native extension point | Requirement |
|---|---|---|
| option-budget | Command | Limit distinct explicitly supplied options |
| namespaced-group | Group | Namespace aliases with exact-name precedence |
| context-scope | Context | Transactional metadata overlays, even on exceptions |
| option-dependency | Command | Explicit option dependencies, including transitive checks |
| delimited | ParamType | Strict delimited input parsing |

The deterministic catalog uses seeded contract parameters, AST-based extension-point discovery, black-box CLI scenarios, reference patches and deliberate semantic mutations. It is a bounded reusable compiler, not an autonomous general-purpose feature inventor. New modules are checked against baseline symbols; semantic novelty against every upstream revision is not guaranteed.

## Run locally (Linux / WSL2 with Docker)

```bash
python -m venv .venv
source .venv/bin/activate
pip install 'harbor==0.25.*' pytest==8.3.5 flit_core==3.12.0 colorama==0.4.6
git clone https://github.com/pallets/click.git ../click-baseline
git -C ../click-baseline checkout --detach 1d038f270701498433cb432f54db89f95f07a845
pip install --no-build-isolation -e ../click-baseline
python -m unittest discover -s factory_tests -v
python factory.py generate --repo ../click-baseline --out tasks --seed 42
python smoke.py --seed 42
python factory.py validate --out tasks --evidence harbor_evidence
python report.py
```

Open report/index.html in a browser. GitHub Actions uploads the dashboard, JSON metrics, checksums, all generated packages and raw logs as taskforge-evidence. Download the artifact from a completed run. No service or credentials are needed to open the dashboard.

For a preview only: `python factory.py preview --out preview`. This cannot be used as validated submission evidence.

## Quality gates

A clean pinned baseline is required; baseline pytest must pass. Every task is built in a separate Docker environment with only repository source editable. The verifier checks baseline HEAD, changed paths and regression collection before grading feature tests. A regression failure scores zero. NOP must score 0 and oracle 1 with healthy regressions; ten accepted trials are required. The independent mutation harness requires the missing feature and each deliberately broken solution to fail. Compilation tests exercise 100 deterministic seeds. CI additionally executes semantic tests at seeds 42, 7 and 99. Package fingerprints are checked before Harbor execution, and acceptance requires a complete set of individual feature-test logs. Mutation evidence uses pytest JUnit XML to distinguish assertion failures from infrastructure errors.

## Technical design and demonstration

See [design notes](docs/DESIGN.md) and [demo walkthrough](docs/DEMO.md) for architecture, implementation details and execution instructions. TaskForge uses a deterministic Python generation engine without external model calls or API keys at runtime. The verifier protects ordinary regression integrity; it is not a hardened security sandbox against malicious agents.

## Project ownership and development tools

**Project owner and sole participant:** Akash Kumar Gosain  
**Team:** TaskForge

**Development tool disclosure:** OpenAI ChatGPT (AI-assisted development, permitted under the hackathon guidelines).
