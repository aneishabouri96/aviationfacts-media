# Renders the Part 3 countdown clock as transparent overlay (VP9 webm with alpha, 1920x1080, 30 fps), synced to the placeholder VO.
# Usage: clock_overlay.py out.webm [start_s end_s]. Overlay in ffmpeg: -c:v libvpx-vp9 -i clock.webm ... overlay
import sys, subprocess
sys.path.insert(0,'/tmp/af/src'); import gfx3, clock3
from PIL import Image
out=sys.argv[1]; s0=float(sys.argv[2]) if len(sys.argv)>2 else 0.0; s1=float(sys.argv[3]) if len(sys.argv)>3 else 373.3
W,H,FPS=1920,1080,30
ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libvpx-vp9','-pix_fmt','yuva420p','-b:v','600k','-deadline','realtime','-cpu-used','8','-auto-alt-ref','0',out],stdin=subprocess.PIPE)
cache={}
for k in range(int(s0*FPS),int(s1*FPS)):
    v=k/FPS; t=clock3.tod(v); a=min(1,v/0.5) if v<0.5 else 1.0
    key=(round(t),round(a,2))
    if key not in cache:
        if len(cache)>50: cache.clear()
        cache[key]=gfx3.clock_layer(t,a).tobytes()
    ff.stdin.write(cache[key])
ff.stdin.close(); ff.wait()
