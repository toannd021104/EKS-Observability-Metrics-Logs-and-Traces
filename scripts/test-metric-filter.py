#!/usr/bin/env python3
import json,os
from pathlib import Path
import boto3
root=Path(__file__).resolve().parents[1]
p=json.loads((root/'labs/alerts/main.tf.json').read_text())['resource']['aws_cloudwatch_log_metric_filter']['ca']['pattern']
c=boto3.Session(profile_name=os.getenv('AWS_PROFILE','guru'),region_name=os.getenv('AWS_REGION','us-east-1')).client('logs')
results=[]
for i,t in enumerate(json.loads((root/'labs/alerts/test-events.json').read_text()),1):
 r=c.test_metric_filter(filterPattern=p,logEventMessages=t['logEventMessages']);actual=len(r.get('matches',[]));assert actual==t['expectedMatches'],(i,actual)
 results.append({'case':i,'expected':t['expectedMatches'],'matches':actual,'data':'synthetic'})
(root/'evidence/metric-filter-tests.json').write_text(json.dumps(results,indent=2)+'\n');print('Five synthetic AWS TestMetricFilter cases passed. No live autoscaler claim follows.')
