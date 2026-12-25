import re,subprocess,os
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
def save(im,name):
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
        tr=[a for a,_ in stl[x] if a!=i];rr=h*.27
        d.ellipse((X-rr,Y-rr,X+rr,Y+rr),fill='#fff' if tr else c,outline=c if not tr else INK,width=6)
        room=cw-(X-q*cw)-44-len(tr)*(fs*.95+4)-10;z=fs
        while d.textlength(x,font=f(z))>room and z>18:z-=1
        d.text((X+38,Y),x,font=f(z),fill=INK,anchor='lm');tx=X+38+d.textlength(x,font=f(z))+fs*.62
        for a in tr: badge(d,tx,Y,fs*.44,a,int(fs*.6));tx+=fs*.98
    save(im,i)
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
save(im.resize((W,W),Image.LANCZOS),'all')
