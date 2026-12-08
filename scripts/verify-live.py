#!/usr/bin/env python3
"""Read actual AWS/Kubernetes state. Stores sanitized observations, never expected screenshots."""
import argparse,json,os,subprocess,time
from pathlib import Path
from datetime import datetime,timezone
import boto3
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--stage',required=True);a=p.parse_args()
o=json.loads((ROOT/'.local/outputs.json').read_text());name=o['cluster_name']['value'];region=o['region']['value']
s=boto3.Session(profile_name=os.getenv('AWS_PROFILE','guru'),region_name=region);logs=s.client('logs');checks=[]
def record(k,passed,details):checks.append({'check':k,'passed':bool(passed),'observation':details})
c=s.client('eks').describe_cluster(name=name)['cluster']
types={v for x in c['logging']['clusterLogging'] if x['enabled'] for v in x['types']};record('control-plane-types',types=={'api','audit','authenticator','controllerManager','scheduler'},sorted(types))
nodes=json.loads(subprocess.check_output(['kubectl','get','nodes','-o','json'],text=True))['items']
record('workers-ready',len(nodes)>=2 and all(any(x['type']=='Ready' and x['status']=='True'for x in n['status']['conditions'])for n in nodes),{'nodes':len(nodes)})
for suffix in ['application','dataplane','host','performance']:
 group=f'/aws/containerinsights/{name}/{suffix}'
 events=logs.filter_log_events(logGroupName=group,startTime=int((time.time()-3600)*1000),limit=100).get('events',[])
 record('log-ingestion-'+suffix,len(events)>0,{'records_returned':len(events),'window':'last 60 minutes','scope':group})
# Verify control-plane producer streams independently.
streams=logs.describe_log_streams(logGroupName=f'/aws/eks/{name}/cluster',limit=50)['logStreams']
names=[x['logStreamName'] for x in streams]
observed={
 'api':any(n.startswith('kube-apiserver-') and not n.startswith('kube-apiserver-audit-') for n in names),
 'audit':any(n.startswith('kube-apiserver-audit-') for n in names),
 'authenticator':any(n.startswith('authenticator-') for n in names),
 'controllerManager':any(n.startswith('kube-controller-manager-') for n in names),
 'scheduler':any(n.startswith('kube-scheduler-') for n in names)}
record('control-plane-streams',all(observed.values()),{'stream_names':names,'required_type_streams_present':observed})
for g in o['log_groups']['value']:
 d=next(x for x in logs.describe_log_groups(logGroupNamePrefix=g)['logGroups']if x['logGroupName']==g)
 record('retention-encryption-'+g.split('/')[-1],d.get('retentionInDays')==7 and bool(d.get('kmsKeyId')),{'retention_days':d.get('retentionInDays'),'customer_managed_key_configured':bool(d.get('kmsKeyId'))})
report={'executed_at_utc':datetime.now(timezone.utc).isoformat(),'environment':'authorized guru sandbox, us-east-1, EKS 1.35','stage':a.stage,'checks':checks}
(ROOT/'evidence'/('live-'+a.stage+'.json')).write_text(json.dumps(report,indent=2)+'\n')
for x in checks:print(('PASS' if x['passed'] else 'NOT YET')+' '+x['check'])
