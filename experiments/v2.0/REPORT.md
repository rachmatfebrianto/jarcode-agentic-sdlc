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
