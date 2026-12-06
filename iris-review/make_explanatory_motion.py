from pathlib import Path
import math
import subprocess
from PIL import Image, ImageDraw, ImageFont


OUT = Path(__file__).parent / "current-timeline-graphics"
OUT.mkdir(parents=True, exist_ok=True)
W, H, FPS = 1080, 1920, 50
ORANGE = (255, 158, 28, 255)
WHITE = (250, 248, 242, 255)
MUTED = (218, 216, 209, 255)
GREEN = (111, 228, 173, 255)
RED = (255, 103, 91, 255)
FONT_B = r"C:\Windows\Fonts\arialbd.ttf"
FONT_R = r"C:\Windows\Fonts\arial.ttf"


def font(size, bold=True):
    return ImageFont.truetype(FONT_B if bold else FONT_R, size)


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def mix(a, b, t):
    return round(a + (b - a) * t)


def rounded(d, box, r, fill, outline=None, width=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def center_text(d, xy, text, f, fill):
    x, y = xy
    b = d.textbbox((0, 0), text, font=f)
    d.text((x - (b[2]-b[0])/2, y - (b[3]-b[1])/2), text, font=f, fill=fill)


def panel_layer(alpha=1.0):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    a = round(218 * alpha)
    fill = (14, 17, 20, a)
    outline = (255, 255, 255, round(44 * alpha))
    rounded(d, (54, 1372, 1026, 1818), 42, fill, outline, 2)
    rounded(d, (54, 1372, 70, 1818), 8, (255, 158, 28, round(255 * alpha)))
    return layer, d


def text_at(d, xy, text, size, fill=WHITE, bold=True):
    d.text(xy, text, font=font(size, bold), fill=fill)


def arrow(d, p1, p2, fill=ORANGE, width=9, progress=1.0):
    x1, y1 = p1
    x2, y2 = p2
    ex, ey = x1 + (x2-x1)*progress, y1 + (y2-y1)*progress
    d.line((x1, y1, ex, ey), fill=fill, width=width)
    if progress > .94:
        ang = math.atan2(y2-y1, x2-x1)
        size = 24
        pts = [(x2, y2),
               (x2-size*math.cos(ang-.55), y2-size*math.sin(ang-.55)),
               (x2-size*math.cos(ang+.55), y2-size*math.sin(ang+.55))]
        d.polygon(pts, fill=fill)


def draw_laptop(d, box, color=WHITE, screen_fill=(0,0,0,0), width=9):
    x1,y1,x2,y2=box
    rounded(d,(x1,y1,x2,y2-20),18,screen_fill,color,width)
    d.line((x1-16,y2,x2+16,y2),fill=color,width=width)
    d.line((x1+28,y2-12,x2-28,y2-12),fill=color,width=max(4,width-2))


def draw_monitor(d, box, color=WHITE, width=8):
    x1,y1,x2,y2=box
    rounded(d,(x1,y1,x2,y2-25),12,(0,0,0,0),color,width)
    d.line(((x1+x2)//2,y2-25,(x1+x2)//2,y2+4),fill=color,width=width)
    d.line((x1+34,y2+6,x2-34,y2+6),fill=color,width=width)


def draw_mouse(d,cx,cy,scale=1.0,color=ORANGE,width=9):
    w=int(78*scale); h=int(118*scale)
    rounded(d,(cx-w//2,cy-h//2,cx+w//2,cy+h//2),w//2,(0,0,0,0),color,width)
    d.line((cx,cy-h//2+10,cx,cy-7),fill=color,width=max(4,width-2))
    d.ellipse((cx-6,cy-h//2+16,cx+6,cy-h//2+29),fill=WHITE)


def draw_bag(d,cx,cy,scale=1.0,color=ORANGE,width=9):
    w=int(126*scale); h=int(136*scale)
    rounded(d,(cx-w//2,cy-h//2+18,cx+w//2,cy+h//2),24,(0,0,0,0),color,width)
    d.arc((cx-w*.24,cy-h*.53,cx+w*.24,cy-h*.12),180,360,fill=color,width=width)
    d.line((cx-w*.34,cy-h*.45,cx-w*.34,cy+h*.48),fill=color,width=max(5,width-2))
    d.line((cx+w*.34,cy-h*.45,cx+w*.34,cy+h*.48),fill=color,width=max(5,width-2))
    rounded(d,(cx-w*.26,cy-h*.12,cx+w*.26,cy+h*.28),12,(255,158,28,36),color,max(4,width-3))


def draw_speaker(d,cx,cy,scale=1.0,color=ORANGE,width=9,wave=1.0):
    w=int(112*scale); h=int(146*scale)
    rounded(d,(cx-w//2,cy-h//2,cx+w//2,cy+h//2),28,(0,0,0,0),color,width)
    for r in (22,11):
        d.ellipse((cx-r,cy-25-r,cx+r,cy-25+r),outline=WHITE,width=max(4,width-2))
    d.ellipse((cx-5,cy+43,cx+5,cy+53),fill=color)
    for k in range(1,4):
        dx=55+k*23
        d.arc((cx-dx,cy-dx*.72,cx+dx,cy+dx*.72),-48,48,fill=color,width=max(4,width-2))


def draw_calendar(d,cx,cy,scale=1.0,color=ORANGE,width=8):
    w=int(150*scale); h=int(128*scale)
    rounded(d,(cx-w//2,cy-h//2,cx+w//2,cy+h//2),18,(0,0,0,0),color,width)
    d.line((cx-w//2+4,cy-h//2+38,cx+w//2-4,cy-h//2+38),fill=color,width=width)
    for xx in (cx-w*.23,cx+w*.23):
        d.line((xx,cy-h*.61,xx,cy-h*.32),fill=WHITE,width=width)
    for xx in (cx-w*.26,cx,cx+w*.26):
        d.ellipse((xx-5,cy+5,xx+5,cy+15),fill=WHITE)
        d.ellipse((xx-5,cy+31,xx+5,cy+41),fill=color)


def draw_gift(d,cx,cy,scale=1.0,color=ORANGE,width=8,open_t=0):
    w=int(100*scale); h=int(92*scale)
    lid_y=cy-h//2+8-round(open_t*22)
    rounded(d,(cx-w//2,cy-h//2+25,cx+w//2,cy+h//2),8,(0,0,0,0),color,width)
    d.rectangle((cx-w//2-8,lid_y,cx+w//2+8,lid_y+24),outline=color,width=width)
    d.line((cx,cy-h//2+25,cx,cy+h//2),fill=WHITE,width=width)
    d.arc((cx-31,cy-h//2-18-round(open_t*22),cx,cy-h//2+14-round(open_t*22)),180,360,fill=color,width=width)
    d.arc((cx,cy-h//2-18-round(open_t*22),cx+31,cy-h//2+14-round(open_t*22)),180,360,fill=color,width=width)


def draw_battery(d,x,y,percent=10):
    rounded(d,(x,y,x+168,y+74),15,(0,0,0,0),WHITE,7)
    d.rectangle((x+168,y+22,x+183,y+52),fill=WHITE)
    fill_w=round(146*percent/100)
    if fill_w:
        d.rounded_rectangle((x+10,y+10,x+10+fill_w,y+64),radius=7,fill=RED)
    center_text(d,(x+85,y+37),f"{percent}%",font(30),WHITE)


def draw_gauge(d,progress):
    x1,y1,x2,y2=180,1702,900,1716
    rounded(d,(x1,y1,x2,y2),7,(100,105,110,230))
    x=x1+(x2-x1)*progress
    rounded(d,(x1,y1,x,y2),7,ORANGE)


def render_frame(kind, t, duration):
    t = max(0.0, min(1.0, t/duration))
    entrance=ease(min(1,t/.22))
    fade=ease(min(1,(1-t)/.16))
    alpha=entrance*fade
    y_shift=round((1-entrance)*42)
    base,d=panel_layer(1.0)
    # The entire lower-third rises on and fades away; the content then animates
    # in short sequences rather than sitting over the presenter as a static card.
    # Move the precomposed lower third without changing the portrait footage.
    content=Image.new("RGBA",(W,H),(0,0,0,0)); q=ImageDraw.Draw(content)
    # Panel is drawn at final y; shifted version is composed afterward.
    base,d=panel_layer(1.0)
    step=ease(max(0,(t-.14)/.25))
    if kind=="flash":
        text_at(d,(112,1415),"PAS EN VENTE FLASH ?",36,ORANGE,True)
        text_at(d,(112,1491),"ON N'OUBLIE PERSONNE",53,WHITE,True)
        text_at(d,(112,1581),"LES CADEAUX AUSSI ONT LEUR PLACE",30,MUTED,False)
        cx,cy=835,1582
        # price tag turns into an included check, making the reassurance visual.
        x=int(mix(735,805,step)); y=cy
        rounded(d,(x-62,y-44,x+62,y+44),13,(0,0,0,0),WHITE,8)
        d.polygon([(x+55,y-44),(x+83,y-44),(x+62,y-15)],fill=(0,0,0,0))
        d.line((x-35,y-2,x+35,y-2),fill=RED,width=10)
        if t>.5:
            p=ease((t-.5)/.2)
            d.ellipse((852-57,1539-57,852+57,1539+57),outline=(111,228,173,round(255*p)),width=9)
            d.line((825,1541,845,1562),fill=(111,228,173,round(255*p)),width=10)
            d.line((845,1562,883,1515),fill=(111,228,173,round(255*p)),width=10)
    elif kind=="dates":
        text_at(d,(112,1415),"OFFRE CADEAUX",36,ORANGE,True)
        text_at(d,(112,1494),"15 → 30 NOVEMBRE",55,WHITE,True)
        text_at(d,(112,1586),"ENCEINTE BLUETOOTH",34,MUTED,False)
        draw_calendar(d,822,1575,1.0,ORANGE,8)
        draw_gauge(d,ease(max(0,(t-.2)/.58)))
    elif kind=="setup":
        text_at(d,(112,1415),"SETUP COMPLET",36,ORANGE,True)
        text_at(d,(112,1484),"PC + ÉCRAN + DISQUE DUR",38,WHITE,True)
        text_at(d,(112,1560),"SOURIS = CONFORT",31,MUTED,False)
        text_at(d,(112,1610),"TRACKPAD = L9RAYA",31,MUTED,False)
        # Show the workstation pieces joining, then flag the low battery.
        dy=int((1-step)*22)
        draw_laptop(d,(710,1490+dy,786,1543+dy),ORANGE,width=6)
        draw_monitor(d,(815,1485+dy,890,1537+dy),WHITE,width=6)
        d.line((786,1518+dy,811,1518+dy),fill=ORANGE,width=5)
        rounded(d,(922,1488+dy,993,1540+dy),10,(0,0,0,0),MUTED,6)
        d.line((940,1505+dy,975,1505+dy),fill=ORANGE,width=4)
        d.line((940,1521+dy,970,1521+dy),fill=ORANGE,width=4)
        draw_mouse(d,792,1612,.52,ORANGE,5)
        rounded(d,(835,1595,917,1634),10,(0,0,0,0),WHITE,5)
        arrow(d,(824,1612),(831,1612),ORANGE,5,ease(max(0,(t-.22)/.2)))
        draw_battery(d,780,1680,10)
    elif kind=="mouse":
        text_at(d,(112,1415),"SOURIS DYAL BSEH",36,ORANGE,True)
        text_at(d,(112,1490),"CONFORT AU QUOTIDIEN",46,WHITE,True)
        text_at(d,(112,1580),"TRACKPAD = DIAL L9RAYA",32,MUTED,False)
        draw_mouse(d,815,1571,1.05,ORANGE,8)
        # Cursor travels from the trackpad toward the mouse; click rings expand.
        p=ease(max(0,(t-.18)/.42))
        d.rounded_rectangle((870,1630,964,1669),radius=10,outline=WHITE,width=6)
        cx=int(mix(906,820,p)); cy=int(mix(1648,1575,p))
        d.polygon([(cx,cy),(cx+16,cy+31),(cx+21,cy+17),(cx+34,cy+22)],fill=WHITE)
        if .45<t<.75:
            r=round(14+34*ease((t-.45)/.3))
            d.ellipse((815-r,1571-r,815+r,1571+r),outline=ORANGE,width=6)
    elif kind=="bag":
        text_at(d,(112,1415),"PLUS DE 7 000 DH",34,ORANGE,True)
        text_at(d,(112,1490),"SAC À DOS LENOVO 16″",46,WHITE,True)
        text_at(d,(112,1580),"2 BRETELLES = POIDS RÉPARTI",29,MUTED,False)
        draw_bag(d,868,1580,1.0,ORANGE,8)
        # Laptop enters the bag, then both shoulder straps light up.
        p=ease(max(0,(t-.16)/.35))
        x=int(mix(726,868,p)); yy=int(mix(1480,1553,p))
        draw_laptop(d,(x-43,yy-31,x+43,yy+27),WHITE,width=6)
        if t>.5:
            q=ease((t-.5)/.23)
            d.line((826,1502,812,1633),fill=(111,228,173,round(255*q)),width=8)
            d.line((910,1502,924,1633),fill=(111,228,173,round(255*q)),width=8)
            d.ellipse((797,1488,821,1512),fill=(111,228,173,round(255*q)))
            d.ellipse((915,1488,939,1512),fill=(111,228,173,round(255*q)))
    elif kind=="speaker":
        text_at(d,(112,1415),"ACHATS > 15 000 DH",34,ORANGE,True)
        text_at(d,(112,1490),"ENCEINTE BLUETOOTH",47,WHITE,True)
        text_at(d,(112,1580),"MEBROUK 3LIK",34,MUTED,False)
        pulse=.72+.28*math.sin(t*math.pi*5)**2
        draw_speaker(d,858,1575,pulse,ORANGE,8)
        for r in (93,121):
            rr=round(r+18*math.sin(t*math.pi*2))
            d.arc((858-rr,1575-rr,858+rr,1575+rr),-40,40,fill=(255,158,28,220),width=6)
        arrow(d,(615,1638),(748,1638),ORANGE,6,ease(max(0,(t-.25)/.2)))
    elif kind=="tiers":
        text_at(d,(112,1415),"3 PALIERS",36,ORANGE,True)
        text_at(d,(112,1490),"3 CADEAUX DIFFÉRENTS",45,WHITE,True)
        text_at(d,(112,1580),"CHAQUE PALIER = SON CADEAU",28,MUTED,False)
        # A clear three-step ladder. Each box opens in turn without inventing
        # unprovided thresholds or gift names.
        steps=[(694,1652,1),(812,1584,2),(930,1516,3)]
        for x,y,n in steps:
            p=ease(max(0,(t-(.14+(n-1)*.19))/.18))
            if p<=0: continue
            h=54+n*20
            rounded(d,(x-48,y-h,x+48,y),10,(255,158,28,35),ORANGE,7)
            d.rectangle((x-55,y-h-18,x+55,y-h+2),outline=ORANGE,width=6)
            d.line((x,y-h+1,x,y-2),fill=WHITE,width=6)
            center_text(d,(x,y-h-49),str(n),font(29),WHITE)
            if t>.7:
                d.arc((x-25,y-h-45,x,y-h-16),180,360,fill=ORANGE,width=5)
                d.arc((x,y-h-45,x+25,y-h-16),180,360,fill=ORANGE,width=5)
    elif kind=="close":
        text_at(d,(112,1415),"DU 15 AU 30 NOVEMBRE",36,ORANGE,True)
        text_at(d,(112,1490),"OFFRE LIMITÉE",55,WHITE,True)
        text_at(d,(112,1580),"STOCK LIMITÉ • KONO LWELIN",31,MUTED,False)
        draw_calendar(d,848,1570,1.0,ORANGE,8)
        # The orange date bar fills, then a small live stock indicator pulses.
        draw_gauge(d,ease(max(0,(t-.18)/.55)))
        if t>.55:
            r=round(6+4*math.sin(t*math.pi*8)**2)
            d.ellipse((927-r,1670-r,927+r,1670+r),fill=RED)
    # Rebuild as a single layer so fade affects type and illustrations together.
    layer=Image.alpha_composite(base,content)
    layer.putalpha(layer.getchannel("A").point(lambda value: round(value*alpha)))
    if y_shift:
        shifted=Image.new("RGBA",(W,H),(0,0,0,0))
        shifted.alpha_composite(layer,(0,y_shift))
        layer=shifted
    return layer


def build(stem,duration):
    output=OUT/f"{stem}_explainer.mov"
    cmd=["ffmpeg","-y","-hide_banner","-loglevel","error","-f","rawvideo","-pixel_format","rgba","-video_size",f"{W}x{H}","-framerate",str(FPS),"-i","-","-an","-c:v","qtrle","-pix_fmt","argb",str(output)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    count=round(duration*FPS)
    try:
        for i in range(count):
            frame=render_frame(stem,i/FPS,duration)
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
    code=proc.wait()
    if code:
        raise RuntimeError(f"ffmpeg failed for {stem}: {code}")
    print(f"{output.name}: {duration:.2f}s")


if __name__=="__main__":
    for name,duration in [
        ("flash",4.4),
        ("dates",2.35),
        ("setup",3.55),
        ("mouse",3.55),
        ("bag",4.4),
        ("speaker",3.4),
        ("tiers",4.9),
        ("close",3.4),
    ]:
        build(name,duration)
