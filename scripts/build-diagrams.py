#!/usr/bin/env python3
"""Render SVG and editable draw.io with identical nested geometry and explicit ports."""
from pathlib import Path
import base64,json,html,xml.etree.ElementTree as ET
from PIL import ImageFont
ROOT=Path(__file__).resolve().parents[1]
FONT='/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf'
def generate(name,d):
 w,h=d['size'];svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><defs><marker id="arrow" markerWidth="9" markerHeight="9" refX="8" refY="4" orient="auto-start-reverse"><path d="M0 0 L8 4 L0 8" fill="none" stroke="context-stroke" stroke-width="1.5"/></marker></defs>']
 mx=ET.Element('mxfile',host='app.diagrams.net');di=ET.SubElement(mx,'diagram',name=name);mo=ET.SubElement(di,'mxGraphModel',pageWidth=str(w),pageHeight=str(h));root=ET.SubElement(mo,'root');ET.SubElement(root,'mxCell',id='0');ET.SubElement(root,'mxCell',id='1',parent='0')
 groups={g['id']:g for g in d['groups']};nodes={n['id']:n for n in d['nodes']}
 def cell(i,value,x,y,ww,hh,style,parent='1'):
  if parent!='1':px,py,*_=groups[parent]['box'];x-=px;y-=py
  c=ET.SubElement(root,'mxCell',id=i,value=value,vertex='1',parent=parent,style=style);ET.SubElement(c,'mxGeometry',x=str(x),y=str(y),width=str(ww),height=str(hh),attrib={'as':'geometry'});return c
 def label(i,text,x,y,size=18,parent='1'):
  lines=text.split('\n');font=ImageFont.truetype(FONT,size);ww=max(font.getlength(t) for t in lines)+16;hh=len(lines)*(size+4)+6
  svg.append(f'<rect x="{x-ww/2}" y="{y-size}" width="{ww}" height="{hh}" fill="white"/>')
  for j,line in enumerate(lines):svg.append(f'<text x="{x}" y="{y+j*(size+4)}" text-anchor="middle" font-family="Arial,sans-serif" font-size="{size}" fill="#172b4d">{html.escape(line)}</text>')
  cell(i,text,x-ww/2,y-size,ww,hh,f'text;whiteSpace=wrap;html=0;align=center;verticalAlign=middle;strokeColor=none;fillColor=#ffffff;labelBackgroundColor=#ffffff;fontSize={size};',parent)
 def icon(i,file,x,y,size,parent='1'):
  uri='data:image/svg+xml;base64,'+base64.b64encode((ROOT/'architecture/icons'/file).read_bytes()).decode();svg.append(f'<image x="{x}" y="{y}" width="{size}" height="{size}" preserveAspectRatio="xMidYMid meet" href="{uri}"/>');cell(i,'',x,y,size,size,'shape=image;imageAspect=1;image='+uri+';',parent)
 for g in d['groups']:
  x,y,gw,gh=g['box'];p=g.get('parent','1');color=g.get('color','#64748b');dash=g.get('dashed',False)
  if p!='1':
   px,py,pw,ph=groups[p]['box'];assert x>=px and y>=py and x+gw<=px+pw and y+gh<=py+ph,(name,g['id'],'outside parent')
  svg.append(f'<rect x="{x}" y="{y}" width="{gw}" height="{gh}" fill="none" stroke="{color}" stroke-width="2"'+(' stroke-dasharray="9 6"' if dash else '')+'/>');cell(g['id'],'',x,y,gw,gh,f'fillColor=none;strokeColor={color};dashed={int(dash)};container=1;collapsible=0;',p)
  if g.get('icon'):icon(g['id']+'-icon',g['icon'],x+5,y+5,32,g['id'])
  label(g['id']+'-title',g['label'],x+gw/2,y+25,19,g['id'])
 for n in d['nodes']:
  x,y=n['at'];p=n.get('parent','1')
  if p!='1':
   gx,gy,gw,gh=groups[p]['box'];assert gx<=x-30 and x+30<=gx+gw and gy<=y-30 and y+85<=gy+gh,(name,n['id'],'outside parent')
  if n.get('kind')=='pod':
   a=p
   while a!='1' and groups[a].get('kind')!='node':a=groups[a].get('parent','1')
   assert a!='1',(name,n['id'],'pod has no worker node')
 def endpoint(n,port):
  x,y=n['at'];dx,dy={'n':(0,-38),'e':(38,0),'s':(0,38),'w':(-38,0)}[port];return [x+dx,y+dy]
 for j,e in enumerate(d['edges']):
  a,b=e['from'],e['to'];fp,tp=e.get('fromPort','e'),e.get('toPort','w');pts=[endpoint(nodes[a],fp)]+e.get('via',[])+[endpoint(nodes[b],tp)]
  assert all(x==xx or y==yy for (x,y),(xx,yy) in zip(pts,pts[1:])),(name,j,'nonorthogonal',pts)
  color=e.get('color','#2563a6');dashed=e.get('dashed',False);arrow=e.get('arrow',True)
  path='M'+' L'.join(f'{x} {y}' for x,y in pts);svg.append(f'<path data-edge="{j}" d="{path}" fill="none" stroke="{color}" stroke-width="2"'+(' stroke-dasharray="7 5"' if dashed else '')+(' marker-end="url(#arrow)"' if arrow else '')+'/>')
  ports={'n':(.5,0),'e':(1,.5),'s':(.5,1),'w':(0,.5)};sx,sy=ports[fp];tx,ty=ports[tp]
  c=ET.SubElement(root,'mxCell',id='edge'+str(j),value='',edge='1',parent='1',source=a,target=b,style=f'edgeStyle=none;rounded=0;endArrow={"open" if arrow else "none"};strokeColor={color};dashed={int(dashed)};exitX={sx};exitY={sy};exitPerimeter=0;entryX={tx};entryY={ty};entryPerimeter=0;sourcePerimeterSpacing=8;targetPerimeterSpacing=8;')
  ge=ET.SubElement(c,'mxGeometry',relative='1',attrib={'as':'geometry'});ps=ET.SubElement(ge,'Array',attrib={'as':'points'})
  for x,y in pts[1:-1]:ET.SubElement(ps,'mxPoint',x=str(x),y=str(y))
 for n in d['nodes']:
  x,y=n['at'];p=n.get('parent','1');icon(n['id'],n.get('icon','pod.svg'),x-30,y-30,60,p);label(n['id']+'-label',n['label'],x,y+53,18,p)
 for j,e in enumerate(d['edges']):
  if e.get('label'):label('edge-label'+str(j),e['label'],*e['labelAt'],16)
 for j,n in enumerate(d.get('notes',[])):label('note'+str(j),n['text'],*n['at'],17)
 frame=d['groups'][0]['box'];assert abs((frame[2]/frame[3])/1.618-1)<=.01
 svg.append('</svg>');(ROOT/'workshop/static/images'/f'{name}.svg').write_text(''.join(svg));(ROOT/'architecture'/f'{name}.drawio').write_text(ET.tostring(mx,encoding='unicode'))
for name,d in json.loads((ROOT/'architecture/diagrams.json').read_text()).items():generate(name,d)
print('8 diagrams rendered: nested parents, orthogonal ports and frame ratios validated.')
