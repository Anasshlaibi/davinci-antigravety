import subprocess
from pathlib import Path
out=Path('photos-fashion').resolve()
subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-i',r'D:\editing\reels\DSC_4907.JPG','-loop','1','-i',r'C:\Users\HELIOS NEO 16\Downloads\logo TT - white font png.png','-filter_complex',"[0:v]scale=1280:1920,crop=1080:1920,zoompan=z='1+0.025*on/74':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=25,drawbox=x=0:y=1280:w=iw:h=640:color=black@0.32:t=fill[bg];[1:v]scale=980:-1,format=rgba,fade=t=in:st=0.25:d=0.4:alpha=1[logo];[bg][logo]overlay=x='(W-w)/2':y='1290+12*exp(-t*5)',fade=t=out:st=2.75:d=0.25,format=yuv420p[v]",'-map','[v]','-frames:v','75','-r','25','-c:v','libx264','-preset','fast','-crf','17','-threads','4',str(out/'Town-Team-Hero-End.mp4')],check=True)
print('End card ready')
