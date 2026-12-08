#!/usr/bin/env python3
"""Render actual sanitized execution records. These are labeled records, never console screenshots."""
import json,textwrap
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def render(title,headers,rows,out,widths):
 font=ImageFont.truetype(FONT,19);small=ImageFont.truetype(FONT,15);heading=ImageFont.truetype(FONT,27);w=sum(widths)+60;y=150;layout=[]
 for row in rows:
  cells=[textwrap.wrap(str(t),max(8,int(widths[i]/10)))or['']for i,t in enumerate(row)];h=max(len(x)for x in cells)*27+24;layout.append((y,h,cells));y+=h
 im=Image.new('RGB',(w,y+65),'white');d=ImageDraw.Draw(im);d.text((30,25),title,font=heading,fill='#16324f');d.text((30,73),'RECORDED LIVE EXECUTION • 2026-12-06 • Not an AWS Console screenshot',font=small,fill='#52657a')
 d.rectangle((25,110,w-25,148),fill='#e6edf5');x=30
 for i,h in enumerate(headers):d.text((x,117),h,font=small,fill='#16324f');x+=widths[i]
 for idx,(yy,h,cells) in enumerate(layout):
  if idx%2==0:d.rectangle((25,yy,w-25,yy+h),fill='#f4f7fa')
  x=30
  for i,lines in enumerate(cells):
   for j,line in enumerate(lines):d.text((x,yy+10+j*27),line,font=font,fill='#182b42')
   x+=widths[i]
 d.text((30,y+24),'Source: sanitized API observations in evidence/. Architecture and expected outcomes are separate.',font=small,fill='#52657a');p=ROOT/out;p.parent.mkdir(parents=True,exist_ok=True);im.save(p)
q=json.loads((ROOT/'evidence/log-correlation-live.json').read_text());rows=[[r.get('@timestamp',''),r.get('data.service',''),r.get('data.severity',''),r.get('data.trace_id','')]for r in q['records']]
render('Logs Insights: one failed request across two services',['UTC timestamp','Service','Severity','Trace ID'],rows,'workshop/content/5-query/1-live-queries/log-correlation-record.png',[300,200,120,430])
a=json.loads((ROOT/'evidence/archive-athena-live.json').read_text());rows=[[v.get('VarCharValue','')for v in x['Data']]for x in a['rows'][1:]]
render('Athena: error records decoded from a delivered archive object',['Source account','Service','Distinct events'],rows,'workshop/content/5-query/2-archive/athena-record.png',[440,300,260])
p=json.loads((ROOT/'evidence/pod-faults-live.json').read_text());rows=[[x['pod'],x['reason'],x['last_reason'],str(x['last_exit_code']),str(x['restarts'])]for x in p['containers']]
render('Kubernetes: actual termination observations',['Pod','Current reason','Last reason','Exit code','Restarts'],rows,'workshop/content/6-alerting/2-faults/pod-fault-record.png',[150,260,260,130,130])
n=json.loads((ROOT/'evidence/node-fault-live.json').read_text());rows=[];last=None
for x in n['observations']:
 states=','.join(sorted({v['metric'].get('alertstate','')for v in x.get('alert_samples',[])}))or'none observed'
 state=(x['ready'],states)
 if state!=last:rows.append([x['time'],x['ready'],x['reason'],states]);last=state
render('Node heartbeat fault: observed transition and recovery',['UTC observation','Ready','Reason','Prometheus rule state'],rows,'workshop/content/6-alerting/2-faults/node-fault-record.png',[420,100,270,260])
print('Rendered four actual execution records with explicit provenance labels.')
