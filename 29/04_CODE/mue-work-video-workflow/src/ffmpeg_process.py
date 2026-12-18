import subprocess, shutil
def require_ffmpeg():
    if not shutil.which("ffmpeg"): raise RuntimeError("BLOCKED: ffmpeg not found")
SIZES={"9:16":(720,1280),"16:9":(1280,720),"1:1":(1080,1080)}
def make_video(image,out,duration=10,ratio="9:16",camera="zoom_in",fps=24):
    require_ffmpeg(); w,h=SIZES[ratio]; frames=int(duration*fps)
    # scale/crop to fill, then zoompan for camera motion
    if camera=="zoom_out": z=f"if(lte(zoom,1.0),1.5,max(1.001,zoom-0.5/{frames}))"
    elif camera=="pan_left": z="1.2"
    elif camera=="pan_right": z="1.2"
    elif camera=="static": z="1.0"
    else: z=f"min(zoom+0.5/{frames},1.5)"
    x="iw/2-(iw/zoom/2)"; y="ih/2-(ih/zoom/2)"
    if camera=="pan_left": x=f"(iw-iw/zoom)*(1-on/{frames})"
    if camera=="pan_right": x=f"(iw-iw/zoom)*(on/{frames})"
    vf=f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,crop={w*2}:{h*2},zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={w}x{h}:fps={fps},format=yuv420p"
    enc="libx264" if "libx264" in subprocess.run(["ffmpeg","-hide_banner","-encoders"],capture_output=True,text=True).stdout else "mpeg4"
    cmd=["ffmpeg","-y","-loop","1","-i",str(image),"-vf",vf,"-t",str(duration),"-r",str(fps),"-c:v",enc,"-pix_fmt","yuv420p","-movflags","+faststart",str(out)]
    r=subprocess.run(cmd,capture_output=True,text=True)
    if r.returncode: raise RuntimeError(r.stderr[-2000:])
    return str(out)
