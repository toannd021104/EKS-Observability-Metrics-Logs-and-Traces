#!/usr/bin/env python3
"""Independently inspect the exact resource IDs recorded before workshop teardown."""
import json,os
from pathlib import Path
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
import boto3
ROOT=Path(__file__).resolve().parents[1]
if not (ROOT/'.local/cleanup-command-finished.txt').exists():raise SystemExit('Teardown has not completed; no cleanup success can be recorded yet.')
snap=json.loads((ROOT/'.local/created-resource-states.json').read_text());s=boto3.Session(profile_name=os.getenv('AWS_PROFILE','guru'),region_name='us-east-1')
expected=json.loads((ROOT/'.local/identity.json').read_text())['Account']
if s.client('sts').get_caller_identity()['Account']!=expected:raise SystemExit('Cannot verify cleanup in a different AWS account.')
clients={n:s.client(n)for n in ['eks','ec2','logs','ecr','iam','kms','s3','firehose','lambda','sns','cloudwatch','athena','codebuild','glue','events','autoscaling']}

def attrs(kind,module=None):
 vals=[]
 for m,d in snap.items():
  if module and m!=module:continue
  for r in d.get('resources',[]):
   if r['type']==kind:vals.extend(i['attributes']for i in r['instances'])
 return vals

def absent(fn,allowed=('ResourceNotFoundException','ResourceNotFound','NoSuchEntity','RepositoryNotFoundException','EntityNotFoundException','404','NotFound')):
 try:fn();return False,'Resource still returned'
 except Exception as e:
  code=getattr(e,'response',{}).get('Error',{}).get('Code',type(e).__name__)
  return (code in allowed),code
jobs=[]
def add(name,fn):jobs.append((name,fn))
name='eks-observability-lab'
outputs=json.loads((ROOT/'.local/outputs.json').read_text())
def asg():
 r=clients['autoscaling'].describe_auto_scaling_groups(AutoScalingGroupNames=[outputs['asg_name']['value']])['AutoScalingGroups'];return not r,'Owned node ASG not returned'
add('Owned node ASG absent',asg)
add('EKS cluster absent',lambda:absent(lambda:clients['eks'].describe_cluster(name=name)))
vpc=attrs('aws_vpc')[0]['id'];add('VPC absent',lambda:absent(lambda:clients['ec2'].describe_vpcs(VpcIds=[vpc]),('InvalidVpcID.NotFound',)))
for d in attrs('aws_nat_gateway'):
 def nat(d=d):
  r=clients['ec2'].describe_nat_gateways(NatGatewayIds=[d['id']])['NatGateways'];return not r or all(x['State']=='deleted'for x in r),'Deleted state or no gateway'
 add('NAT no longer active',nat)
for d in attrs('aws_eip'):add('Elastic IP released',lambda d=d:absent(lambda:clients['ec2'].describe_addresses(AllocationIds=[d['id']]),('InvalidAllocationID.NotFound',)))
for d in attrs('aws_launch_template'):add('Launch template absent',lambda d=d:absent(lambda:clients['ec2'].describe_launch_templates(LaunchTemplateIds=[d['id']]),('InvalidLaunchTemplateId.NotFound',)))
children=json.loads((ROOT/'.local/child-resource-ids.json').read_text())
for index,d in enumerate(children,1):
 def instance(d=d):
  r=clients['ec2'].describe_instances(InstanceIds=[d['instance_id']])['Reservations'];states=[i['State']['Name']for p in r for i in p['Instances']];return all(v=='terminated'for v in states),states
 add('Worker '+str(index)+' terminated',instance)
 for v in d['volume_ids']:add('Worker '+str(index)+' root EBS absent',lambda v=v:absent(lambda:clients['ec2'].describe_volumes(VolumeIds=[v]),('InvalidVolume.NotFound',)))
for i,d in enumerate(attrs('aws_cloudwatch_log_group'),1):
 def group(d=d):
  r=clients['logs'].describe_log_groups(logGroupNamePrefix=d['name'])['logGroups'];return not any(v['logGroupName']==d['name']for v in r),'Exact workshop group not returned'
 add('Owned log group '+str(i)+' absent',group)
