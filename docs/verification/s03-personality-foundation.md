# S03 — Dual personality foundation

Exactly two immutable identifiers, male and female, under the existing central_private_ai service identity. Both use the same model configuration, generation options and single delegated policy. Default styles are illustrative and not gender stereotypes. The read-only admin registry reports current shared permissions and pause state, not an execution grant. Unknown personalities and combined mode are rejected by the registry. No new account, service credential, model-specific permission, or automatic update authority.

Local test command: PYTHONPATH=. python -m pytest -q tests/test_private_scope_policy.py tests/test_route_policy.py tests/test_personality_registry.py
Result: 47 passed in 0.11s (28 existing S02 cases plus 19 S03 cases). Verified original S02 hashes 1add3b2ff7949fdf8cb0af71f62fead078ae5895, 8643bea8c160472726a1fca93b786e45785f81b0, 75750efd9ce80c463248b38c52ceaa815e174d61, 040fd888042e57a3a3aea58d7390f699b76e6f4a. Tested new registry af384f49781501387cd7cd85dc4c68dbf9ea42ce, tests 34568d0903239686e361ff0fea4aa440a83969d2, package 541e8898ccaa333d1d9849a7eb691e976a5f5d81 and existing generation module 6cabd2483cf52c4bba1aab0d8affd3b06168cf9c.

The new admin GET /api/ai/personalities is wired into app.py but not executed locally because Flask/Werkzeug are absent. Actual chat selection, context binding, memory, streaming and voice are later stages. Model payload constructor is tested but not yet wired into live generation. Live model quality and effective tool execution parity are not established. Existing authorization gateway remains authoritative. No mutual update execution implemented.

S02 remains open: CI run 46459970153 had seven failed jobs with zero steps. HTTP, browser, worker and private staging gates outstanding. No full acceptance claim.

## S03 communication follow-up
The dedicated S04 workspace now uses the shared personality model payload and local NDJSON streaming transport. Simulated stream tests pass; actual model and HTTP acceptance, existing conversation/queue integration and effective tool parity are open. See [S04 verification](s04-personality-workspace.md).
