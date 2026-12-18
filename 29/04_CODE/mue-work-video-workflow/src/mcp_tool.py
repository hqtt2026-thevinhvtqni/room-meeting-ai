"""MCP tool contract for ROOM-HOP. Wire these functions into the existing MCP gateway (:8020/:3001); do not create a second gateway."""
from .workflow_runner import WorkflowRunner
_runner=WorkflowRunner()
def create_video_job(image,prompt_motion="",prompt_camera="zoom_in",duration=10,ratio="9:16",seed=42):
    return _runner.create_job(image,prompt_motion,prompt_camera,duration,ratio,seed)
def get_video_job_status(job_id): return _runner.status(job_id)
def get_video_result(job_id):
    j=_runner.status(job_id); return {"job_id":job_id,"status":j.get("status"),"video":j.get("video")}
TOOLS=[{"name":"create_video_job","input":["image","prompt_motion","prompt_camera","duration","ratio","seed"]},{"name":"get_video_job_status","input":["job_id"]},{"name":"get_video_result","input":["job_id"]}]
