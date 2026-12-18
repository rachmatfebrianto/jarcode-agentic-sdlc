# Experiment methodology

Record the milestone commit, input and test hashes, model and profile, dependency versions, host, and Docker image digest. Approve the requirements and acceptance tests before starting and use a fresh run directory each time.

Keep generated source, validation, review, decision, and metrics as separate records. Compare the source and input hashes to the decision. Check the reviewer’s claims independently against the code and the actual test coverage. Keep raw prompts, transcripts and databases private pending review.

The v1.1 and v2.0 live experiments used Alder Lake with 32 GB RAM and CPU-only inference. Earlier standalone model benchmarks used Coffee Lake with 32 GB RAM and 8 GB VRAM. The standalone benchmark inputs, raw timings and outputs, and standalone reviewer artifacts were not available for this repository review. No results were reconstructed. The v2.0 timing data covers pipeline stages, and does not establish CPU token throughput or full 128K context use.

Distinguish deterministic mocked tests, recorded Docker acceptance results, and fresh live runs. Neither historical run exercised live automatic repair.
