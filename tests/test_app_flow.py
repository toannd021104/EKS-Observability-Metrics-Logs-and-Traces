"""Exercise the actual two-process business path, propagation and failure recovery locally."""
import json,os,subprocess,socket,time
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parents[1]
def port():
 s=socket.socket();s.bind(('127.0.0.1',0));p=s.getsockname()[1];s.close();return p

def test_two_hop_and_recovery(tmp_path):
 ports=[port(),port()];processes=[]
 try:
  for name,p in zip(['inventory','orders-api'],ports):
   env=dict(os.environ,SERVICE_NAME=name,PORT=str(p),EXPORT_TRACES='false',INVENTORY_URL='http://127.0.0.1:'+str(ports[0]))
   log=(tmp_path/(name+'.log')).open('w');processes.append(subprocess.Popen([str(ROOT/'.local/venv/bin/python'),str(ROOT/'labs/app/app.py')],env=env,stdout=log,stderr=log))
  for p in ports:
   for _ in range(80):
    try:
     if requests.get(f'http://127.0.0.1:{p}/healthz',timeout=1).status_code==200:break
    except requests.RequestException:pass
    time.sleep(.1)
   else:raise AssertionError('App did not become ready')
  url=f'http://127.0.0.1:{ports[1]}'
  good=requests.post(url+'/orders',timeout=10);assert good.status_code==200
  body=good.json();assert body['inventory']['reserved'];assert body['trace_id']==body['inventory']['trace_id'];assert len(body['trace_id'])==32
  bad=requests.post(url+'/orders?fail=1',timeout=10);assert bad.status_code==500
  recovered=requests.post(url+'/orders',timeout=10);assert recovered.status_code==200
  metrics=requests.get(url+'/metrics',timeout=5).text
  assert 'status="500"' in metrics and 'orders_http_duration_seconds_bucket' in metrics
  inv=(tmp_path/'inventory.log').read_text();api=(tmp_path/'orders-api.log').read_text()
  assert body['trace_id'] in inv and body['trace_id'] in api
 finally:
  for p in processes:p.terminate()
  for p in processes:p.wait(timeout=5)
