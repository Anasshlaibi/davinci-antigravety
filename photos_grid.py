import subprocess,json
from pathlib import Path
out=Path('photos-fashion').resolve();data=json.loads((out/'source-inspect.json').read_text())
paths={x['name']:x['path'] for x in data['clips']}
cmd=['ffmpeg','-v','error','-y']
for name in ['DSC_4858.JPG','DSC_4875.JPG','DSC_4907.JPG','DSC_4944.JPG']:cmd+=['-loop','1','-i',paths[name]]
filters=[]
for j in range(4):filters.append(f'[{j}:v]scale=530:950:force_original_aspect_ratio=increase,crop=530:950,pad=540:960:5:5:black,setsar=1[v{j}]')
filters.append('[v0][v1][v2][v3]xstack=inputs=4:layout=0_0|540_0|0_960|540_960,format=yuv420p[v]')
cmd+=['-filter_complex',';'.join(filters),'-map','[v]','-frames:v','60','-r','25','-c:v','libx264','-preset','fast','-crf','18','-threads','4',str(out/'Contact-Sheet.mp4')]
subprocess.run(cmd,check=True);print('Contact sheet ready')
