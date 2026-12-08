#!/usr/bin/env python3
"""Install checksum-verified Linux amd64 kubectl and reference Hugo locally."""
import hashlib,platform,subprocess,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if platform.system()!='Linux' or platform.machine() not in ('x86_64','AMD64'):raise SystemExit('Use the official binaries for your OS/architecture.')
p=ROOT/'.local/bin';p.mkdir(parents=True,exist_ok=True)
u='https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl'
blob=urllib.request.urlopen(u,timeout=90).read();checksum=urllib.request.urlopen(u+'.sha256',timeout=30).read().decode().strip()
if hashlib.sha256(blob).hexdigest()!=checksum:raise SystemExit('kubectl checksum mismatch')
f=p/'kubectl';f.write_bytes(blob);f.chmod(0o755)
subprocess.run(['python3',str(ROOT/'scripts/install-hugo.py')],check=True)
print('Installed kubectl 1.35.0 and Hugo Extended 0.128.0 under .local/bin.')
