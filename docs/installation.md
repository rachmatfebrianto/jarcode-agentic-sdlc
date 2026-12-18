# Installation

Live experiments use a Linux host, Python 3.11, Docker, and a local Ollama instance. Run as a non-root user with Docker access. The mocked controller suite runs independently on Linux and Windows with the Python standard library.

## Controller tests

```sh
python -m unittest discover -s tests -v
```

## Live v2 experiment

Use the README at the selected historical tag for version-specific details. From a v2 checkout on Linux:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip freeze > installed-versions.txt
docker info
docker image inspect python:3.11-slim
ollama show qwen3-coder:accuracy128K
```

If the image is missing, pull `python:3.11-slim`. If the profile is missing, obtain the base model separately and follow the kit's `Modelfile.accuracy128K` instructions. Record the image digest, dependency versions and model settings. The historical Python dependencies are unpinned.

After reviewing `example/requirements.json` and `example/test_app.py`, run:

```sh
python -m lab --iterations 10 --agent-timeout 1800
```

Use the local Ollama endpoint or a secured endpoint on a trusted network. See [security guidance](../SECURITY.md).
