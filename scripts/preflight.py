#!/usr/bin/env python3
"""Read-only AWS checks; resolves an add-on version and validates its configuration schema."""
import json,subprocess,sys
from pathlib import Path
import jsonschema
ROOT=Path(__file__).resolve().parents[1]
def aws(*args):
 return json.loads(subprocess.check_output(['aws',*args,'--output','json'],text=True))
identity=aws('sts','get-caller-identity')
# Account IDs are local evidence, never included in the downloadable source.
p=ROOT/'.local';p.mkdir(mode=0o700,exist_ok=True)
(p/'identity.json').write_text(json.dumps(identity,indent=2))
versions=aws('eks','describe-addon-versions','--addon-name','amazon-cloudwatch-observability','--kubernetes-version','1.35')
items=versions['addons'][0]['addonVersions']
items=[v for v in items if v['addonVersion'].startswith('v8.')]
if not items:sys.exit('No supported 8.x CloudWatch add-on for this EKS version/region. Stop and review configuration; do not silently substitute an older schema.')
version=items[0]['addonVersion']
schema=aws('eks','describe-addon-configuration','--addon-name','amazon-cloudwatch-observability','--addon-version',version)
config=json.loads((ROOT/'labs/cloudwatch-config.json').read_text())
jsonschema.validate(config,json.loads(schema['configurationSchema']))
(p/'cw-addon-version.txt').write_text(version+'\n')
(p/'cw-addon-schema.json').write_text(json.dumps(schema,indent=2))
print('AWS identity resolved. CloudWatch add-on schema accepted:',version)
print('Review .local/identity.json and target Region before provisioning. No cloud resources were created.')
