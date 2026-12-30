# Architecture

## Separation

The core is Python and two independent SQLite files. The CLI and FastAPI call the same core service. The browser uses ordinary JavaScript and fetch against the local API. The core can be used without a browser, web server or FastAPI. The frontend is deliberately simple because no React packages were available in the development workspace; it can later be replaced behind the same API.

Legacy schema: policy_master, policy_change, billing_entry. Each policy holds one initial coverage, synthetic holder reference and term. Amendments store revision, effective date, recorded date and replacement monetary values. Entries retain an external key and signed integer cents. Currency is not modeled yet: all amounts are in one synthetic demo unit.

Target schema: customer, contract, coverage, endorsement, ledger and migration_meta. Target identifiers preserve source external references. Product, coverage and entry vocabulary mappings are explicit global lookup tables. Every amendment and ledger entry is carried over, not collapsed into a latest-state row. All monetary arithmetic uses integer minor units; the source convention is positive charges, negative payment credits and negative refund/credit entries. This is a simplified illustrative ledger, not an accounting standard.

## Baseline guarantees

- Source imports validate schemas, uniqueness, references, supported codes, dates and signed amounts before writing.
- A new source replaces the old in one database transaction. Invalid imports leave the old data intact.
- Migration reads a stable source snapshot and writes a complete target snapshot transactionally. Repeating replaces the previous target, not duplicates it. Source remains untouched.
- The source SHA-256 digest is stored in the target to detect a stale snapshot. This proves source version identity, not correctness of all target fields.
- The basic control report compares row counts and signed ledger balance. Equal counts and totals cannot prove transfer correctness or policy equivalence.
- Effective-date view applies source amendments in effective date and revision order, with the start inclusive and expiry exclusive. Recorded dates are preserved but not used as a second time dimension; this is not a bitemporal engine.

## Explicit limits

No contractual rule engine, independent verifier, incremental migration, multiple currencies, reconciliation by individual business invariant, multiple coverages, claims, real customer identities, external integrations, authentication, production authorization or concurrency management. Operations are intended for one local user; target stale status may appear if the source changes during a run. No backup or recovery across schema/version transitions except SQLite transaction rollback. UI controls are basic, not a production mapping editor. These are genuine future engineering problems.
