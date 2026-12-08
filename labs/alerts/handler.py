"""Observe alarm transitions. This function deliberately has no EKS/EC2 mutation permission."""
import json

def handler(event, context):
    detail=event.get('detail',{})
    record={'alarm':detail.get('alarmName'),'state':detail.get('state',{}).get('value'),'event_id':event.get('id'),'action':'record-only'}
    print(json.dumps(record))
    return record
