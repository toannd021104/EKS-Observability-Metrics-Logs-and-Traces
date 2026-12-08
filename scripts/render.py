#!/usr/bin/env python3
"""Render local values from actual Terraform outputs; never publish account-specific artifacts."""
import json,os
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1]
o=json.loads((ROOT/'.local/outputs.json').read_text())
get=lambda k:o[k]['value']
image=(ROOT/'.local/image.txt').read_text().strip() if (ROOT/'.local/image.txt').exists() else 'NOT_BUILT'
values={'CLUSTER_NAME_VALUE':get('cluster_name'),'AWS_REGION_VALUE':get('region'),'FLUENT_BIT_ROLE':get('roles')['fluent_bit'],'ADOT_ROLE':get('roles')['adot'],'AUTOSCALER_ROLE':get('roles')['autoscaler'],'WORKSHOP_IMAGE':image}
out=ROOT/'.local/rendered';out.mkdir(parents=True,exist_ok=True)
for src,dst in [('labs/app/autoscaler.yaml','autoscaler.yaml'),('labs/app/workload.yaml','workload.yaml'),('labs/app/events.yaml','events.yaml'),('labs/faults/pods.yaml','faults.yaml'),('labs/adot/collector.yaml','adot.yaml'),('labs/fluent-bit/values.yaml','fluent-bit-values.yaml'),('labs/prometheus/values.yaml','prometheus-values.yaml')]:
 text=(ROOT/src).read_text()
 for k,v in values.items():text=text.replace(k,v)
 (out/dst).write_text(text)
# remote_write adds a destination, not another collector.
prom=yaml.safe_load((out/'prometheus-values.yaml').read_text())
if get('amp_endpoint'):
 prom['prometheus']['serviceAccount']['annotations']={'eks.amazonaws.com/role-arn':get('roles')['prometheus']}
 prom['prometheus']['prometheusSpec']['remoteWrite']=[{'url':get('amp_endpoint')+'api/v1/remote_write','sigv4':{'region':get('region')},'queueConfig':{'maxSamplesPerSend':1000,'maxShards':10,'capacity':2500}}]
(out/'amp-values.yaml').write_text(yaml.safe_dump(prom,sort_keys=False))
print('Rendered into .local/rendered. NOT_BUILT indicates you must build the app before deploying it.')
