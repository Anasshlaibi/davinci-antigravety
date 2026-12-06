import subprocess,concurrent.futures
from pathlib import Path
out=Path(__file__).parent/'lwi-revision'
def make(pair):
 name,src,secs=pair
 subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-i',src,'-t',str(secs),'-vf',f'scale=1920:1080,setsar=1,fade=t=in:st=0:d=0.2,fade=t=out:st={secs-.2}:d=0.2','-r','50','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p',str(out/(name+'.mp4'))],check=True)
with concurrent.futures.ThreadPoolExecutor(2) as pool:
 list(pool.map(make,[('WHY',r'C:\Users\HELIOS NEO 16\Downloads\WhatsApp Image 2026-10-26 at 13.29.41.jpeg',6),('IMPACT',r'C:\Users\HELIOS NEO 16\Downloads\WhatsApp Image 2026-10-26 at 13.29.42.jpeg',7)]))
subprocess.run(['ffmpeg','-v','error','-y','-i',r'C:\Users\HELIOS NEO 16\Downloads\WhatsApp Audio 2026-10-22 at 20.06.08.aac','-t','58','-af','afade=t=in:st=0:d=1,afade=t=out:st=54:d=4','-ar','48000','-c:a','pcm_s24le',str(out/'Music-58s.wav')],check=True)
