# jarcode Agentic SDLC Lab

**Accuracy-first local software engineering | v0.1.1 Docker starter | jarcode.com**

Human-approved requirements -> ADK Coder -> isolated acceptance tests -> ADK Reviewer -> deterministic gate -> repair or human approval. Both agents use one local Ollama model sequentially. This is a CLI-first, single-Python-file proof of concept, not a general autonomous coding platform.

## Hardware and model

Target: Linux, 32 GB installed RAM (30 GiB usable), 8 GB VRAM, Qwen3-Coder 30.5B MoE Q4_K_M. Prior observed average generation rate at 32K was 20.80 tokens/s; no 128K performance or retrieval guarantee. Existing systemd settings (Q8_0 KV, Flash Attention, one parallel request, one loaded model) remain unchanged. The model profile sets 131072 tokens, 8192 output tokens, temperature 0.2, top_p 0.9, top_k 20, seed 42 and num_batch 128. Reviewer requests temperature 0.1; verify provider forwarding in actual requests. A 128K window is a ceiling, not a target. The starter intentionally limits each assembled prompt to 100,000 UTF-8 bytes as a conservative guard, not an exact token count; it does not exercise the entire 128K window.

## Setup

From the extracted project directory, using Python 3.11+ and Docker (rootless preferred):

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip freeze > installed-versions.txt
ollama show qwen3-coder:30b
ollama create qwen3-coder:accuracy128K -f Modelfile.accuracy128K
ollama show qwen3-coder:accuracy128K
docker info
docker pull docker.io/library/python:3.11-slim
```

Only create the new tag if it does not already exist or you explicitly intend to replace that tag. No existing tag or systemd service is edited by this project. The Docker image pull and Python dependency installation require network access once; runtime model inference is local. Use a trusted container image, ideally pinned by digest, and record installed package versions. The dependencies are deliberately not claimed to be a tested lockfile.

Verify the new profile using `ollama run qwen3-coder:accuracy128K --verbose` and `ollama ps`; monitor `vmstat 1`, `free -h` and `nvidia-smi` during inference. Stop other workloads if there is sustained swap activity. If 128K cannot load safely, use the explicit `--model` option with an existing smaller-context profile rather than silently changing configuration.

## Run

```sh
python -m unittest discover -s tests -v
python -m lab
```

Read `example/requirements.json` and `example/test_solution.py` before typing APPROVE. The CLI defaults to the 128K profile, five iterations, a 900-second timeout per agent invocation, and 60 seconds for container validation. It never deploys code. `--iterations` accepts 1 through 10; `--requirements`, `--tests`, `--model`, `--image` and `--output` override defaults. Use a new output directory for every run.

```sh
python -m lab --requirements example/requirements.json --tests example/test_solution.py --iterations 3
```

## Workflow and evidence

ADK Agent + LiteLlm + Runner implements each role invocation; a plain Python controller implements deterministic routing rather than relying on a model to stop the loop. Fresh ADK sessions prevent uncontrolled chat-history growth. The controller sends original requirements, protected test text, latest source and latest feedback to the Coder. The Reviewer gets original requirements, source, tests and actual validation output. Neither agent receives filesystem or shell tools. The controller extracts one Python code block or raw source and writes only solution.py into the new iteration directory. The Reviewer returns JSON; malformed output fails the gate.

The acceptance gate requires successful sandbox test process, a passing reviewer report without HIGH or CRITICAL findings, and unchanged requirement/test snapshots. Identical source on two successive repairs triggers NO_PROGRESS. A successful gate means AWAITING_HUMAN_APPROVAL, not production approval. Inspect source, tests, reports and remaining findings manually. No code is automatically copied into a production repository.

```text
runs/<timestamp>/
  requirements.json
  test_solution.py
  history.sqlite
  status.json
  iteration-01/
    coder.txt
    solution.py
    reviewer.txt
    validation.json
    review.json
    decision.json
  iteration-02/ ...
```

The SQLite database records completed iterations, source hashes, validation, review, decision and elapsed time. Iteration directories are immutable by convention; the application does not implement resume, Git commits, or automatic rollback. To compare checkpoints manually, use `diff -u` or import reviewed source into your own Git repository. An interruption may leave partial artifacts without a final status.

## Safety and limitations

- Run with Docker (rootless preferred); do not run the CLI as root. The validator mounts source and tests read-only, disables container networking, drops capabilities, sets memory/CPU/PID limits and uses a read-only root filesystem. The container image is not downloaded automatically. If Docker is absent, validation fails closed.
- Generated Python remains untrusted. Container isolation reduces risk but is not a perfect security boundary. Use a disposable VM for hostile code. Tests and candidate run in the same interpreter: malicious code could forge test output or tamper with test execution. The exit-code/output gate is intended for cooperative model experiments, not adversarial certification. Independently review source and use out-of-process black-box tests for stronger assurance.
- Tests verify only covered behavior; reviewer findings are model judgments, not proof. Some requirements (complexity, dependency policy) need independent human or static checks.
- Local model calls are configured via OLLAMA_API_BASE (default loopback). ADK/LiteLLM dependencies may have their own telemetry/network behavior; use a firewall if strict offline operation is required. No cloud model fallback is configured.
- The starter handles one Python source file. Multi-file patch tools, security scanners, web UI, explicit token accounting, Git checkpoints and resumable state are future extensions.
- The six original controller tests use fake agent replies and fake validator results. They do not run generated code or verify a real model, ADK transport, Docker isolation, 128K retrieval or end-to-end convergence. Live ADK/Ollama and Docker execution are not verified in this build environment. Docker command construction is tested with mocked subprocess calls. Docker daemon access is privileged; never expose its socket to generated code.

## Next experiment

Run the provided merge_intervals project three times with identical settings and record first-pass test count, final test count, number of repairs, total elapsed time and human intervention. Compare against the same single-prompt task. Later add hidden acceptance tests, out-of-process checks, multi-file patches and Git checkpoints.

## References

- ADK Ollama model integration: https://github.com/google/adk-docs/blob/main/docs/agents/models/ollama.md
- ADK Runner: https://github.com/google/adk-python/blob/main/docs/guides/runners/runner/index.md
- ADK LLM agents: https://github.com/google/adk-python/blob/main/docs/guides/agents/llm_agent/index.md
