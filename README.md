# Jarcode Agentic SDLC Lab

A local, experimental software engineering workflow. Google ADK runs a coder and reviewer through LiteLLM and Ollama. A Python controller records the run and checks its evidence. Docker runs the acceptance tests.

Follow the [Agentic AI Engineering series](https://rachmat.jarcode.workers.dev/articles/series/agentic-ai-engineering) on Rachmat's engineering blog.

## Quick start

The current stable experimental baseline is [v2.0.1](https://github.com/rachmatfebrianto/jarcode-agentic-sdlc/releases/tag/v2.0.1). For a live run, use Linux with Python 3.11, Docker, and a local Ollama instance. Run as a non-root user with Docker access.

```bash
git clone https://github.com/rachmatfebrianto/jarcode-agentic-sdlc.git
cd jarcode-agentic-sdlc
git switch --detach v2.0.1
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v

docker info
docker image inspect python:3.11-slim || docker pull python:3.11-slim
ollama show qwen3-coder:accuracy128K
```

If the Ollama profile is missing, obtain the base model with `ollama pull qwen3-coder:30b` and create the profile with `ollama create qwen3-coder:accuracy128K -f Modelfile.accuracy128K`. See [installation](docs/installation.md) for recording dependency versions and configuring the local endpoint.

Read [the requirements](example/requirements.json) and [the acceptance tests](example/test_app.py), then run:

```bash
python -m lab --iterations 10 --agent-timeout 1800
```

Type `APPROVE` only after reviewing the inputs. If the run reaches `AWAITING_HUMAN_APPROVAL`, review the generated code and evidence before accepting it.

All live v1.1 and v2.0 agentic SDLC experiments ran on `alder-lake` with 32 GB RAM and CPU-only inference. The standalone model benchmarks ran earlier on `coffee-lake` with 32 GB RAM and 8 GB VRAM. The demonstrated agentic workloads ran without a dedicated GPU. Performance depends on hardware and model configuration. The framework remains experimental.

## Reproduce a milestone

| Ref | Experiment | Reproduction |
| --- | --- | --- |
| `v1.1.0` | Single-file interval merging. The original kit is labeled v0.1.1. | Check out this tag and follow its README. Use its interval-merging requirements and protected tests, then run `python -m lab` on Linux with Docker and the configured Ollama model. [Run report](experiments/v1.1/REPORT.md) |
| `v2.0.0` | Original two-file Local Service Incident Tracker. | Check out this tag and follow its README. Use Linux and run `python -m lab --iterations 10 --agent-timeout 1800`. [Run report](experiments/v2.0/REPORT.md) |
| `v2.0.1` | Same v2 controller workflow with consistent candidate bytes across platforms. | Follow [installation](docs/installation.md). Run the same incident-tracker command on Linux. |

Use a fresh run directory and approve the displayed requirements and protected tests before starting. The controller stops for human approval. The historical incident tracker and its [independent audit findings](experiments/v2.0/AUDIT.md) are preserved.

## Documentation

- [Architecture](docs/architecture.md)
- [Installation and verification](docs/installation.md)
- [Experiment methodology](docs/experiment-methodology.md)
- [Evidence inventory](experiments/README.md)
- [Security](SECURITY.md)
- [MIT license](LICENSE) for original project code. Third-party models and dependencies retain their own terms.

## v2.0.1 live evidence

[M06](experiments/v2.0.1/REPORT.md) records a completed CPU-only Linux run of the v2.0.1 baseline on Alder Lake. The controller reached human approval with 19/19 acceptance tests and the same candidate bytes as the recorded v2.0 run. See the [independent audit](experiments/v2.0.1/AUDIT.md) for the remaining application defects. Controller CI covers Linux and Windows. This live run covers Linux.
