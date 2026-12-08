#!/usr/bin/env python3
"""Tear down only this workshop's recorded states and output-derived resources."""
import argparse,json,os,subprocess,time
from pathlib import Path
import boto3
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');a=p.parse_args()
o=json.loads((ROOT/'.local/outputs.json').read_text());name=o['cluster_name']['value'];region=o['region']['value']
if not name.startswith('eks-observability-'):raise SystemExit('Unexpected resource scope.')
s=boto3.Session(profile_name=os.getenv('AWS_PROFILE','guru'),region_name=region)
expected=json.loads((ROOT/'.local/identity.json').read_text())['Account']
if s.client('sts').get_caller_identity()['Account']!=expected:raise SystemExit('Current AWS account differs from the recorded workshop identity. No teardown performed.')
state={}
for module in ['foundation','alerts','archive','build']:
 f=ROOT/'labs'/module/'terraform.tfstate'
 if f.exists():state[module]=json.loads(f.read_text())
if not (ROOT/'.local/created-resource-states.json').exists(): (ROOT/'.local/created-resource-states.json').write_text(json.dumps(state,indent=2))
print('Scope:',name,'Modules:',', '.join(state),flush=True)
if not a.execute:print('Dry-run. --execute deletes only resources recorded in these workshop states.');raise SystemExit(0)
try:
 c=s.client('eks').describe_cluster(name=name)['cluster']
 if c.get('tags',{}).get('Workshop')!='eks-observability':raise SystemExit('Cluster ownership tag mismatch.')
except s.client('eks').exceptions.ResourceNotFoundException:pass

def run(cmd,check=True):
 print('STEP',cmd[:3],flush=True);r=subprocess.run(cmd,cwd=ROOT,env=os.environ.copy(),check=check);return r

def tf(module,*args):return run(['terraform','-chdir=labs/'+module,*args,'-auto-approve','-input=false','-no-color'])
def empty(bucket):
 if not bucket.startswith(name+'-'):raise SystemExit('Bucket outside workshop naming scope.')
 s3=s.client('s3')
 try:s3.head_bucket(Bucket=bucket)
 except Exception as exc:
  if getattr(exc,'response',{}).get('ResponseMetadata',{}).get('HTTPStatusCode')==404:
   print('Recorded bucket already absent.',flush=True);return
  raise
 for page in s3.get_paginator('list_objects_v2').paginate(Bucket=bucket):
  objects=[{'Key':x['Key']}for x in page.get('Contents',[])]
  if objects:s3.delete_objects(Bucket=bucket,Delete={'Objects':objects,'Quiet':True})
 for page in s3.get_paginator('list_multipart_uploads').paginate(Bucket=bucket):
  for x in page.get('Uploads',[]):s3.abort_multipart_upload(Bucket=bucket,Key=x['Key'],UploadId=x['UploadId'])
 print('Emptied only recorded workshop bucket.',flush=True)
# Stop the scaling reconciler and metric stack while their control plane is healthy.
run(['kubectl','delete','-f','.local/rendered/autoscaler.yaml','--ignore-not-found','--timeout=120s'],check=False)
run(['helm','uninstall','obs','-n','observability','--wait','--timeout','5m','--ignore-not-found'],check=False)
run(['helm','uninstall','fluent-bit','-n','amazon-cloudwatch','--wait','--timeout','3m','--ignore-not-found'],check=False)
for deploy,ns in [('orders-api','orders'),('inventory','orders'),('adot','observability'),('event-watcher','observability')]:run(['kubectl','delete','deployment',deploy,'-n',ns,'--ignore-not-found','--timeout=60s'],check=False)
# Alarms/notifications must not interpret the deliberate teardown as another incident.
if 'alerts'in state:tf('alerts','destroy')
if 'archive'in state:
 tf('archive','destroy','-target=aws_cloudwatch_log_subscription_filter.app','-target=aws_kinesis_firehose_delivery_stream.archive')
 arc=json.loads((ROOT/'.local/archive-outputs.json').read_text());empty(arc['bucket']['value']);tf('archive','destroy')
if 'build'in state:
 b=json.loads((ROOT/'.local/build-outputs.json').read_text())
 ids=s.client('codebuild').list_builds_for_project(projectName=b['project']['value']).get('ids',[])
 if ids and any(x['buildStatus']=='IN_PROGRESS'for x in s.client('codebuild').batch_get_builds(ids=ids[:100])['builds']):raise SystemExit('A recorded project build is still running; stop/review it before deletion.')
 empty(b['bucket']['value']);tf('build','destroy','-var-file=../../.local/build.tfvars.json')
# Remove only the managed add-ons installed by these lessons.
eks=s.client('eks')
for addon in eks.list_addons(clusterName=name)['addons']:
 if addon not in ['metrics-server','amazon-cloudwatch-observability']:continue
 eks.delete_addon(clusterName=name,addonName=addon)
 eks.get_waiter('addon_deleted').wait(clusterName=name,addonName=addon,WaiterConfig={'Delay':10,'MaxAttempts':60})
# ECR force_delete=false requires explicit deletion of the generated lab images.
ecr=s.client('ecr')
for page in ecr.get_paginator('list_images').paginate(repositoryName=name):
 ids=page.get('imageIds',[])
 if ids:ecr.batch_delete_image(repositoryName=name,imageIds=ids)
tf('foundation','destroy','-var-file=../../.local/foundation.tfvars.json')
(ROOT/'.local/cleanup-command-finished.txt').write_text('Terraform teardown commands completed. Run independent absence verification.\n')
print('TEARDOWN COMMANDS COMPLETE; verify independently.',flush=True)
