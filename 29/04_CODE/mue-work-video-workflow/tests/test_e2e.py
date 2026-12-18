import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from PIL import Image,ImageDraw
from src.workflow_runner import WorkflowRunner
def main():
    p=pathlib.Path("evidence/input_test.png"); p.parent.mkdir(exist_ok=True)
    im=Image.new("RGB",(720,1280),(30,20,80)); d=ImageDraw.Draw(im); d.ellipse([260,400,460,600],fill=(0,200,255)); d.text((250,700),"ROOM-HOP",fill=(255,255,255)); im.save(p)
    job=WorkflowRunner().create_job(str(p),"robot vay tay","zoom_in",duration=3,ratio="9:16")
    assert job["status"]=="DONE",job; assert pathlib.Path(job["video"]).stat().st_size>1000
    print("E2E PASS",job)
if __name__=="__main__": main()
