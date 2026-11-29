# R16.1–2 API integration recheck

Added tests/integration/test_research_api.py in commit 77882964cc345a3c853e04606f118db4402c19a4 (blob 9f5e89d00006aacab635628391948d9c0caae1be). Source inspection compared all nine controllers against the new test's route matrix: 26 method/path pairs, all decorated with @admin, all matched, zero uncovered. This is a static comparison only.

Three new application-level tests target real login/session authorization, mutation header enforcement, database startup and scheduling, research draft through restricted skill proposal/test/review/install/activate/execute/pause/revoke. Model response is simulated. Full tests were not executed locally: Flask is unavailable and no complete local checkout exists.

CI for commit 01f156ab7508d2578e4ba138a31348f991b53d56, run 46306203567, all five jobs failed. Job 141481982388 log request returned 404 BlobNotFound. Root cause not established. CI for new test commit at check time: [{"id":46306456106,"status":"completed","conclusion":"failure","html_url":"https://github.com/ghrg355-ai/VisionScale/actions/runs/46306456106"}]. No checks weakened, no main merge or production acceptance.
