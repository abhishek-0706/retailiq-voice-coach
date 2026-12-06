"""Deploy a tested prototype to a dedicated Google Cloud project.
Only --apply changes resources or billing. Secrets are passed through stdin.
"""
import argparse,json,os,re,shutil,subprocess,sys,time
from pathlib import Path
from dotenv import dotenv_values
ROOT=Path(__file__).resolve().parent.parent


def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--project",required=True);p.add_argument("--billing-account",required=True)
 p.add_argument("--region",default="asia-south1");p.add_argument("--gcloud",default=shutil.which("gcloud") or shutil.which("gcloud.cmd"))
 p.add_argument("--apply",action="store_true");a=p.parse_args()
 assert re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]",a.project)
 assert re.fullmatch(r"[0-9A-F]{6}-[0-9A-F]{6}-[0-9A-F]{6}",a.billing_account)
 if not a.apply:
  print(json.dumps({"project":a.project,"region":a.region,"billing_change":True,"minimum_instances":0,"maximum_instances":1,"concurrency":4,"persistent_private_storage":True,"secret_manager":True,"apply":False},indent=2));return
 if not a.gcloud:raise SystemExit("Install Google Cloud CLI and sign in first")
 a.gcloud=str(Path(a.gcloud).resolve())
 key=os.environ.get("GEMINI_API_KEY") or dotenv_values(ROOT/".env").get("GEMINI_API_KEY")
 if not key:raise SystemExit("Set GEMINI_API_KEY locally before deployment")
 env=os.environ.copy();env.setdefault("CLOUDSDK_PYTHON",sys.executable)
 def call(*args,stdin=None,required=True,display=False):
  proc=subprocess.run([a.gcloud,*args,"--quiet"],input=stdin,text=True,capture_output=True,cwd=ROOT,env=env)
  if proc.returncode and required:
   raise RuntimeError("gcloud "+" ".join(args[:3])+" failed: "+proc.stderr.replace(key,"[redacted]")[-2500:])
  if display:print(proc.stdout.replace(key,"[redacted]"),flush=True)
  return proc
 def ensure_account(name,label):
  email=name+"@"+a.project+".iam.gserviceaccount.com"
  if call("iam","service-accounts","describe",email,"--project="+a.project,required=False).returncode:
   call("iam","service-accounts","create",name,"--display-name="+label,"--project="+a.project)
  return email
 exists=call("projects","describe",a.project,"--format=json",required=False)
 if exists.returncode:call("projects","create",a.project,"--name=EvolveX RetailIQ Voice Coach")
 print("Linking the dedicated project to the approved billing account",flush=True)
 call("billing","projects","link",a.project,"--billing-account="+a.billing_account)
 print("Enabling required services",flush=True)
 call("services","enable","run.googleapis.com","cloudbuild.googleapis.com","artifactregistry.googleapis.com","secretmanager.googleapis.com","storage.googleapis.com","iam.googleapis.com","cloudresourcemanager.googleapis.com","--project="+a.project)
 runtime=ensure_account("retailiq-runtime","RetailIQ prototype runtime")
 builder=ensure_account("retailiq-builder","RetailIQ source builder")
 call("projects","add-iam-policy-binding",a.project,"--member=serviceAccount:"+builder,"--role=roles/run.builder")
 bucket=a.project+"-data"
 if call("storage","buckets","describe","gs://"+bucket,required=False).returncode:
  call("storage","buckets","create","gs://"+bucket,"--project="+a.project,"--location="+a.region,"--uniform-bucket-level-access","--public-access-prevention")
 call("storage","buckets","add-iam-policy-binding","gs://"+bucket,"--member=serviceAccount:"+runtime,"--role=roles/storage.objectAdmin")
 secret="retailiq-gemini-api-key"
 if call("secrets","describe",secret,"--project="+a.project,required=False).returncode:
  call("secrets","create",secret,"--replication-policy=automatic","--project="+a.project)
 call("secrets","versions","add",secret,"--data-file=-","--project="+a.project,stdin=key)
 call("secrets","add-iam-policy-binding",secret,"--member=serviceAccount:"+runtime,"--role=roles/secretmanager.secretAccessor","--project="+a.project)
 print("Building and deploying: min 0, max 1 instance; private persistent data volume",flush=True)
 args=["run","deploy","retailiq-voice-coach","--source=.","--project="+a.project,"--region="+a.region,
       "--service-account="+runtime,"--build-service-account=projects/"+a.project+"/serviceAccounts/"+builder,
       "--allow-unauthenticated","--port=8080","--memory=512Mi","--cpu=1","--min-instances=0","--max-instances=1","--concurrency=4","--timeout=300","--execution-environment=gen2",
       "--set-secrets=GEMINI_API_KEY="+secret+":latest","--set-env-vars=RETAILIQ_DATA_DIR=/data,MAX_SESSION_SECONDS=90",
       "--add-volume=name=retailiq-data,type=cloud-storage,bucket="+bucket+",mount-options=uid=1000;gid=1000;file-mode=0660;dir-mode=0770",
       "--add-volume-mount=volume=retailiq-data,mount-path=/data"]
 call(*args,display=True)
 service=json.loads(call("run","services","describe","retailiq-voice-coach","--project="+a.project,"--region="+a.region,"--format=json").stdout)
 url=service["status"]["url"]
 result={"project_id":a.project,"region":a.region,"service":"retailiq-voice-coach","url":url,"demo_url":url+"/demo.html","maximum_instances":1,"minimum_instances":0,"data_bucket":bucket,"api_key_storage":"Secret Manager; value not recorded"}
 (ROOT/"docs/deployment.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
 print(json.dumps(result,indent=2),flush=True)

if __name__=="__main__":main()
