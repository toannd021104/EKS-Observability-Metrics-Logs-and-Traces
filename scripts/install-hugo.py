#!/usr/bin/env python3
"""Install the reference-compatible Hugo Extended release to .local/bin/."""
from pathlib import Path
import hashlib,io,platform,tarfile,urllib.request
ROOT=Path(__file__).resolve().parents[1]
if platform.system()!='Linux' or platform.machine() not in ('x86_64','AMD64'):
    raise SystemExit('Use Hugo Extended 0.128.0 from the official release for your operating system.')
URL='https://github.com/gohugoio/hugo/releases/download/v0.128.0/hugo_extended_0.128.0_linux-amd64.tar.gz'
EXPECTED='a39cd72eff188f8596f09f3a7db9195477c4ce21072d286832f9fde15ba5d336'
with urllib.request.urlopen(URL,timeout=120) as response:data=response.read()
if hashlib.sha256(data).hexdigest()!=EXPECTED:raise SystemExit('Hugo archive checksum mismatch')
with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as archive:
    payload=archive.extractfile('hugo').read()
path=ROOT/'.local/bin/hugo';path.parent.mkdir(parents=True,exist_ok=True)
temporary=path.with_suffix('.download');temporary.write_bytes(payload);temporary.chmod(0o755);temporary.replace(path)
print('Installed verified Hugo Extended 0.128.0 to .local/bin/hugo')
