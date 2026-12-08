#!/usr/bin/env python3
"""Decode preserved CloudWatch subscription envelopes into newline-delimited Athena rows."""
import argparse,gzip,json,hashlib
from pathlib import Path

def decode(data):
    # Firehose concatenates incoming gzip members. gzip.decompress handles all members.
    raw=gzip.decompress(data).decode('utf-8')
    decoder=json.JSONDecoder();pos=0;rows=[]
    while pos<len(raw):
        while pos<len(raw) and raw[pos].isspace():pos+=1
        if pos==len(raw):break
        envelope,end=decoder.raw_decode(raw,pos);pos=end
        if envelope.get('messageType')!='DATA_MESSAGE':continue
        for ev in envelope.get('logEvents',[]):
            rows.append({'event_id':ev['id'],'event_timestamp':ev['timestamp'],'source_account':envelope['owner'],'log_group':envelope['logGroup'],'log_stream':envelope['logStream'],'message':ev['message']})
    return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args()
 rows=decode(Path(a.input).read_bytes());Path(a.output).write_text(''.join(json.dumps(r)+'\n' for r in rows));print('Decoded records:',len(rows),'Duplicates may exist; use event_id for deduplication.')
