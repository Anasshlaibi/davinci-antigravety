from pathlib import Path
import json
out=Path('beach-vlog');a=json.load(open(out/'inventory.json'));sources={x['name'].split('_')[-2]:x for x in a};shots=[]
def add(n,s,d,kind='broll',mode='auto',label=''):
 shots.append(dict(clip=n,source=s,frames=round(d*25),kind=kind,mode=mode,label=label))
for n,s,d,m in [('0290',9,.6,'wide'),('0266',23,.6,'auto'),('0255',7,.48,'auto'),('0267',12,.6,'auto'),('0270',.3,.72,'wide'),('0289',27,.6,'auto')]:add(n,s,d,'teaser',m)
add('0266',10,3.4,'title','auto','Casablanca / Anas & Hiba')
add('0233',0,12,'dialogue','auto','on our way')
for n,s,d in [('0255',5,2.4),('0257',17,2.4),('0258',12,2),('0259',.5,1.4)]:add(n,s,d)
add('0256',182,10.8,'dialogue')
add('0264',50,9.2,'dialogue')
add('0265',12,3,'broll','auto','made it to the coast')
add('0266',20,3.8,'ambient')
add('0274',0,14.4,'dialogue','wide')
add('0275',35,13.2,'dialogue')
add('photos',0,3,'photos')
add('0267',10,3.6)
for n in ['0270','0271','0272','0273']:add(n,.3,.6,'broll','wide')
for n in ['0276','0277','0278','0279']:add(n,.3,.4)
add('0277',1.2,1.6)
add('0266',30,5.2,'ambient','auto','a little pause')
add('0275',75,8.4,'dialogue')
add('0284',15,4.8,'broll','auto','golden hour')
add('0274',29,3.8)
add('0288',14,2.4,'broll','auto','Casa after dark')
add('0285',.2,1.6)
add('0289',18,6.8,'dialogue','wide')
add('0290',5,8.2,'dialogue','wide')
for n,s,d in [('0287',22,1.6),('0289',27,2.2),('0288',22,2.6),('0291',54,2)]:add(n,s,d)
add('0297',58,12.2,'dialogue')
add('0293',.3,1.2);add('0292',.2,1.2)
add('0284',26,3.4,'ambient')
add('outro',0,3.6,'outro')
cursor=0
for j,x in enumerate(shots):
 x.update(index=j,start=cursor,duration=x['frames']/25,asset=f'{j:02d}-{x["clip"]}.mp4');cursor+=x['frames']
 if x['clip'] in sources:x['path']=sources[x['clip']]['path'];x['landscape']=sources[x['clip']]['width']>sources[x['clip']]['height']
(out/'edit-plan.json').write_text(json.dumps(dict(fps=25,frames=cursor,duration=cursor/25,shots=shots),indent=2))
print(len(shots),'shots',cursor/25,'seconds')
