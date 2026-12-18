import json, time, uuid, pathlib
from .ffmpeg_process import make_video
class WorkflowRunner:
    def __init__(self,config=None): self.config=config or {"engine":"ffmpeg"}; self.jobs={}
    def create_job(self,image,prompt_motion="",prompt_camera="zoom_in",duration=10,ratio="9:16",seed=42,out_dir="evidence"):
        job_id=uuid.uuid4().hex[:12]; out=pathlib.Path(out_dir); out.mkdir(parents=True,exist_ok=True)
        job={"job_id":job_id,"status":"RUNNING","image":str(image),"prompt_motion":prompt_motion,"prompt_camera":prompt_camera,"duration":duration,"ratio":ratio,"seed":seed,"started":time.time()}
        self.jobs[job_id]=job
        try:
            if self.config.get("engine")=="comfyui":
                raise RuntimeError("ComfyUI engine: set comfyui_url and map workflow nodes in workflow/video_10s.json before enabling")
            video=out/f"{job_id}.mp4"
            make_video(image,video,duration,ratio,prompt_camera)
            job.update(status="DONE",video=str(video),elapsed=round(time.time()-job["started"],2))
        except Exception as e:
            job.update(status="FAILED",error=str(e))
        (out/f"{job_id}.json").write_text(json.dumps(job,ensure_ascii=False,indent=2),encoding="utf-8")
        return job
    def status(self,job_id): return self.jobs.get(job_id,{"status":"NOT_FOUND"})
