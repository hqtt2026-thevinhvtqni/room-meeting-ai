import argparse, json, sys, pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from src.workflow_runner import WorkflowRunner
if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--image",required=True); p.add_argument("--motion",default=""); p.add_argument("--camera",default="zoom_in",choices=["zoom_in","zoom_out","pan_left","pan_right","static"]); p.add_argument("--duration",type=float,default=10); p.add_argument("--ratio",default="9:16",choices=["9:16","16:9","1:1"]); p.add_argument("--seed",type=int,default=42); p.add_argument("--out-dir",default="evidence")
    a=p.parse_args(); print(json.dumps(WorkflowRunner().create_job(a.image,a.motion,a.camera,a.duration,a.ratio,a.seed,a.out_dir),ensure_ascii=False,indent=2))
