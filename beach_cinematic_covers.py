exec(open('beach_cinematic_assets.py').read())
inv=json.load(open('beach-vlog/inventory.json'));lookup={s['name'].split('_')[-2]:s for s in inv};covers=[]
for j,(clip,src,dur,parent,local) in enumerate([('0261',36,1.2,1,5.4),('0266',41,1.6,20,4.6),('0288',19,1.3,38,6.7)]):
 s=dict(index=90+j,clip=clip,source=src,frames=round(dur*25),duration=dur,start=plan['shots'][parent]['start']+round(local*25),path=lookup[clip]['path'],landscape=lookup[clip]['width']>lookup[clip]['height'],kind='broll',fx='none',mode='auto',label='',asset=f'cutaway-{j}.mp4')
 encode(s);covers.append(s)
(out/'covers.json').write_text(json.dumps(covers,indent=2));print('Three voice-over cutaways ready',flush=True)
