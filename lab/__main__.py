import argparse
import asyncio
import datetime
import os
import subprocess
from pathlib import Path
from .agents import ask
from .controller import run

p=argparse.ArgumentParser(description='Local ADK engineering loop; never deploys code')
p.add_argument('--requirements',type=Path,default=Path('example/requirements.json'))
p.add_argument('--tests',type=Path,default=Path('example/test_solution.py'))
p.add_argument('--model',default='qwen3-coder:accuracy128K')
p.add_argument('--image',default='docker.io/library/python:3.11-slim')
p.add_argument('--iterations',type=int,choices=range(1,11),default=5)
p.add_argument('--output',type=Path,default=None)
a=p.parse_args()
if os.geteuid()==0: raise SystemExit('Run as a non-root user with Docker access')
try:
    subprocess.run(['docker','info'],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True,text=True,timeout=15)
    subprocess.run(['docker','image','inspect',a.image],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True,text=True,timeout=15)
except (OSError,subprocess.SubprocessError) as exc: raise SystemExit(f'Docker preflight failed: {exc}. Check Docker access and pull {a.image} first.')
if input('Confirm you reviewed requirements and acceptance tests [type APPROVE]: ')!='APPROVE': raise SystemExit('Cancelled')
out=a.output or Path('runs')/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
print(asyncio.run(run(a.requirements,a.tests,out,a.model,a.image,a.iterations,ask)))
print('Inspect artifacts in',out,'; no deployment or automatic approval is performed.')
