# Part 21.7 — Cancellation capacity hardening

Baseline a92da55cd95a9a1be8472a6cc06196ec1bae3446. Cancelled running jobs now retain their reservation until the trusted worker acknowledges that execution stopped and output was discarded. Queued cancellation still releases capacity immediately. Late result publication remains rejected. Worker acknowledgement is private and lease-bound, and does not authorize execution.

Actual isolated local run /tmp/vs21next: 15 passed in 0.17s (11 PNG metadata plus 4 new job-state tests). Exact source hash 06a299df5575cea7e3cd364250df898ea1952e50; test hash 61ddc0bb524df9d5c3d3b0b4b94c2b2efad1fc41; contract hash f68b5579fa9e598b6569af98dff43e1cb05a3bc6. Earlier 55-test suite not rerun at this snapshot. Empty local package initializer. No physical worker termination or recovery implemented; a crashed worker's reservation remains until trusted reconciliation. No public API or production deployment. Part 20.5 and 20.10 remain pending.
