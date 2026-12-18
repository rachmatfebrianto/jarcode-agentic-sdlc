# jarcode Agentic SDLC Lab v2.0

**Real application challenge: Local Service Incident Tracker**

Build a persistent, usable Python command-line application, not just an algorithm. The human approves nine requirements; the ADK Coder writes a two-file application; Docker runs 19 protected black-box tests; a separate ADK Reviewer audits each requirement; a Python controller decides whether to repair or stop. SQLite records iteration decisions. This is a separate project; v1.1, existing Ollama tags and systemd remain untouched.

## Architecture

Human-approved requirements + protected tests -> Coder -> candidate source files -> Docker validator -> Reviewer -> deterministic gate -> repair or human acceptance. No generated code is executed directly on the host by the controller. Both agents use separate ADK sessions and one sequential Ollama model runner. No deployment or automatic human approval.

## Quick start (Linux, Docker only)

```bash
unzip jarcode-agentic-sdlc_v2.0.zip
cd jarcode-agentic-sdlc_v2.0
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
docker info
docker image inspect python:3.11-slim
# Only if image is absent: docker pull python:3.11-slim
ollama show qwen3-coder:accuracy128K
# Only if model is absent: ollama create qwen3-coder:accuracy128K -f Modelfile.accuracy128K
export OLLAMA_API_BASE=http://127.0.0.1:11434
python -m unittest discover -s tests -v
python -m lab --iterations 10 --agent-timeout 1800
```

Use your existing working Python environment if preferred; the dependencies remain google-adk and litellm. Versions are not pinned because your working versions are unknown; capture them with `python -m pip freeze > installed-versions.txt` for reproducibility. The ADK adapter follows v1.1's working integration pattern. Do not expose an unauthenticated Ollama server publicly. If ADK and Ollama run on different hosts, configure the actual secured reachable endpoint instead of localhost. Verify `ollama ps` shows 131072 context; the profile sets capacity, not actual prompt length. No service restart required.

Review `example/requirements.json` and `example/test_app.py`, then type APPROVE. Default ten iterations, maximum thirty; per-agent timeout defaults to 1800 seconds, container timeout 120 seconds. A repeated identical candidate twice after its first appearance stops with NO_PROGRESS. This is exact-repeat detection, not semantic convergence detection. Errors stop with ERROR and retain artifacts. The model is allowed to see acceptance tests but never receives file-writing or shell tools. Only the controller writes the two allowlisted filenames. Invalid JSON or syntax is rejected and fed back. Coder returns a complete two-file JSON package (not patches). The maximum response is 8192 tokens per request; if truncation occurs, decompose the requirements rather than assuming 128K input fixes the output limit. The 400000-byte prompt guard is approximate, not a tokenizer.

## Deliberate repair experiment

```bash
python -m lab --initial seeds/defective --iterations 10 --agent-timeout 1800
```

Iteration 1 validates an intentionally incomplete application before any Coder call, then asks the Reviewer. Later iterations pass real validation errors and audit findings back to the Coder. This is an injected-defect experiment, not a natural first-pass model failure. The default run starts without any seed.

## What the generated application should do

* Initialize a SQLite incident database; create, list, filter and show incidents.
* Enforce OPEN -> INVESTIGATING -> RESOLVED transitions.
* Maintain chronological incident history and notes, and report status counts.
* Validate invalid requests, preserve data across CLI calls and use parameterized SQL.
* Separate CLI from the persistence layer; keep transactions atomic.

After a successful run, inspect the candidate and evidence before accepting it. Example commands for a human-reviewed application (do not run unreviewed generated code on the host):

```bash
python app.py --db incidents.db init
python app.py --db incidents.db add --title 'High disk latency' --service database --severity HIGH
python app.py --db incidents.db list --status OPEN
python app.py --db incidents.db transition 1 INVESTIGATING
python app.py --db incidents.db note 1 --text 'Checking storage metrics'
python app.py --db incidents.db history 1
python app.py --db incidents.db transition 1 RESOLVED
python app.py --db incidents.db summary
```

## Evidence

Each run contains immutable snapshots of requirements and tests, `history.sqlite`, `status.json`, and per-iteration raw agent responses, `app/`, `validation.json`, `review.json`, `decision.json`, `metrics.json`. Decisions include SHA-256 checksums. Review must cover every requirement ID with PASS and nonempty evidence and no findings; test results must independently pass. Human acceptance is still manual. Timing is measured by the controller; token usage is not collected yet. SQLite history is not resumable. Use a new run for each experiment.

## Safety and limitations

Docker uses no network, read-only root/source/tests, dropped capabilities, non-root UID, no-new-privileges, CPU/RAM/process limits and a writable temporary filesystem. The controller rejects unexpected test counts, skipped tests and zero tests. This is a defense-in-depth development sandbox, not an adversarial security boundary: untrusted code can still attempt to game test outputs, and Docker shares the host kernel. Do not expose secrets, Docker socket or broad host mounts. Review all generated code. Tests cover core behavior but do not prove transactional atomicity under faults, all concurrency behavior, or absence of security defects. Reviewer evidence remains a model judgment. The included test fixture is specific to this incident application (two fixed filenames and test class); arbitrary projects require adapting the contract. No live Docker or ADK/Ollama execution has been performed in the build environment. Local controller tests use simulated agent/validator responses. No GUI or web server is included; CLI is the chosen medium-difficulty scope.

## Milestone records

- [v1.1 experiment](experiments/v1.1/REPORT.md)
- [v2.0 experiment and evidence](experiments/v2.0/REPORT.md)
- [Engineering blog](https://rachmat.jarcode.workers.dev/)
- [License proposal](LICENSE-PROPOSAL.md)
