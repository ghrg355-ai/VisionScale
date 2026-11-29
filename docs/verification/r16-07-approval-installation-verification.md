# R16.7 approval and installation verification

Local execution (Python 3.13.5): 13 report verification tests passed in 0.07s; subsequently 21 tests passed in 0.10s, including those 13 and eight isolated SQLite lifecycle cases. No cumulative full-project count is claimed.

Exact local Git blob matches:
- skill_test_runner.py 37ddbc7f0e2cfab81f6fef2d3744d0472df0bdcb
- skill_report_verification.py 2d29103cf9234b837da983666d61a495588b022e
- skill_test_store.py 285e0c673b00fc8828e81179b2e86057e3b938fd
- skill_review.py e0a072eae99c215ca2745652e702842b2b0ec3eb
- skill_installation.py 9f844a42f08ad04adb1f2ad954ad5d50366a8c73
- test_skill_report_verification.py fbab07be52b9c5a92b8ab8d932e646ed0ef04e92
- test_skill_lifecycle_isolated.py e11eae2cf721291db88857f93d426bc28bc6cc7e
- SQL 006 d916799baac377ea69ab0202110872be6fa15240
- SQL 010 39eb57c9e4e2fb374e4aaa7e07e4f897b8226457
- SQL 011 094d85f747c81ea03b8436b97222f70e1874308f
- SQL 012 ec624ced51f28effcd80019b94165d0fa4531f2f
- SQL 013 38e980a72e146791ea1c687a89786fea6cbdc506

Isolated lifecycle harness uses seeded research and a mocked evidence snapshot. Upstream helper functions (_canonical, _digest, _begin, active_admin and get_proposal) were copied into minimal local modules, not full repository modules; no full checkout. Real SQLite, migrations above and exact lifecycle services were executed. Tests cover installation, explicit activation, execution, pause, revocation, replacement review, cross-account denial and failed/forged reports. The full test_skill_test_store.py suite (including newly added cases) and actual HTTP authentication/browser integration were not executed.

Report replay compares deterministic fields and ignores measured elapsed time; it is not a cryptographic signature, nor proof of semantic requirements coverage. Replay may invalidate historical reports when runner behavior changes. Execution checks pause state under the write transaction; a new review disables previous installations of the same proposal. Previous CI run 46288927000 failed. No production acceptance or main merge.
