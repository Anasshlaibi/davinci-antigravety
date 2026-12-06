exec(open('beach_creative_assets.py').read())
for s in plan['shots']:
 if s['fx']=='cutout':
  cap=cv2.VideoCapture(str(assets/(s['asset']+'.base.mp4')));frames=[]
  while True:
   ok,frame=cap.read()
   if not ok:break
   frames.append(Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)))
  cap.release();s['asset']=s['asset'].replace('.mp4','-refined.mp4');draw_special(s,frames,assets/s['asset'])
(out/'plan.json').write_text(json.dumps(plan,indent=2))
print('Cutout edges refined',flush=True)
