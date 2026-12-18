# Independent audit of the recorded v2.0 candidate

Inspected [the preserved incident store](evidence/iteration-01/app/incident_store.py) and compared it with [the recorded review](evidence/iteration-01/review.json). The original validation passed all 19 acceptance tests.

| Finding | Evidence and scope |
| --- | --- |
| Foreign keys were not enabled on application connections | The connection helper at line 26 calls `sqlite3.connect` without enabling `PRAGMA foreign_keys`. This contradicts the review’s R08 claim. |
| Equal-timestamp history order is unspecified | The history query at line 159 orders by timestamp alone. It has no unique tie-breaker. |
| Concurrent state transitions need independent verification | The transition reads state at line 115 and updates it at line 126 without conditioning the update on the prior state. This is a source-level risk. A concurrent failure has not been reproduced here. |

This audit concerns the generated candidate. The v2.0.1 fix changes the controller’s candidate serialization. The evidence and generated application remain unchanged.
