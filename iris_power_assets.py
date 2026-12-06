from PIL import Image,ImageDraw,ImageFont,ImageFilter
from pathlib import Path
import math,subprocess,sys,random
out=Path('iris-review/power').resolve();out.mkdir(exist_ok=True)
W,H=720,1280;O=(255,169,38);INK=(16,19,25);WHITE=(255,251,242)
fonts={}
def font(s,b=True):
 k=(s,b)
 if k not in fonts:fonts[k]=ImageFont.truetype('C:/Windows/Fonts/'+('arialbd.ttf' if b else 'arial.ttf'),s)
 return fonts[k]
def ease(t):return 1-(1-max(0,min(1,t)))**3
def text(im,s,xy,size=48,col=WHITE,b=True,anchor='mm'):
 d=ImageDraw.Draw(im)
 if col!=INK:d.text((xy[0]+2,xy[1]+4),s,font=font(size,b),fill=(0,0,0,180),anchor=anchor,stroke_width=2,stroke_fill=(0,0,0,100))
 d.text(xy,s,font=font(size,b),fill=col,anchor=anchor)
def rounded(d,box,r=24,fill=INK,outline=None,width=2):d.rounded_rectangle(box,r,fill=fill,outline=outline,width=width)
def show(base,layer,st,en,t,angle=0,scale=1):
 a=ease((t-st)/.20)*(1-ease((t-en+.16)/.16))
 if a<=0:return
 scale*=.88+.12*ease((t-st)/.3)
 layer=layer.resize((round(W*scale),round(H*scale)),Image.Resampling.BICUBIC)
 if angle:layer=layer.rotate(angle,Image.Resampling.BICUBIC)
 layer.putalpha(layer.getchannel('A').point(lambda v:int(v*a)))
 base.alpha_composite(layer,((W-layer.width)//2,(H-layer.height)//2+round(38*(1-ease((t-st)/.28)))))
def clear():return Image.new('RGBA',(W,H))
def glow(im):
 a=im.getchannel('A');g=Image.new('RGBA',(W,H),(*O,0));g.putalpha(a.filter(ImageFilter.GaussianBlur(14)).point(lambda v:int(v*.28)))
 g.alpha_composite(im);return g
def calendar(t,grid=False):
 im=clear();d=ImageDraw.Draw(im)
 rounded(d,(175,790,551,1132),28,(0,0,0,100))
 rounded(d,(167,778,543,1120),28,(245,243,236))
 rounded(d,(167,778,543,856),28,O);d.rectangle((167,818,543,856),fill=O)
 for x in [235,475]:rounded(d,(x,756,x+13,806),6,(226,232,237))
 text(im,'NOVEMBRE',(355,820),29,INK)
 if grid:
  for n in range(1,31):
   x=203+((n-1)%7)*50;y=892+((n-1)//7)*44
   active=n<=min(30,int((t-10.05)*32))
   if active:d.ellipse((x-17,y-17,x+17,y+17),fill=O if n in [1,30] else (255,224,170))
   d.text((x,y),str(n),font=font(21),fill=INK,anchor='mm')
 else:
  num=min(30,24+int(ease((t-5.6)/1.2)*6))
  text(im,str(num),(355,963),166,INK)
  text(im,'JOURS COMPLETS',(355,1080),27,INK)
 return im
def frame(t):
 im=clear()
 # Gentle lower falloff keeps free-standing typography readable.
 grad=Image.new('RGBA',(W,600));gd=ImageDraw.Draw(grad)
 for y in range(600):gd.line((0,y,W,y),fill=(4,8,14,round(155*(y/600)**1.4)))
 im.alpha_composite(grad,(0,680))
 if t<3.38:
  l=clear();d=ImageDraw.Draw(l)
  text(l,'BLACK FRIDAY',(360,1095),68)
  if t>.7:
   cx,cy,r=360,910,117
   d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=(15,19,26,235),outline=O,width=7)
   for j in range(12):
    a=j*math.pi/6;d.line((cx+102*math.sin(a),cy-102*math.cos(a),cx+110*math.sin(a),cy-110*math.cos(a)),fill=WHITE,width=3)
   a=t*4;d.line((cx,cy,cx+78*math.sin(a),cy-78*math.cos(a)),fill=O,width=7)
   d.ellipse((cx-8,cy-8,cx+8,cy+8),fill=WHITE)
   text(l,'24H',(360,976),40)
  if t>1.65:text(l,'ZHAM',(180+int(3*math.sin(t*40)),831),37,O)
  if t>2.3:text(l,'STRESS ?',(548,995),33,O)
  show(im,glow(l),0,3.38,t)
 elif t<5.55:
  l=clear();d=ImageDraw.Draw(l)
  rounded(d,(100,895,620,995),50,(248,247,242))
  d.ellipse((130,927,155,952),outline=INK,width=4);d.line((152,949,166,963),fill=INK,width=5)
  text(l,'iris.ma'[:min(7,int((t-3.5)*13))],(355,945),48,INK)
  x=548+20*ease((t-3.5)/.7);y=1044-75*ease((t-3.5)/.7)
  d.polygon([(x,y),(x+4,y+44),(x+16,y+30),(x+31,y+31)],fill=O,outline=WHITE,width=2)
  text(l,'TOUT LE MOIS',(360,1075),49)
  show(im,l,3.45,5.55,t)
 elif t<10:
  show(im,calendar(t),5.55,9.94,t,angle=2*math.sin(t*1.4))
 elif t<13.0:
  show(im,calendar(t,True),10.04,12.96,t,angle=-3+3*ease((t-10)/.4))
  l=clear();text(l,'KOLCHI STAFED',(360,1192),39);show(im,l,10.6,12.96,t)
 elif t<16.3:
  l=clear();d=ImageDraw.Draw(l)
  text(l,'CHAQUE',(360,802),39)
  text(l,'VENDREDI',(360,870),70,O)
  for j in range(4):
   q=ease((t-13.1-j*.12)/.35);x=86+j*146;y=960+int(90*(1-q))
   rounded(d,(x,y,x+120,y+137),20,(248,245,237))
   d.rectangle((x,y+20,x+120,y+43),fill=O)
   d.text((x+60,y+85),'VEN',font=font(30),fill=INK,anchor='mm')
   if t>14.3+j*.18:d.line((x+35,y+120,x+51,y+130,x+89,y+109),fill=(37,157,99),width=5)
  text(l,'RENDEZ-VOUS SPÉCIAL',(360,1170),32)
  show(im,glow(l),13.03,16.25,t)
 elif t<20.82:
  l=clear();d=ImageDraw.Draw(l)
  # Oversized electric bolt and staggered typography, driven by the phrase.
  dx=int(6*math.sin(t*25)*max(0,1-(t-16.4)*3))
  d.polygon([(350+dx,762),(263+dx,934),(351+dx,922),(319+dx,1045),(455+dx,861),(367+dx,875)],fill=O)
  text(l,'VENTES',(204,908),40);text(l,'FLASH',(520,971),55)
  if t>17.6:
   text(l,'SÉLECTION DE PRODUITS',(360,1080),29)
  if t>18.4:
   text(l,'PRIX IMBATTABLES',(360,1161),46,O)
   d.line((140,1202,140+int(440*ease((t-18.5)/.35)),1202),fill=O,width=6)
  show(im,glow(l),16.32,20.77,t)
 elif t<24.83:
  l=clear();d=ImageDraw.Draw(l);q=ease((t-21.65)/.45)
  # Gift lid rises; ribbon, particles and light burst reveal the bonus.
  cx=360;by=1038
  if q:
   for j in range(24):
    a=j*2.399;rr=(60+j%5*17)*q;xx=cx+math.cos(a)*rr*2;yy=by-75-math.sin(a)*rr-160*q
    d.line((xx,yy,xx+6,yy+14),fill=O if j%2 else WHITE,width=4)
  rounded(d,(244,957,476,1118),12,(232,136,25));d.rectangle((342,957,378,1118),fill=WHITE)
  lid=round(947-155*q);rounded(d,(227,lid,493,lid+48),9,O);d.rectangle((342,lid,378,lid+48),fill=WHITE)
  d.ellipse((294,lid-42,360,lid+4),outline=WHITE,width=9);d.ellipse((360,lid-42,426,lid+4),outline=WHITE,width=9)
  text(l,'CADEAUX',(360,759),73,O)
  text(l,'DU 15 AU 30 NOVEMBRE',(360,1190),34)
  show(im,glow(l),20.85,24.79,t)
 else:
  l=clear();d=ImageDraw.Draw(l)
  text(l,'L’AFFAIRE',(360,888),59);text(l,'DIAL BSEH',(360,958),66,O)
  text(l,'iris.ma',(360,1104),90)
  d.line((186,1163,186+int(348*ease((t-25.3)/.5)),1163),fill=O,width=8)
  # Small moving arrow reinforces the final destination.
  y=1190+int(6*math.sin(t*7));d.line((337,y,360,y+20,383,y),fill=WHITE,width=5)
  show(im,glow(l),24.9,28.2,t)
 return im
if '--stills' in sys.argv:
 for t in [1.8,4.5,8,11.5,14.5,19,22.7,26]:frame(t).save(out/f'design-{t}.png')
else:
 cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-s','720x1280','-r','50','-i','pipe:0','-an','-vf','scale=1080:1920:flags=lanczos','-c:v','prores_ks','-profile:v','4','-pix_fmt','yuva444p10le','-threads','4',str(out/'Iris-Power-Graphics.mov')]
 p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 for n in range(1411):
  p.stdin.write(frame(n/50).tobytes())
  if n%250==0:print(n,'/ 1411',flush=True)
 p.stdin.close();assert p.wait()==0;print('DONE',flush=True)
