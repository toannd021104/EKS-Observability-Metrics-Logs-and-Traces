#!/usr/bin/env python3
"""Allowlist source; exclude state, credentials, runtime images and author-only source captures."""
from pathlib import Path
import zipfile
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'workshop/static/downloads/lab-source.zip';out.parent.mkdir(parents=True,exist_ok=True)
blocked={'.local','.venv','.terraform','.git','__pycache__','public','resources','downloads','official'}
allowed={'.py','.sh','.tf','.hcl','.yaml','.yml','.json','.html','.md','.txt','.svg','.drawio','.png','.jpg','.jpeg','.webp','.gif','.ico','.woff','.woff2','.ttf','.eot','.css','.js','.toml','.xml','.sql'}
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
 for name in ['workshop','labs','scripts','evidence','architecture','tests','.github']:
  for p in sorted((ROOT/name).rglob('*')):
   if not p.is_file() or blocked.intersection(p.relative_to(ROOT).parts):continue
   if any(x in p.name for x in ['.tfvars','.tfplan','.tfstate']):continue
   if p.suffix not in allowed and p.name not in ['Dockerfile','.terraform.lock.hcl','LICENSE','LICENSE.md','LICENSE.txt']:continue
   z.write(p,p.relative_to(ROOT))
 for name in ['README.md','requirements-dev.txt','THIRD_PARTY.md','.gitignore','VERIFICATION.md','SOURCES.md','versions.json']:
  if (ROOT/name).exists():z.write(ROOT/name,name)
print('Packaged source:',out.relative_to(ROOT))
