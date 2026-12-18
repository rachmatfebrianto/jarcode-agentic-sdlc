# v2.0.0 — Multi-file application starter

The Local Service Incident Tracker run produced two source files for nine requirements. Its recorded Docker validation passed 19/19 tests in one iteration and ended at AWAITING_HUMAN_APPROVAL using qwen3-coder:accuracy128K.

| Stage | Seconds |
| --- | ---: |
| Coding | 456.376 |
| Docker validation | 7.587 |
| Review | 427.276 |
| Total | 891.242 |

The actual source contradicts the reviewer’s foreign-key claim. SQLite connections omit PRAGMA foreign_keys, event history orders only by timestamp, and the read/check/write transition has a potential concurrency risk. The preserved kit and recorded run leave these defects for the next milestone.

The blog reports Alder Lake with 32 GB RAM and CPU-only inference for the live run. Coffee Lake with 32 GB RAM and 8 GB VRAM was used for standalone benchmarks. This run did not measure CPU token throughput or establish full 128K context use or live repair.


## Local validation for release preparation

Python 3.14.10 on Windows ran eight bundled controller tests. Four passed and four failed with BASELINE_CHANGED. The controller compares a hash of the candidate string to the bytes produced by Path.write_text. A separate local check confirmed that writing an LF-terminated string on Windows emits CRLF bytes and changes the hash. This is a reproduction constraint for the historical starter. The archived controller and tests are intact. The original kit includes a passing test transcript. A fresh Linux/Docker/Ollama run remains pending.
