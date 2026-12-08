"""Watch new Kubernetes core/v1 Events; stdout is collected by the sole Fluent Bit DS."""
import json,os,time
from pathlib import Path
import requests
BASE='https://kubernetes.default.svc'
SA=Path('/var/run/secrets/kubernetes.io/serviceaccount')
rv=''
while True:
    try:
        headers={'Authorization':'Bearer '+(SA/'token').read_text()}
        if not rv:
            r=requests.get(BASE+'/api/v1/events',headers=headers,verify=str(SA/'ca.crt'),timeout=30);r.raise_for_status()
            rv=r.json()['metadata']['resourceVersion']
        with requests.get(BASE+'/api/v1/events',headers=headers,verify=str(SA/'ca.crt'),params={'watch':'true','resourceVersion':rv,'timeoutSeconds':30},stream=True,timeout=40) as r:
            r.raise_for_status()
            for line in r.iter_lines():
                if not line:continue
                item=json.loads(line);ev=item.get('object',{})
                if item.get('type')=='ERROR':
                    if ev.get('code')==410:rv=''
                    break
                rv=ev.get('metadata',{}).get('resourceVersion',rv)
                obj=ev.get('involvedObject',{})
                print(json.dumps({'source':'kubernetes-event','severity':'WARN' if ev.get('type')=='Warning' else 'INFO','reason':ev.get('reason'),'message':ev.get('message'),'namespace':ev.get('metadata',{}).get('namespace'),'object_kind':obj.get('kind'),'object_name':obj.get('name'),'event_count':ev.get('count',1)}),flush=True)
    except Exception as exc:
        print(json.dumps({'source':'event-watcher','severity':'ERROR','message':type(exc).__name__}),flush=True);time.sleep(5)
