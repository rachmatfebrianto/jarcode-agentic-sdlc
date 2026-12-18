import argparse
import asyncio
import datetime
import os
import subprocess
from pathlib import Path
from .agents import ask
from .controller import run


# Check Docker and get baseline approval before starting a run.
def main():
    p = argparse.ArgumentParser(
        description='jarcode Agentic SDLC v2.0; Docker only; no deployment'
    )
    p.add_argument(
        '--requirements', type=Path, default=Path('example/requirements.json')
    )
    p.add_argument('--tests', type=Path, default=Path('example/test_app.py'))
    p.add_argument('--model', default='qwen3-coder:accuracy128K')
    p.add_argument('--image', default='python:3.11-slim')
    p.add_argument('--iterations', type=int, default=10, choices=range(1, 31))
    p.add_argument('--agent-timeout', type=int, default=1800)
    p.add_argument('--initial', type=Path)
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    if a.agent_timeout <= 0:
        p.error('timeout must be positive')
    if os.geteuid() == 0:
        raise SystemExit('Use a non-root user with Docker access')
    for cmd in (['docker', 'info'], ['docker', 'image', 'inspect', a.image]):
        subprocess.run(cmd, stdout=subprocess.DEVNULL, check=True, timeout=30)
    print(a.requirements.read_text())
    print('Review protected tests at', a.tests)
    if input('Type APPROVE to authorize this baseline: ') != 'APPROVE':
        raise SystemExit('Cancelled')
    out = a.output or Path('runs') / datetime.datetime.now().strftime(
        '%Y%m%d-%H%M%S-%f'
    )
    print(
        asyncio.run(
            run(
                a.requirements,
                a.tests,
                out,
                a.model,
                a.image,
                a.iterations,
                ask,
                agent_timeout=a.agent_timeout,
                initial=a.initial,
            )
        )
    )
    print('Artifacts:', out, '; no deployment performed')


if __name__ == '__main__':
    main()