for d in attrs('aws_s3_bucket'):add('Owned S3 bucket absent',lambda d=d:absent(lambda:clients['s3'].head_bucket(Bucket=d['id'])))
add('ECR repository absent',lambda:absent(lambda:clients['ecr'].describe_repositories(repositoryNames=[name])))
add('Firehose absent',lambda:absent(lambda:clients['firehose'].describe_delivery_stream(DeliveryStreamName=name+'-archive')))
add('Alarm Lambda absent',lambda:absent(lambda:clients['lambda'].get_function(FunctionName=name+'-alarm-handler')))
add('EventBridge rule absent',lambda:absent(lambda:clients['events'].describe_rule(Name=name+'-alarm-state')))
add('Glue database absent',lambda:absent(lambda:clients['glue'].get_database(Name=name.replace('-','_')+'_archive')))

def workgroup():
 try:clients['athena'].get_work_group(WorkGroup=name);return False,'Workgroup returned'
 except Exception as e:
  msg=getattr(e,'response',{}).get('Error',{}).get('Message','');code=getattr(e,'response',{}).get('Error',{}).get('Code','')
  return code=='InvalidRequestException'and ('not found'in msg.lower()or'does not exist'in msg.lower()),code
add('Athena workgroup absent',workgroup)
def build():
 r=clients['codebuild'].batch_get_projects(names=[name]);return not r['projects'],'No owned project returned'
add('CodeBuild project absent',build)
def alarms():
 r=clients['cloudwatch'].describe_alarms(AlarmNamePrefix=name);return not r['MetricAlarms']and not r.get('CompositeAlarms'),'No workshop-prefix alarms returned'
add('Workshop alarms absent',alarms)
for i,d in enumerate(attrs('aws_iam_role'),1):add('Owned IAM role '+str(i)+' absent',lambda d=d:absent(lambda:clients['iam'].get_role(RoleName=d['name'])))
for d in attrs('aws_sns_topic'):add('SNS topic absent',lambda d=d:absent(lambda:clients['sns'].get_topic_attributes(TopicArn=d['arn']),('NotFound','NotFoundException')))
for d in attrs('aws_iam_openid_connect_provider'):add('Owned IAM OIDC provider absent',lambda d=d:absent(lambda:clients['iam'].get_open_id_connect_provider(OpenIDConnectProviderArn=d['arn'])))
for d in attrs('aws_kms_key'):
 def key(d=d):
  r=clients['kms'].describe_key(KeyId=d['id'])['KeyMetadata'];return r['KeyState']=='PendingDeletion',{'state':r['KeyState'],'deletion_date':r.get('DeletionDate').isoformat()if r.get('DeletionDate')else None}
 add('Log KMS key scheduled for deletion',key)
def execute(item):
 name,fn=item
 try:ok,obs=fn();return {'check':name,'passed':bool(ok),'observation':obs}
 except Exception as e:return {'check':name,'passed':False,'observation':type(e).__name__}
with ThreadPoolExecutor(max_workers=8)as ex:checks=list(ex.map(execute,jobs))
states={}
for module in snap:
 p=ROOT/'labs'/module/'terraform.tfstate';states[module]=not json.loads(p.read_text()).get('resources',[])if p.exists()else True
checks.append({'check':'All four Terraform states empty','passed':all(states.values()),'observation':states})
report={'verified_at_utc':datetime.now(timezone.utc).isoformat(),'scope':'Only recorded workshop resources, not the whole account','checks':checks,'passed':all(x['passed']for x in checks),'retained':['Log KMS key pending seven-day deletion, not immediate key erasure','AWS-managed service-linked roles and service-managed metric/trace history may remain'],'not_created':['AMP workspace creation denied by sandbox; OAM/Organizations extensions not deployed']}
(ROOT/'evidence/cleanup.json').write_text(json.dumps(report,indent=2)+'\n');print('Cleanup checks:',sum(x['passed']for x in checks),'/',len(checks))
for x in checks:
 if not x['passed']:print('FAILED',x)
if not report['passed']:raise SystemExit('Cleanup verification incomplete; inspect exact observations.')
