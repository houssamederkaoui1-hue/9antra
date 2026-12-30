# Roadmap

This is a personal project roadmap, not a record of paid tasks or proof of eligibility for any program.

The long-term challenge is **semantic migration verification**: demonstrate under explicit business rules that a source contract and its transferred counterpart agree across effective and recorded times, including monetary obligations. An independent checker must not reuse the mapping implementation as its oracle. Where equality cannot be established, report an explicit discrepancy or unrepresentable source behavior rather than silently passing.

## Existing baseline
One synthetic insurance coverage per contract, amendments, ledger entries, two disk schemas, basic full-snapshot migration, source digest, count/total checks, local dashboard and effective-date source view.

## Proposed milestones
1. **Historical contract semantics:** multi-coverage contracts, explicit policy events, endorsements, cancellations and renewals; independent reference fixtures for effective-time and recorded-time queries, including backdated changes and same-day conflicts. Reconstruct 10,000 contracts without ambiguity under defined rules.
2. **Mapping compiler:** declarative versioned mapping specification, typed expressions, validation, referential dependencies and unmappable data diagnostics. Support at least two independently modeled legacy schema formats; fail safely on unsupported transformations.
3. **Independent equivalence verifier:** compare policy state at every change point and bounded rule-defined queries without importing the mapper. Report smallest replayable counterexamples and distinguish mismatch from unprovable equivalence. Mutation tests must detect lost events, wrong effective timestamps and coverage differences despite matching counts.
4. **Financial reconciliation:** compare exact minor units by policy, currency, transaction identity and posting period; detect offsetting errors, duplicates, unmatched entries and chronology errors. Distinguish balance equality from ledger equality.
5. **Incremental migration and recovery:** append-only change sets, durable progress, transactional staging, rollback, crash injection and resumability without duplicates. Validate interrupted runs against uninterrupted results.
6. **Data quality:** rule-based anomaly detection, lineage per target field, quarantine and reproducible discrepancy dossiers. Track false positives on injected faults.
7. **Scale:** benchmark 100,000 synthetic policies and one million historical records; set a documented memory/time budget based on baseline hardware. Stream transformations and verification; preserve output determinism.
8. **Workbench:** interactive mapping editor, lineage and discrepancy review, side-by-side historical comparison, reproducible audit exports. Make the UI consume the validated core instead of duplicating it.

Scopes are proposals. Confirm priorities, constraints and acceptance criteria yourself before development; do not represent estimated effort as work performed.
