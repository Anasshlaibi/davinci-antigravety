exec(open('beach_assets.py').read())
inventory=json.load(open(out/'inventory.json'));sources={x['name'].split('_')[-2]:x for x in inventory}
specs=[('0266',3,3.0,17,0),('0267',4,4.68,17,8.52),('0284',4,2.4,30,0)]
covers=[]
for j,(num,source,dur,parent,local) in enumerate(specs):
 s=dict(index=90+j,clip=num,source=source,frames=round(dur*25),duration=round(dur*25)/25,kind='broll',mode='auto',label='',asset=f'cover-{j}.mp4',path=sources[num]['path'],landscape=sources[num]['width']>sources[num]['height'])
 build(s);s['start']=plan['shots'][parent]['start']+round(local*25);covers.append(s)
(out/'covers.json').write_text(json.dumps(covers,indent=2))
