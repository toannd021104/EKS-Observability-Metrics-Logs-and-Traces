#!/usr/bin/env python3
import json,subprocess
from pathlib import Path
o=json.loads(Path('.local/outputs.json').read_text());name=o['cluster_name']['value']
def result(*args):return json.loads(subprocess.check_output(['aws',*args,'--output','json'],text=True))
existing=result('eks','list-addons','--cluster-name',name)['addons']
if 'metrics-server' not in existing:
 v=result('eks','describe-addon-versions','--addon-name','metrics-server','--kubernetes-version','1.35')['addons'][0]['addonVersions']
 version=next((x['addonVersion'] for x in v if any(c.get('defaultVersion') for c in x['compatibilities'])),v[0]['addonVersion'])
 result('eks','create-addon','--cluster-name',name,'--addon-name','metrics-server','--addon-version',version)
 Path('.local/metrics-server-version.txt').write_text(version+'\n')
subprocess.run(['aws','eks','wait','addon-active','--cluster-name',name,'--addon-name','metrics-server'],check=True)
print('Metrics Server add-on ACTIVE; inspect resource API values next.')
