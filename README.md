# CSRA-LAB-004: GateGuard

Synthetic Flask and SQLite authorization training project. No production data or services are used.

## Gate

GitHub Actions runs `sh scripts/security_gate.sh` on pushes and pull requests to `main`. The `GateGuard` job executes ten pytest authorization checks. The `main` ruleset requires a pull request and a successful, current GateGuard result before merging.

The tests cover owner access, denied cross-user access, temporary contractor grants, expiry boundaries, denied updates, and database state after requests.

This is an isolated learning repository. The `X-Lab-User` header is a synthetic identity fixture, not a production authentication mechanism.
