#!/usr/bin/env python3
"""Inject invalid-audience web identity only into the workshop autoscaler, then restore."""
import copy,json,subprocess,time
from pathlib import Path
k=['kubectl','-n','kube-system']
def run(*a):return subprocess.run(k+list(a),check=True,capture_output=True,text=True)
d=json.loads(run('get','deployment','cluster-autoscaler','-o','json').stdout)
original=d['spec']['template'];fault=copy.deepcopy(original)
assert original['spec']['serviceAccountName']=='cluster-autoscaler'
container=fault['spec']['containers'][0]
role=json.loads(run('get','serviceaccount','cluster-autoscaler','-o','json').stdout)['metadata']['annotations']['eks.amazonaws.com/role-arn']
container.setdefault('env',[]).append({'name':'AWS_ROLE_ARN','value':role})
container.setdefault('env',[]).append({'name':'AWS_WEB_IDENTITY_TOKEN_FILE','value':'/var/run/fault-token/token'})
container.setdefault('volumeMounts',[]).append({'name':'fault-token','mountPath':'/var/run/fault-token','readOnly':True})
fault['spec'].setdefault('volumes',[]).append({'name':'fault-token','projected':{'sources':[{'serviceAccountToken':{'path':'token','audience':'observability-invalid','expirationSeconds':600}}]}})
try:
 run('patch','deployment','cluster-autoscaler','--type=json','-p',json.dumps([{'op':'replace','path':'/spec/template','value':fault}]))
 # A deliberately broken startup cannot become Ready. Inspect the new Pod, not the old healthy replica.
 time.sleep(25)
 pods=json.loads(run('get','pods','-l','app=cluster-autoscaler','-o','json').stdout)['items']
 pod=max(pods,key=lambda x:x['metadata']['creationTimestamp'])['metadata']['name']
 logs=run('logs',pod,'--tail=100').stdout
 Path('.local/autoscaler-fault.log').write_text(logs)
 if not any(x in logs.lower() for x in ['incorrect token audience','invalididentitytoken']):raise RuntimeError('No expected credential-failure signature; inspect actual logs.')
 print('Credential-failure output captured locally. Verify the ingested record, metric and alarm separately.')
finally:
 run('patch','deployment','cluster-autoscaler','--type=json','-p',json.dumps([{'op':'replace','path':'/spec/template','value':original}]))
 run('rollout','status','deployment/cluster-autoscaler','--timeout=180s')
 print('Original autoscaler template restored. Confirm successful AWS discovery in logs.')
