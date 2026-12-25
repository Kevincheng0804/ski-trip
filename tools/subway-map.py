import re,subprocess,os,sys
SKIP=sys.argv[1:]  # 加 video：不重做影片
from PIL import Image,ImageDraw,ImageFont
# 在專案資料夾執行：python3 tools/subway-map.py（需要 Pillow、ffmpeg、Noto Sans CJK）
src=open('index.html',encoding='utf-8').read()
L=[(i,n,c,s.split()) for i,n,c,s in re.findall(r"\{id:'(\w)',n:'([^']+)',c:'([^']+)',(?:loop:1,)?s:'([^']+)'\}",src)]
assert len(L)==6
F='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
f=lambda s:ImageFont.truetype(F,s,index=0)
INK='#3E3A39';BG='#FFFCF6';W=1080
OUT='subway';os.makedirs(OUT,exist_ok=True)
stl={}
for i,n,c,s in L:
    for k,x in enumerate(s): stl.setdefault(x,[]).append((i,k+1))
col={l[0]:l[2] for l in L}
POS={}  # 每張圖裡車站的位置（0–100），網頁用來圈出路線
def save(im,name):
    im.quantize(160,dither=Image.Dither.NONE).save(f'{OUT}/{name}.png',optimize=True)
    if 'video' in SKIP: return
    im.save(f'/tmp/sub_{name}.png')
    subprocess.run(['ffmpeg','-y','-loglevel','error','-loop','1','-framerate','2','-i',f'/tmp/sub_{name}.png','-t','600','-c:v','libx264','-preset','slow','-crf','20','-tune','stillimage','-g','240','-pix_fmt','yuv420p','-profile:v','main','-movflags','+faststart',f'{OUT}/{name}.mp4'],check=True)
def badge(d,x,y,r,i,fs):
    d.ellipse((x-r,y-r,x+r,y+r),fill=col[i]);d.text((x,y),i,font=f(fs),fill='#fff',anchor='mm')
