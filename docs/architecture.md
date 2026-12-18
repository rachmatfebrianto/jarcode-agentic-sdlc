# Architecture

1. The operator approves the requirements and acceptance tests. The controller copies those inputs and checks their bytes throughout the run.
2. The coder proposes application source. v1.1 handles one Python file. v2 accepts a JSON object containing two allowlisted files. Google ADK uses separate sessions for coder and reviewer, with both roles using the configured Ollama model via LiteLLM.
3. Docker runs the protected acceptance tests. The v2 controller checks the expected test count and validation status. Neither agent receives filesystem or shell tools.
4. The reviewer receives source, requirements and validation output. The controller checks the verdict and the hashes before routing to repair or stopping. A passing gate yields `AWAITING_HUMAN_APPROVAL`.
5. Per-iteration files record decisions, validation and review. v2 adds stage timings. SQLite records run history.

v2.0.1 writes the candidate as the same UTF-8 bytes used for its digest. This keeps the checksum truthful on Windows, where text-mode writes can translate line endings.
