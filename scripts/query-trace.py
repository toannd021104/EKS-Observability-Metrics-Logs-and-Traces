#!/usr/bin/env python3
import json,re,sys,os,time
import boto3
trace=sys.argv[1]
if re.fullmatch('[0-9a-f]{32}',trace):trace='1-'+trace[:8]+'-'+trace[8:]
if not re.fullmatch('1-[0-9a-f]{8}-[0-9a-f]{24}',trace):raise SystemExit('Supply a 32-hex W3C trace ID or X-Ray trace ID.')
c=boto3.Session(profile_name=os.getenv('AWS_PROFILE','guru'),region_name=os.getenv('AWS_REGION','us-east-1')).client('xray')
for i in range(12):
 r=c.batch_get_traces(TraceIds=[trace]);r.pop('ResponseMetadata',None)
 if r.get('Traces'):print(json.dumps(r,indent=2));break
 time.sleep(5)
else:raise SystemExit('No trace returned within 60 seconds. Inspect sampling, collector export and Region.')
