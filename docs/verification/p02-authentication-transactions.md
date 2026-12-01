# P02.1–P02.3 authentication transactions

Source commit: 05746f34b634bce6421c0b0e6bdb114e4ffee000. Accepted P01 baseline retained. No schema version increment or new dependencies.

- Main Admin audit: existing password hashing, session digest and expiry, role binding, lockout, CSRF mutation-header checks, bootstrap and singleton insert/promotion triggers retained.
- Legacy binding now counts all Admin-role rows, including disabled ones; auto-binding only if exactly one is present and enabled. Existing binding is not replaced. No account is deleted. Ambiguous legacy databases require owner-controlled recovery.
- Password changes, logout and session revocation acquire BEGIN IMMEDIATE and revalidate the same current session, identity, account role/disabled state and expiry before mutation. Login clock is sampled after lock acquisition. Password-change cookie deletion uses the existing security attributes.
- Local actual command in reconstructed /tmp/p02check: PYTHONPATH=. python -m pytest -q tests. 17 passed in 0.27s. Git blob hashes matched security/private_scope.py (45dee54cd9c533271abd56dc0bb89a123d8a73aa) and tests/test_p02_session_scope.py (3401ecf33547588f198b5da07f65328abc84f541). Synthetic SQLite fixture only.
- Eleven real application HTTP/constraint regression cases authored in tests/integration/test_p02_auth_transactions.py. They exercise nine stale-session mutation combinations, singleton insert/promotion denial and all-session revocation after a valid password change. Full HTTP tests were not run locally because Flask/Werkzeug are absent.
- Source CI run 46578614394 was in progress at inspection; compatibility and runner diagnostic passed. Do not claim full P02.2/P02.3 acceptance until CI completes.
- Scope limitation: this is a targeted authentication-route write fence, not a general capability/approval authorization gateway. Nullable conversation ownership, AI service authority, queued-work permission revision and broader protected mutation revalidation remain separate review tasks. Existing P01 source acceptance is historical, not automatic acceptance of subsequent commits.
