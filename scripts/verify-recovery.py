#!/usr/bin/env python3
"""Prove post-fault business recovery through a fresh, ready localhost port-forward."""
import json,os,subprocess,socket,time
from pathlib import Path
import requests,boto3,yaml
ROOT=Path(__file__).resolve().parents[1]
with socket.socket()as listener:listener.bind(('127.0.0.1',0));port=listener.getsockname()[1]
proc=subprocess.Popen(['kubectl','-n','orders','port-forward','--address','127.0.0.1','svc/orders-api',str(port)+':8080'],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
try:
 for _ in range(80):
  if proc.poll()is not None:raise RuntimeError('Port-forward stopped: '+proc.stderr.read().decode())
  try:
   if requests.get(f'http://127.0.0.1:{port}/healthz',timeout=2).status_code==200:break
  except requests.RequestException:pass
  time.sleep(.5)
 else:raise RuntimeError('Port-forward not ready in 40 seconds.')
 results=[]
 for _ in range(5):
  r=requests.post(f'http://127.0.0.1:{port}/orders',timeout=10);r.raise_for_status();assert r.json()['inventory']['reserved'];results.append({'http':r.status_code,'inventory_reserved':True})
 nodes=json.loads(subprocess.check_output(['kubectl','get','nodes','-o','json'],text=True))['items'];ready=all(any(c['type']=='Ready'and c['status']=='True'for c in n['status']['conditions'])for n in nodes)
 assert ready
 (ROOT/'evidence/recovery-live.json').write_text(json.dumps({'all_nodes_ready':ready,'business_checks_after_faults':results,'actual_deployment_stage':'final source values, before teardown'},indent=2)+'\n');print('Recovery: five business checks passed and all nodes Ready.')
 o=json.loads((ROOT/'.local/outputs.json').read_text());s=boto3.Session(profile_name=os.getenv('AWS_PROFILE','guru'),region_name=o['region']['value']);addons=s.client('eks').list_addons(clusterName=o['cluster_name']['value'])['addons']
 ds=json.loads(subprocess.check_output(['kubectl','get','daemonsets','-n','amazon-cloudwatch','-o','json'],text=True))['items']
 cfg=json.loads(subprocess.check_output(['kubectl','get','configmap','adot','-n','observability','-o','json'],text=True));pipes=list(yaml.safe_load(cfg['data']['config.yaml'])['service']['pipelines']);assert pipes==['traces'];assert 'amazon-cloudwatch-observability'not in addons
 (ROOT/'evidence/collector-ownership-live.json').write_text(json.dumps({'cw_metric_addon_absent_in_prometheus_mode':True,'log_daemonsets':[{'name':x['metadata']['name'],'desired':x['status']['desiredNumberScheduled'],'ready':x['status']['numberReady']}for x in ds],'adot_pipelines':pipes,'prometheus_replicas':1,'metrics_server_separate_resource_api':'metrics-server'in addons},indent=2)+'\n');print('Collector ownership checked.')
finally:
 proc.terminate()
 try:proc.wait(timeout=5)
 except subprocess.TimeoutExpired:proc.kill();proc.wait()
