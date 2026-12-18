# M06 — v2.0.1 live experiment

| Field | Recorded value |
| --- | --- |
| Release baseline | v2.0.1 |
| Executed commit | `ec354e8` |
| Run | `20261218-131856-655354` |
| Host | `alder-lake`, Linux, 32 GB RAM, CPU-only inference |
| Python environment | `.venv315` |
| Model | `qwen3-coder:accuracy128K` |
| Run settings | At most 10 iterations, 3,600 seconds per agent call |
| Outcome | One completed iteration, 19/19 acceptance tests, reviewer PASS |
| Controller status | `AWAITING_HUMAN_APPROVAL` |
| Deployment | None |

The host, environment name, executed commit, and CLI settings come from the supplied run metadata. The archived [status](evidence/status.json), [validation](evidence/iteration-01/validation.json), [review](evidence/iteration-01/review.json), [decision](evidence/iteration-01/decision.json), and [metrics](evidence/iteration-01/metrics.json) substantiate the recorded outcome. The deterministic controller tests cover Linux and Windows separately from this live Linux run. Live Windows inference was outside this experiment.

## Timing

| Component | v2.0 | v2.0.1 |
| --- | ---: | ---: |
| Coding Agent | 456.376 s | 491.715 s |
| Docker validation | 7.587 s | 7.638 s |
| Reviewer Agent | 427.276 s | 440.718 s |
| Total iteration | 891.242 s | 940.073 s |

The observed iteration was 5.48% longer. These are single runs, with an uncontrolled performance comparison. Run `20261218-131744-960702` is excluded because the intended Python virtual environment was not activated.

## Source integrity

I recalculated the SHA-256 checksums from the original archive and compared the four files directly with the [historical v2.0 evidence](../v2.0/REPORT.md) and the v2.0.1 decision. The files are byte-identical across these two runs.

| File | SHA-256 |
| --- | --- |
| `requirements.json` | `17550ace83314f980220050441ef2d92155d05b89db3ab81450640222e876406` |
| `test_app.py` | `9fa14e4e89e285961a94f76925eeef249d1dadf3b51ee86def46eba16f0c7d0c` |
| `iteration-01/app/app.py` | `a5a059082255cbda731421989b34016ae7a0e600c8ad8ea936241ab99e3df236` |
| `iteration-01/app/incident_store.py` | `4d7947aa83ed431c284d392832051487c90760cccdaf24eefcd35339eb43845d` |

Parsing the original raw Coding Agent response with the controller's parser yielded UTF-8 source identical to both generated files. This is a repeatability observation from two runs. It does not establish universal LLM determinism.

The original archive `v2.0.1-live-experiment.tar.gz` has SHA-256 `23016a1dcbe95945bc48e2568fc94f6c81979f931cb04a9030ba569de6880814`. The [checksum manifest](SHA256SUMS) covers the nine selected files. Raw agent transcripts and SQLite history remain in the original archive.

## Limitations

The archive reports wall-clock stage timings. It does not provide token counts or throughput, actual context utilization, peak memory, CPU utilization, or timing variation across repeated runs. The environment label does not supply a dependency lock or exact interpreter build. This run reached the approval gate on its first iteration, so live repair remains unverified. See the [independent audit](AUDIT.md) before drawing conclusions from the reviewer verdict.
