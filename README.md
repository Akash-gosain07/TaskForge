# TaskForge

**Repository-aware feature task compiler for AI coding evaluation.** Innodata AI Hackathon, Coding Task Factory track.

[![Validation](https://github.com/Akash-gosain07/TaskForge/actions/workflows/validate.yml/badge.svg)](https://github.com/Akash-gosain07/TaskForge/actions/workflows/validate.yml)

## Design

Pinned Click 8.3.1 baseline: [1d038f270701498433cb432f54db89f95f07a845](https://github.com/pallets/click/commit/1d038f270701498433cb432f54db89f95f07a845). Upstream license BSD-3-Clause.

A deterministic compiler analyzes the ParamType extension point, collects the complete baseline regression suite, and synthesizes five behavioral contracts: delimited values, unique assignments, duration normalization, scoped identifiers, and closed intervals. Each generates instructions, a reference patch, CLI and direct conversion tests, regression manifests, and a Harbor environment. A separate verifier rejects changes outside Click source and checks the regression collection before scoring feature tests.

## Quick start (Linux / WSL2, Docker running)

```bash
python -m venv .venv
source .venv/bin/activate
pip install 'harbor==0.25.*' pytest==8.3.5 flit_core==3.12.0 colorama==0.4.6
git clone https://github.com/pallets/click.git ../click-baseline
git -C ../click-baseline checkout --detach 1d038f270701498433cb432f54db89f95f07a845
pip install --no-build-isolation -e ../click-baseline
python -m unittest discover -s factory_tests -v
python factory.py generate --repo ../click-baseline --out tasks --seed 42
python smoke.py
python factory.py validate --out tasks --evidence harbor_evidence
```

For inspection without a clone: `python factory.py preview --out preview`. Preview packages intentionally cannot pass official validation without regression manifests.

## Evidence and limitations

GitHub Actions runs baseline tests, generation, mutation testing and ten Harbor trials. Download the taskforge-evidence artifact from the Actions run. NOP must score 0, oracle 1, and both must show passing regressions. No scores are claimed until actual runs complete. Semantic novelty beyond the extension module check requires upstream review. This is a bounded deterministic strategy, not a general autonomous LLM feature author. ChatGPT assisted implementation; no runtime model keys are required.

## Demo

Show the baseline hash, generate with seed 42, inspect five packages, show raw mutation logs and Harbor evidence, then regenerate with a different seed to demonstrate variation.
