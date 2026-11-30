# Part 20 — Worker response transport hardening

Baseline b65f722a8a95266baf0e0c98d871314a1b1c41c7. CI runs 46374875772 (verification), 46374875786 (compatibility) and 46374875826 (diagnostic) completed failure. No confirmed infrastructure root cause.

Reject duplicate JSON response keys and translate JSON decoder RecursionError into the existing invalid-response ValueError. Existing limits, authorization, operations and approval requirements remain unchanged.

Local isolated Linux test directory /tmp/vs20transport, command: python -m pytest -q tests/test_worker_transport.py. Baseline: 9 passed, 2 failed (duplicate response key accepted; explicit decoder RecursionError escaped). After fix: 11 passed in 0.12s. Four actual interpreter subprocess executions and seven mocked transport cases. Original four module blob hashes verified against repository; package initialization replaced by empty package markers to isolate standard-library-only worker code from unrelated application dependencies. Not a full app checkout. Fixed source blob 33532f0ef79dd974c2fb963166e3ff84f9bec364; test blob 0e7b39e00ffa6bf2f92c7ab9137900ebc504fe4d.

Part 20 remains 8/10 checked source milestones. 20.5 and 20.10 remain open. No live AI, full HTTP, real browser, container or final CI acceptance claimed.
