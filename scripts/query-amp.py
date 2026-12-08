#!/usr/bin/env python3
"""Read-only AMP query through a short-lived TokenRequest and workspace role."""
import json,subprocess,sys,os
from pathlib import Path
import boto3,requests
from botocore.awsrequest import AWSRequest
from botocore.auth import SigV4Auth
from botocore.credentials import Credentials
o=json.loads(Path('.local/outputs.json').read_text());get=lambda k:o[k]['value']
token=subprocess.check_output(['kubectl','create','token','prometheus','-n','observability','--audience=sts.amazonaws.com','--duration=10m'],text=True).strip()
s=boto3.Session(profile_name=os.getenv('AWS_PROFILE','guru'),region_name=get('region'))
c=s.client('sts').assume_role_with_web_identity(RoleArn=get('roles')['prometheus'],RoleSessionName='workshop-query',WebIdentityToken=token,DurationSeconds=900)['Credentials']
u=get('amp_endpoint')+'api/v1/query'
r=AWSRequest(method='GET',url=u,params={'query':sys.argv[1]});SigV4Auth(Credentials(c['AccessKeyId'],c['SecretAccessKey'],c['SessionToken']),'aps',get('region')).add_auth(r)
p=r.prepare();res=requests.get(p.url,headers=dict(p.headers),timeout=30);res.raise_for_status();print(json.dumps(res.json(),indent=2))
