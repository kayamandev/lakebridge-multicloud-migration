# Input and output contract

- Snapshot JSON includes start_sequence and records. Source fields: customer_no (positive integer), full_name, region_code (two ASCII letters), active_flag (integer 0 or 1).
- Change feed JSON Lines includes sequence, op (upsert or delete), and record or customer_no. Sequence must be contiguous after start_sequence, with exact replay accepted.
- Current source export is an independent list of source-shaped records for validation.
- Validation compares normalized record counts, SHA-256 fingerprints, and mismatched keys. A report of cutover readiness covers this synthetic table only.
