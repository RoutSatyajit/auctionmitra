# Scrapers

Built in Phase 3 (see docs/SPEC.md).

## Fixtures

`fixtures/` holds saved source responses used by tests. Before saving a new fixture:

- Remove cookies, CSRF tokens and any login headers from saved requests.
- Replace borrower names, borrower addresses and customer IDs with `REDACTED`.
