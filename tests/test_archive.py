import gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('curate',Path(__file__).resolve().parents[1]/'scripts/curate-archive.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def test_concatenated_envelopes_and_control_messages():
 envelope={'messageType':'DATA_MESSAGE','owner':'synthetic','logGroup':'example','logStream':'s','logEvents':[{'id':'a','timestamp':1,'message':'{"severity":"ERROR"}'}]}
 data=gzip.compress(json.dumps(envelope).encode())+gzip.compress(json.dumps({'messageType':'CONTROL_MESSAGE'}).encode())+gzip.compress(json.dumps(envelope).encode())
 rows=m.decode(data);assert len(rows)==2;assert rows[0]['event_id']=='a';assert rows[0]['message']=='{"severity":"ERROR"}'
