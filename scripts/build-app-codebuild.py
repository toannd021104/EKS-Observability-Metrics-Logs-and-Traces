#!/usr/bin/env python3
"""Optional isolated AWS build when no local Docker daemon is available."""
import boto3,os,json,io,zipfile,hashlib,time,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
s=boto3.Session(profile_name=os.getenv('AWS_PROFILE','guru'),region_name=os.getenv('AWS_REGION','us-east-1'))
o=json.loads((ROOT/'.local/build-outputs.json').read_text());get=lambda k:o[k]['value']
repository=get('project');ecr=s.client('ecr');repo=ecr.describe_repositories(repositoryNames=[repository])['repositories'][0]['repositoryUri']
b=io.BytesIO()
with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
 for f in sorted((ROOT/'labs/app').iterdir()):
  if f.name in ['app.py','event-watcher.py','requirements.txt','Dockerfile']:z.write(f,f.name)
payload=b.getvalue();tag='source-'+hashlib.sha256(payload).hexdigest()[:16]
try:
 detail=ecr.describe_images(repositoryName=repository,imageIds=[{'imageTag':tag}])['imageDetails'][0]
 print('Reusing already-built source-tagged image.')
except ecr.exceptions.ImageNotFoundException:
 s.client('s3').put_object(Bucket=get('bucket'),Key='source.zip',Body=payload,ServerSideEncryption='AES256')
 cb=s.client('codebuild');build=cb.start_build(projectName=get('project'),environmentVariablesOverride=[{'name':'IMAGE_TAG','value':tag,'type':'PLAINTEXT'}])['build']
 (ROOT/'.local/codebuild-id.txt').write_text(build['id']+'\n')
 last=''
 for _ in range(180):
  status=cb.batch_get_builds(ids=[build['id']])['builds'][0]
  phase=status['currentPhase']
  if phase!=last:print('Build phase:',phase,flush=True);last=phase
  if status['buildStatus']!='IN_PROGRESS':break
  time.sleep(5)
 else:raise SystemExit('Build exceeded 15 minute polling window; inspect recorded build ID before retrying.')
 (ROOT/'.local/codebuild-result.json').write_text(json.dumps(status,default=str,indent=2))
 if status['buildStatus']!='SUCCEEDED':raise SystemExit('Build '+status['buildStatus']+'. Inspect CodeBuild log before retrying.')
 detail=ecr.describe_images(repositoryName=repository,imageIds=[{'imageTag':tag}])['imageDetails'][0]
(ROOT/'.local/image.txt').write_text(repo+'@'+detail['imageDigest']+'\n')
print('Immutable image digest recorded locally.')
if (ROOT/'.local/outputs.json').exists():subprocess.run([sys.executable,str(ROOT/'scripts/render.py')],check=True,cwd=ROOT)
