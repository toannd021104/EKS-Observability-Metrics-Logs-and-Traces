#!/usr/bin/env python3
"""Check hierarchy, geometry parity, edge ports and icon collisions in published diagrams."""
from pathlib import Path
import json,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[1];D=json.loads((R/'architecture/diagrams.json').read_text());results=[]
ports={'n':(0,-38),'e':(38,0),'s':(0,38),'w':(-38,0)}
for name,d in D.items():
 cells={c.attrib['id']:c for c in ET.parse(R/'architecture'/f'{name}.drawio').findall('.//mxCell')};groups={g['id']:g for g in d['groups']};nodes={n['id']:n for n in d['nodes']}
 def absolute(id):
  c=cells[id];g=c.find('mxGeometry');x,y=float(g.get('x','0')),float(g.get('y','0'));p=c.get('parent')
  if p not in ['0','1',None]:px,py=absolute(p);x+=px;y+=py
  return x,y
 for g in d['groups']:
  assert absolute(g['id'])==tuple(g['box'][:2]);assert cells[g['id']].get('parent')==g['parent']
 for n in d['nodes']:
  assert absolute(n['id'])==(n['at'][0]-30,n['at'][1]-30);assert cells[n['id']].get('parent')==n['parent']
 for j,e in enumerate(d['edges']):
  c=cells['edge'+str(j)];assert c.get('source')==e['from'] and c.get('target')==e['to']
  def pt(id,p):x,y=nodes[id]['at'];dx,dy=ports[p];return [x+dx,y+dy]
  pts=[pt(e['from'],e['fromPort'])]+e['via']+[pt(e['to'],e['toPort'])]
  for (a,b),(c,f) in zip(pts,pts[1:]):
   assert a==c or b==f
   for n in d['nodes']:
    if n['id'] in [e['from'],e['to']]:continue
    x,y=n['at'];hit=(a==c and x-32<a<x+32 and max(min(b,f),y-32)<min(max(b,f),y+32)) or (b==f and y-32<b<y+32 and max(min(a,c),x-32)<min(max(a,c),x+32))
    assert not hit,(name,j,'intersects',n['id'])
 svg=ET.parse(R/'workshop/static/images'/f'{name}.svg');assert tuple(map(float,svg.getroot().get('viewBox').split()))==(0,0,*d['size'])
 for p in svg.findall('.//{http://www.w3.org/2000/svg}path'):
  if 'data-edge' not in p.attrib:continue
  e=d['edges'][int(p.attrib['data-edge'])];pts=[pt(e['from'],e['fromPort'])]+e['via']+[pt(e['to'],e['toPort'])]
  assert p.get('d')=='M'+' L'.join(f'{x} {y}' for x,y in pts)
 ratio=d['groups'][0]['box'][2]/d['groups'][0]['box'][3];assert abs(ratio/1.618-1)<=.01
 results.append({'diagram':name,'nodes':len(nodes),'edges':len(d['edges']),'outer_frame_ratio':ratio,'nested_geometry_parity':True,'orthogonal_routes':True,'unrelated_icon_collisions':0})
(R/'evidence/diagram-review.json').write_text(json.dumps({'checks':results,'scope':'Static architecture review; no new cloud deployment.'},indent=2)+'\n');print(f'{len(results)}/8 diagrams passed geometry, references and collision checks.')
