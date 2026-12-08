#!/usr/bin/env python3
"""Optional, explicitly selected workshop-node fault with systemd scheduled recovery."""
import argparse,json,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--node',required=True);p.add_argument('--execute',action='store_true');a=p.parse_args()
def data(*args):return json.loads(subprocess.check_output(args,text=True))
nodes=data('kubectl','get','nodes','-o','json')['items']
ready=[n for n in nodes if any(c['type']=='Ready' and c['status']=='True' for c in n['status']['conditions'])]
if len(ready)<2:sys.exit('At least two Ready nodes are required.')
n=next(n for n in ready if n['metadata']['name']==a.node)
if n['metadata']['labels'].get('workshop')!='eks-observability':sys.exit('Not a workshop node.')
instance=n['spec']['providerID'].split('/')[-1]
d=data('aws','ec2','describe-instances','--instance-ids',instance,'--output','json')['Reservations'][0]['Instances'][0]
if {t['Key']:t['Value'] for t in d.get('Tags',[])}.get('Workshop')!='eks-observability':sys.exit('Missing instance ownership tag.')
ssm=data('aws','ssm','describe-instance-information','--filters','Key=InstanceIds,Values='+instance,'--output','json')['InstanceInformationList']
if not ssm or ssm[0]['PingStatus']!='Online':sys.exit('SSM must be online before stopping kubelet.')
commands=['set -eu','systemctl is-active kubelet','systemd-run --unit=obs-kubelet-recovery --on-active=180s /usr/bin/systemctl start kubelet','systemctl is-active obs-kubelet-recovery.timer','systemctl stop kubelet']
print('Target',a.node,instance,'recovery after 180 seconds; no EC2 stop or drain.')
if not a.execute:print('Dry-run. Add --execute only after reading the node fault lesson.');sys.exit(0)
r=data('aws','ssm','send-command','--instance-ids',instance,'--document-name','AWS-RunShellScript','--parameters',json.dumps({'commands':commands}),'--output','json')
Path('.local/node-fault-command.json').write_text(json.dumps(r,indent=2))
print('SSM command:',r['Command']['CommandId'],'Verify timer success and node recovery; use SSM to start kubelet if necessary.')
