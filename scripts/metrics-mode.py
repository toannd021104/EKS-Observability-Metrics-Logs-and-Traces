#!/usr/bin/env python3
"""Switch infrastructure metric owners; log and trace collectors are separately owned."""
import argparse,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def run(*cmd):return subprocess.run(cmd,cwd=ROOT,check=True)
def out(*cmd):return subprocess.check_output(cmd,cwd=ROOT,text=True)
p=argparse.ArgumentParser();p.add_argument('mode',choices=['cloudwatch','prometheus','amp']);a=p.parse_args()
o=json.loads((ROOT/'.local/outputs.json').read_text());name=o['cluster_name']['value']
# Refuse to touch an unexpected kubeconfig or foreign cluster.
endpoint=json.loads(out('aws','eks','describe-cluster','--name',name,'--output','json'))['cluster']['endpoint']
current=json.loads(out('kubectl','config','view','--minify','-o','json'))['clusters'][0]['cluster']['server']
if current!=endpoint:sys.exit('Kubeconfig does not match the workshop cluster endpoint.')
addons=json.loads(out('aws','eks','list-addons','--cluster-name',name,'--output','json'))['addons']
releases=json.loads(out('helm','list','-n','observability','-o','json'))
exists=any(r['name']=='obs' for r in releases)
if a.mode=='cloudwatch':
 if exists:run('helm','uninstall','obs','-n','observability','--wait','--timeout','10m')
 # Wait for old Prometheus pods so the handoff does not overlap scrapers.
 run('kubectl','wait','--for=delete','pod','-n','observability','-l','app.kubernetes.io/name=prometheus','--timeout=180s')
 version=(ROOT/'.local/cw-addon-version.txt').read_text().strip()
 action='update-addon' if 'amazon-cloudwatch-observability' in addons else 'create-addon'
 run('aws','eks',action,'--cluster-name',name,'--addon-name','amazon-cloudwatch-observability','--addon-version',version,'--service-account-role-arn',o['roles']['value']['cloudwatch'],'--configuration-values','file://labs/cloudwatch-config.json')
 run('aws','eks','wait','addon-active','--cluster-name',name,'--addon-name','amazon-cloudwatch-observability')
else:
 if a.mode=='amp' and not o['amp_endpoint']['value']:sys.exit('enable_amp=true is required in foundation; refresh outputs and run render.py.')
 if 'amazon-cloudwatch-observability' in addons:
  run('aws','eks','delete-addon','--cluster-name',name,'--addon-name','amazon-cloudwatch-observability')
  # Deleting the add-on must complete before introducing the new owner.
  import time
  for _ in range(60):
   now=json.loads(out('aws','eks','list-addons','--cluster-name',name,'--output','json'))['addons']
   if 'amazon-cloudwatch-observability' not in now:break
   time.sleep(5)
  else:sys.exit('Add-on deletion did not complete in 5 minutes.')
 run('kubectl','wait','--for=delete','pod','-n','amazon-cloudwatch','-l','app.kubernetes.io/name=cloudwatch-agent','--timeout=180s')
 version=json.loads((ROOT/'versions.json').read_text())['charts']['kube-prometheus-stack']['version']
 run('helm','repo','add','prometheus-community','https://prometheus-community.github.io/helm-charts')
 run('helm','repo','update','prometheus-community')
 values='.local/rendered/amp-values.yaml' if a.mode=='amp' else '.local/rendered/prometheus-values.yaml'
 chart=ROOT/'.local/charts/kube-prometheus-stack.tgz'
 if not chart.exists():
  import urllib.request,hashlib
  entry=json.loads((ROOT/'versions.json').read_text())['charts']['kube-prometheus-stack']
  blob=urllib.request.urlopen(entry['url'],timeout=90).read()
  if hashlib.sha256(blob).hexdigest()!=entry['sha256']:sys.exit('Prometheus chart checksum mismatch.')
  chart.parent.mkdir(parents=True,exist_ok=True);chart.write_bytes(blob)
 import hashlib
 expected=json.loads((ROOT/'versions.json').read_text())['charts']['kube-prometheus-stack']['sha256']
 if hashlib.sha256(chart.read_bytes()).hexdigest()!=expected:sys.exit('Cached Prometheus chart checksum mismatch.')
 run('helm','upgrade','--install','obs',str(chart),'--version',version,'-n','observability','--create-namespace','-f',values,'--wait','--timeout','15m')
 run('kubectl','apply','-f','labs/prometheus/app-monitor.yaml','-f','labs/prometheus/rules.yaml')
(ROOT/'.local/metrics-mode.txt').write_text(a.mode+'\n')
print('Mode:',a.mode,'Verify ingestion, labels and readiness using the lesson; this does not prove AWS telemetry delivery.')
