# Jarcode Agentic SDLC Lab

A local, experimental software engineering workflow. Google ADK runs a coder and reviewer through LiteLLM and Ollama. A Python controller records the run and checks its evidence. Docker runs the acceptance tests.

Follow the project on [Rachmat's engineering blog](https://rachmat.jarcode.workers.dev/). The Agentic AI Engineering series is still in draft. Its planned public URL is `https://rachmat.jarcode.workers.dev/articles/series/agentic-ai-engineering`.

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
