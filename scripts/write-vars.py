#!/usr/bin/env python3
import ipaddress,json,sys
from pathlib import Path
network=ipaddress.ip_network(sys.argv[1]);assert network.version==4 and network.prefixlen==32
p=Path('.local');p.mkdir(mode=0o700,exist_ok=True)
f=p/'foundation.tfvars.json'
if f.exists():raise SystemExit('Inputs already exist; edit them deliberately instead of overwriting a previous lab configuration.')
f.write_text(json.dumps({'operator_cidr':str(network),'name':'eks-observability-lab','enable_amp':False,'enable_ssm_node_lab':False},indent=2)+'\n')
print('Wrote .local/foundation.tfvars.json. Review before plan/apply.')
