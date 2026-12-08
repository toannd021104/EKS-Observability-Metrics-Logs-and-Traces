#!/usr/bin/env python3
"""Create an ephemeral console sign-in URL locally; never print credentials or token URLs."""
import boto3,json,os,requests
from pathlib import Path
from urllib.parse import urlencode
s=boto3.Session(profile_name=os.getenv('AWS_PROFILE','guru'),region_name=os.getenv('AWS_REGION','us-east-1'))
policy={'Version':'2012-10-17','Statement':[{'Effect':'Allow','Resource':'*','Action':['cloudwatch:Describe*','cloudwatch:Get*','cloudwatch:List*','logs:Describe*','logs:Get*','logs:List*','logs:StartQuery','logs:StopQuery','logs:FilterLogEvents','eks:Describe*','eks:List*','xray:Get*','xray:BatchGet*','xray:List*','tag:Get*','oam:List*','oam:Get*'] }]}
c=s.client('sts').get_federation_token(Name='ObservabilityCapture',DurationSeconds=3600,Policy=json.dumps(policy))['Credentials']
session={'sessionId':c['AccessKeyId'],'sessionKey':c['SecretAccessKey'],'sessionToken':c['SessionToken']}
r=requests.get('https://signin.aws.amazon.com/federation',params={'Action':'getSigninToken','Session':json.dumps(session)},timeout=30)
if r.status_code!=200:raise SystemExit('Console federation returned HTTP '+str(r.status_code)+'; sensitive URL suppressed.')
token=r.json()['SigninToken']
url='https://signin.aws.amazon.com/federation?'+urlencode({'Action':'login','Issuer':'workshop-local','Destination':'https://us-east-1.console.aws.amazon.com/cloudwatch/home?region=us-east-1','SigninToken':token})
p=Path('.local/console-url.txt');p.write_text(url);p.chmod(0o600)
print('Ephemeral sign-in URL saved locally. Do not publish this file or browser storage.')