# 每條線一張：兩欄站名
def line(l):
    i,n,c,s=l;im=Image.new('RGB',(W,W),BG);d=ImageDraw.Draw(im)
    d.rectangle((0,0,W,104),fill=c);d.text((36,52),f'{i}  {n}'+('（環狀）' if i=='M' else f'　{s[0]} ↔ {s[-1]}'),font=f(50 if i in'MK' else 44),fill='#fff',anchor='lm')
    cols=1 if len(s)<=8 else 2;per=-(-len(s)//cols);h=min(110,(W-124)/per);fs=int(min(54,h*.62));cw=W/cols
    for k,x in enumerate(s):
        q,r=divmod(k,per);X=58+q*cw;Y=114+h*(r+.5)
        if r<per-1 and k<len(s)-1: d.line((X,Y,X,Y+h),fill=c,width=14)
        elif k<len(s)-1 or i=='M': d.line((X,Y,X,Y+h/2),fill=c,width=14)
        if (q and not r) or (i=='M' and not k): d.line((X,Y-h/2,X,Y),fill=c,width=14)
        tr=[a for a,_ in stl[x] if a!=i];rr=h*.27;POS.setdefault(i,{})[x]=[round(X/W*100,1),round(Y/W*100,1)]
        d.ellipse((X-rr,Y-rr,X+rr,Y+rr),fill='#fff' if tr else c,outline=c if not tr else INK,width=6)
        room=cw-(X-q*cw)-44-len(tr)*(fs*.95+4)-10;z=fs
        while d.textlength(x,font=f(z))>room and z>18:z-=1
        d.text((X+38,Y),x,font=f(z),fill=INK,anchor='lm');tx=X+38+d.textlength(x,font=f(z))+fs*.62
        for a in tr: badge(d,tx,Y,fs*.44,a,int(fs*.6));tx+=fs*.98
    save(im,i)
if 'lines' not in SKIP:
    for l in L: line(l)
# 全圖：路線走向（示意，不照比例）；只寫轉乘站、終點站和常去的站
P={'H':[('高畑',5,76),('本陣',15,51),('名古屋',26,51),('伏見',37,51),('栄',48,51),('千種',60,51),('今池',67,51),('本山',81,51),('星ヶ丘',89,51),('藤が丘',96,40)],
'M':[('金山',41,75),('上前津',48,65),('栄',48,51),('久屋大通',48,40),('名古屋城',48,30),('黒川',48,20),('平安通',55,14),('大曽根',68,14),('砂田橋',76,20),('本山',81,51),('八事',81,72),('新瑞橋',67,86),('熱田神宮伝馬町',50,86),('金山',41,75)],
'E':[('金山',41,75),('名古屋港',27,93)],
'T':[('上小田井',14,17),('浅間町',30,33),('丸の内',37,40),('伏見',37,51),('大須観音',37,65),('上前津',48,65),('鶴舞',57,65),('御器所',67,65),('八事',81,72),('赤池',95,84)],
'S':[('太閤通',17,58),('名古屋',26,51),('丸の内',37,40),('久屋大通',48,40),('車道',60,40),('今池',67,51),('御器所',67,65),('新瑞橋',67,86),('野並',76,94),('徳重',92,94)],
'K':[('上飯田',55,5),('平安通',55,14)]}
S=2;im=Image.new('RGB',(W*S,W*S),BG);d=ImageDraw.Draw(im)
xy=lambda x,y:((30+x*10.2)*S,(20+y*10.0)*S)
for i in 'MHTSEK':
    p=[xy(x,y) for _,x,y in P[i]];d.line(p,fill=col[i],width=15*S,joint='curve')
    for a in (p[0],p[-1]): d.ellipse((a[0]-7*S,a[1]-7*S,a[0]+7*S,a[1]+7*S),fill=col[i])
# 站名位置：錨點與位移
A={'名古屋':('rb',-4,-16),'伏見':('lt',14,12),'栄':('lt',14,12),'今池':('lb',14,-14),'本山':('lb',14,-14),'久屋大通':('lt',14,12),'丸の内':('lb',4,-18),'上前津':('lb',12,-12),'金山':('rm',-24,0),'平安通':('lt',4,18),'八事':('lb',12,-12),'新瑞橋':('rb',-14,-14),'御器所':('lb',12,-12),
'高畑':('lt',-20,20),'本陣':('rm',-18,-2),'千種':('mt',0,18),'星ヶ丘':('mt',-4,18),'藤が丘':('mb',-20,-18),'名古屋城':('rm',-20,0),'黒川':('rm',-20,0),'大曽根':('mb',10,-16),'砂田橋':('lm',20,0),'熱田神宮伝馬町':('mt',-20,18),'名古屋港':('lm',22,0),'上小田井':('lb',-30,-16),'浅間町':('rm',-20,4),'大須観音':('rm',-20,0),'鶴舞':('mt',0,18),'赤池':('mt',-12,18),'太閤通':('mt',4,18),'車道':('mb',0,-16),'野並':('mt',0,14),'徳重':('mb',0,-16),'上飯田':('lm',20,0)}
seen=set();big={'名古屋','栄','金山','大須観音','名古屋城','伏見','上前津'}
for i in P:
    for n,x,y in P[i]:
        assert n in stl,n
        if n in seen: continue
        seen.add(n);X,Y=xy(x,y);r=(15 if len(stl[n])>1 else 10)*S;d.ellipse((X-r,Y-r,X+r,Y+r),fill='#fff',outline=INK,width=5*S)
for n in seen:
    x,y=next((x,y) for i in P for m,x,y in P[i] if m==n);X,Y=xy(x,y);a,dx,dy=A[n]
    d.text((X+dx*S,Y+dy*S),n,font=f((38 if n in big else 29)*S),fill=INK,anchor=a,stroke_width=5*S,stroke_fill=BG)
for k,l in enumerate(L):
    X=(700)*S;Y=(40+0*k)*S
xs=[(44+(k%2)*150,966+(k//2)*40) for k in range(6)]
for (x,y),l in zip(xs,L):
    badge(d,x*S,y*S,17*S,l[0],22*S);d.text(((x+24)*S,y*S),l[1],font=f(26*S),fill=INK,anchor='lm')
POS['simple']={n:[round(v/(W*S)*100,1) for v in xy(x,y)] for i in P for n,x,y in P[i]}
save(im.resize((W,W),Image.LANCZOS),'simple')

# 完整全圖：每一站都畫。(站名, x, y, 標籤位置, 位移x, 位移y)；沒有站名的是轉彎點
N=1600;R=('lm',22,0);Lf=('rm',-22,0);U=('mb',0,-18);D=('mt',0,18);UL=('rb',-14,-12);UR=('lb',14,-12);DR=('lt',14,12)
Q={'H':[('高畑',120,1170,R),('八田',120,1100,R),('岩塚',120,1030,R),('中村公園',120,960,R),('中村日赤',120,890,R),('本陣',185,825,UL),('亀島',250,760,UL),(330,680),('名古屋',330,680,('rb',-16,-14)),('伏見',490,680,DR),('栄',680,680,DR),('新栄町',785,680,D),('千種',885,680,D),('今池',980,680,UR),('池下',1062,680,D),('覚王山',1146,680,U),('本山',1230,680,DR),('東山公園',1325,680,U),(1385,680),(1430,635),('星ヶ丘',1430,580,R),('一社',1430,510,R),('上社',1430,440,R),('本郷',1430,370,R),('藤が丘',1430,300,R)],
'M':[('金山',590,1050,Lf),(680,960),('東別院',680,940,R),('上前津',680,860,UR),('矢場町',680,770,R),('栄',680,680),('久屋大通',680,520,('rt',-14,12)),('名古屋城',680,455,Lf),('名城公園',680,390,Lf),('黒川',680,325,Lf),('志賀本通',680,260,Lf),('平安通',750,190,DR),('大曽根',880,190,U),('矢田',990,190,U),(1000,190),('砂田橋',1080,270,R),('茶屋ヶ坂',1160,350,R),(1230,420),('自由ヶ丘',1230,520,Lf),('本山',1230,680),('名古屋大学',1230,800,R),('八事日赤',1230,915,R),('八事',1230,1050,UR),('総合リハビリ\nセンター',1165,1115,R),('瑞穂運動場東',1090,1190,R),(1040,1240),('新瑞橋',980,1240,DR),('妙音通',885,1240,D),('堀田',790,1240,U),('熱田神宮\n伝馬町',690,1240,D),(650,1240),(590,1180),('熱田神宮西',590,1175,R),('西高蔵',590,1112,R),('金山',590,1050)],
'E':[('金山',590,1050),('日比野',510,1130,UL),(430,1210),('六番町',430,1215,Lf),('東海通',430,1285,Lf),('港区役所',430,1355,Lf),('築地口',430,1425,Lf),('名古屋港',430,1495,R)],
'T':[('上小田井',350,170,Lf),('庄内緑地公園',350,240,Lf),('庄内通',350,310,Lf),('浄心',350,380,Lf),('浅間町',420,450,Lf),('丸の内',490,520,('rm',-28,0)),('伏見',490,680),('大須観音',490,790,('lm',18,0)),(490,860),('上前津',680,860),('鶴舞',790,860,D),('荒畑',890,860,D),('御器所',980,860,UR),(1040,860),('川名',1090,910,UR),('いりなか',1160,980,Lf),('八事',1230,1050),('塩釜口',1378,1050,U),(1390,1050),(1460,1120),('植田',1460,1165,R),('原',1460,1235,R),('平針',1460,1305,R),('赤池',1460,1375,R)],
'S':[('太閤通',330,780,R),('名古屋',330,680),('国際センター',410,600,UL),('丸の内',490,520),('久屋大通',680,520),('高岳',775,520,U),(820,520),('車道',880,580,UR),('今池',980,680),('吹上',980,770,R),('御器所',980,860),('桜山',980,955,Lf),('瑞穂区役所',980,1050,Lf),('瑞穂運動場西',980,1145,Lf),('新瑞橋',980,1240),('桜本町',980,1310,Lf),('鶴里',980,1375,Lf),('野並',980,1440,Lf),(1040,1500),('鳴子北',1090,1500,U),('相生山',1200,1500,D),('神沢',1300,1500,U),('徳重',1400,1500,D)],
'K':[('上飯田',750,100,R),('平安通',750,190)]}
for l in L: # 每條線的站名和順序要跟網站的資料一樣
    q=[t[0].replace('\n','') for t in Q[l[0]] if isinstance(t[0],str)]
    if l[0]=='M': q=q[:-1]
    assert q==l[3],(l[0],set(q)^set(l[3]))
im=Image.new('RGB',(N*S,N*S),BG);d=ImageDraw.Draw(im);pt=lambda t:((t[1],t[2]) if isinstance(t[0],str) else t)
for i in 'MHTSEK':
    p=[(x*S,y*S) for x,y in map(pt,Q[i])];d.line(p,fill=col[i],width=16*S,joint='curve')
done={}
for i in Q:
    for t in Q[i]:
        if isinstance(t[0],str) and (t[0] not in done or len(t)>3): done[t[0]]=t
for t in done.values():
    n,x,y=t[:3];hub=len(stl[n.replace('\n','')])>1;r=(17 if hub else 10)*S
    d.ellipse((x*S-r,y*S-r,x*S+r,y*S+r),fill='#fff',outline=INK,width=(6 if hub else 4)*S)
for t in done.values():
    n,x,y,(a,dx,dy)=t;hub=len(stl[n.replace('\n','')])>1;k=dict(font=f((38 if hub or n in ('大須観音','名古屋城') else 31)*S),fill=INK,stroke_width=5*S,stroke_fill=BG)
    if hub and a in('lm','rm'): dx=dx*1.3
    if '\n' in n:
        up,lo=n.split('\n');yy=y+dy+(0 if a[1]=='t' else -17);aa=a
        d.text(((x+dx)*S,yy*S),up,anchor=aa,**k);d.text(((x+dx)*S,(yy+34)*S),lo,anchor=aa,**k)
    else: d.text(((x+dx)*S,(y+dy)*S),n,anchor=a,**k)
for k,l in enumerate(L):
    x,y=60,1300+k*48;badge(d,x*S,y*S,20*S,l[0],26*S);d.text(((x+32)*S,y*S),l[1],font=f(30*S),fill=INK,anchor='lm')
save(im.resize((N,N),Image.LANCZOS),'all')
POS['all']={t[0].replace('\n',''):[round(t[1]/N*100,1),round(t[2]/N*100,1)] for t in done.values()}
import json
if 'lines' not in SKIP: json.dump(POS,open(f'{OUT}/pos.json','w'),ensure_ascii=False,separators=(',',':'))
