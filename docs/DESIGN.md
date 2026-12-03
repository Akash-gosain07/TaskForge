# Design decisions and limitations

1. Select Click because native extensibility permits realistic changes without adding dependencies.
2. Parse Python ASTs and index top-level symbols across the repository. Reject missing extension points or pre-existing module/symbol names.
3. Compile a seeded catalog to instructions, source patches, pytest scenarios, Harbor manifests and regression node IDs. Contracts define acceptance behavior independently from the implementation algorithm.
4. Run original tests before generation and again for every Harbor NOP and oracle. Test collection and changed paths are checked. A regression failure overrides feature reward.
5. Deliberately break two distinct semantic rules per task and require each mutant to fail. These are selected mutations, not exhaustive mutation coverage.
6. Export a self-contained dashboard from real logs and JSON, with package checksums. Missing trials remain incomplete.
7. Novelty: name absence is automatically checked against the pinned source. Review semantic overlap with upstream release notes and APIs before submission. Extension subclasses intentionally build on existing primitives; the novel behavior is their combined policy, not the primitive itself.

## Threats to validity

The catalog is hand-designed; generation is automated but bounded. Tests and reference implementations share a human-authored contract, so correlated specification errors are possible. Regression coverage depends on the upstream suite. The source-only guard is not a malicious-agent security boundary. Selected mutations do not establish completeness. The full container result is valid only for the exact commit, seed, environment and artifacts tested.
