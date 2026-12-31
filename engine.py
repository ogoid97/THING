from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageChops, ImageFilter
from pathlib import Path
from functools import lru_cache
from components import TYPES, kind
from music import Spectrum
import random, math, json, time, os
from weakref import WeakValueDictionary
from math import sin, cos, pi
ROOT=Path(__file__).resolve().parent
SKINS=ROOT/'assets'/'skins'
CLEAR=(0,0,0,0)
def blank(size): return Image.new('RGBA',size,CLEAR)

@lru_cache(None)
def font(n):
    for name in ('consolab.ttf','DejaVuSansMono-Bold.ttf'):
        try: return ImageFont.truetype(name,n)
        except OSError: pass
    return ImageFont.load_default(size=n)

def label(d,xy,s,n,c,anchor='lm'):
    d.text(xy,s,font=font(n),fill=c,anchor=anchor)

def panel(im,box,r,top,bottom,edge):
    x,y,a,b=box
    w,h=a-x,b-y
    mask=Image.new('L',(w,h))
    ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1),r,fill=255)
    grad=ImageOps.colorize(Image.linear_gradient('L').resize((w,h)),top,bottom)
    im.paste(grad,(x,y),mask)
    ImageDraw.Draw(im).rounded_rectangle((x,y,a-1,b-1),r,outline=edge,width=2)

def factory(name,accent,mode):
    path=SKINS/name
    path.mkdir(parents=True,exist_ok=True)
    layout=[]
    def add(id,box,action='none',depth=0):
        layout.append(dict(id=id,box=box,action=action,depth=depth,radius=0,images={}))
    add('Aerial',[345,0,32,89],depth=3)
    add('Shell',[10,44,400,240],depth=5)
    add('LCD',[42,89,240,150],'menu',7)
    add('Dock',[310,96,72,72],'splash',13)
    add('Mode',[310,184,72,42],'settings',11)
    add('USB',[150,270,82,28],'usb',8)
    cfg=dict(accent=accent,mode=mode,scale=1.0,parts=layout,effects={})
    (path/'skin.json').write_text(json.dumps(cfg,indent=2))

def eye(color,visible):
    im=blank((96,96))
    d=ImageDraw.Draw(im)
    d.ellipse((2,2,93,93),fill='#0a1525',outline=color,width=5)
    d.polygon([(15,48),(31,31),(47,26),(65,31),(81,48),(65,65),(47,70),(31,65)],fill=color)
    d.ellipse((32,32,63,63),fill='#091726')
    d.ellipse((42,42,53,53),fill='white')
    if not visible:
        d.line((19,16,76,79),fill='#091726',width=14)
        d.line((19,16,76,79),fill='white',width=6)
    return im

def art(id,color):
    if id=='Display':return eye(color,True)
    im=blank((420,300))
    d=ImageDraw.Draw(im)
    if id=='Shell':
        panel(im,(0,0,400,240),32,'#80868a','#15191c','#111619')
        panel(im,(4,3,396,231),30,'#444a4e','#24272b','#909599')
        panel(im,(12,10,388,222),23,'#32383a','#14181b','#101314')
        for x in range(22,378,5):
            d.line((x,30,x,208),fill='#272d30')
        panel(im,(21,34,283,206),16,'#0b0d0e','#555e61','#090b0d')
        panel(im,(26,39,278,201),11,'#232a2c','#080b0f','#050809')
        label(d,(38,23),'L U S I    /    0 1',12,'#edf3ea')
        for x in range(196,270,7): d.line((x,26,x+4,19),fill=color,width=3)
        for x in (19,380):
            for y in (18,213):
                d.ellipse((x-6,y-6,x+6,y+6),fill='#111517',outline='#676e71')
                d.line((x-3,y+2,x+3,y-2),fill='#aab0af',width=2)
        for x in range(303,374,6): d.rounded_rectangle((x,194,x+3,205),1,fill='#070a0c')
        label(d,(335,38),'IMPACT',11,'#c7cecb','mm')
        label(d,(40,214),'S E R I A L',9,'#858d90')
    elif id=='Aerial':
        panel(im,(6,0,25,68),9,'#586162','#13171b','#101314')
        for y in range(17,44,4): d.line((7,y,23,y),fill='#090c0d',width=2)
        panel(im,(0,33,32,50),5,'#505856','#1a1e21','#111416')
        d.rectangle((6,7,24,10),fill=color)
    elif id=='Dock':
        for r,c in [(36,'#050708'),(33,'#777e80'),(31,'#151616'),(28,'#191c1f'),(26,color)]:
            d.ellipse((36-r,36-r,35+r,35+r),fill=c)
        d.arc((12,11,59,58),202,328,fill='#fff5d5',width=2)
        d.polygon([(32,22),(40,22),(40,35),(48,35),(36,46),(24,35),(32,35)],fill='#181c20')
        d.line((24,49,48,49),fill='#181c20',width=3)
    elif id=='Mode':
        panel(im,(0,0,72,42),12,'#131517','#555d60','#0b0e10')
        panel(im,(4,3,68,36),9,'#575e61','#282d30','#16191b')
        label(d,(36,19),'SET',15,'#edf4ef','mm')
    elif id=='USB':
        panel(im,(0,0,82,28),12,'#777d80','#181e22','#101519')
        d.rounded_rectangle((9,4,72,23),10,fill='#080a0b',outline='#aaaead',width=2)
        d.rounded_rectangle((19,11,62,16),2,fill='#666c71')
    else: return None
    return im.crop((0,0,*dict(Shell=(400,240),Aerial=(32,89),Dock=(72,72),Mode=(72,42),USB=(82,28))[id]))

class Clip:
    """A decoded animation shared by duplicate objects and inspector rebuilds."""
    cache = WeakValueDictionary()

    @classmethod
    def open(cls, path, size):
        key = (path, tuple(size), path.stat().st_mtime_ns)
        cached = cls.cache.get(key)
        if cached is None:
            cached = cls(path, size)
            cls.cache[key] = cached
        return cached

    def __init__(self,path,size):
        self.frames=[]
        self.length=0
        with Image.open(path) as src:
            if src.width*src.height>8000000: raise ValueError('Image too large')
            for i in range(301):
                try: src.seek(i)
                except EOFError: break
                if i==300 or (i+1)*size[0]*size[1]>20000000: raise ValueError('Shorten the GIF or reduce its dimensions')
                self.length+=max(20,src.info.get('duration',100) or 100)/1000
                self.frames.append((self.length,src.convert('RGBA').resize(size,Image.Resampling.LANCZOS)))
    def frame(self,t,once=False):
        if not once: t%=self.length
        return next((im for end,im in self.frames if end>t),self.frames[-1][1])

@lru_cache(40)
def shine(size):
    return Image.radial_gradient('L').resize(size).point(lambda i:int(90*max(0,1-i/175)**3))

def keyed(img,p):
    if not p.get('key'): return img
    ref=Image.new('RGB',img.size,p['key'])
    channels=ImageChops.difference(img.convert('RGB'),ref).split()
    dist=ImageChops.lighter(ImageChops.lighter(*channels[:2]),channels[2])
    keep=dist.point(lambda v: 255 if v>p.get('threshold',26) else 0)
    out=img.copy()
    out.putalpha(ImageChops.multiply(img.getchannel('A'),keep))
    return out

ACTIONS=['splash','settings','apps','follow','usb','skin','sound','volume']
def sculpt(img,p,tilt):
    # Round the actual silhouette. Transparent pixels stay transparent.
    radius=p.get('rounding',0)
    thick=p.get('thickness',0)
    if not (radius or thick):return img,0,0
    mask=img.getchannel('A')
    pad=radius+2
    field=ImageOps.expand(mask,pad,fill=0).filter(ImageFilter.GaussianBlur(max(.7,radius*.48)))
    def crop(x,y):
        return field.crop((pad+x,pad+y,pad+x+img.width,pad+y+img.height))
    if radius:
        mask=ImageChops.darker(mask,crop(0,0).point(lambda i: (i-113)*9))
    # A bevel lit from the cursor. Sample the gradient of the smoothed mask.
    dx=round((.45-tilt[0])*max(1,radius*.4))
    dy=round((.68-tilt[1])*max(1,radius*.4))
    slope=ImageChops.subtract(crop(dx,dy),crop(-dx,-dy),1,128)
    face=Image.composite(Image.new('RGBA',img.size,'#ffffff'),img,slope.point(lambda i:(i-128)*1.25))
    face=Image.composite(Image.new('RGBA',img.size,'#090720'),face,slope.point(lambda i:(128-i)*.95))
    face.putalpha(mask)
    if not thick:return face,0,0
    sx,sy=round(thick*(.27-tilt[0]*.85)),round(thick*(.65-tilt[1]*.6))
    ox,oy=min(0,sx),min(0,sy)
    side=Image.blend(img,Image.new('RGBA',img.size,'#110f29'),.43)
    side.putalpha(mask)
    out=blank((img.width+abs(sx),img.height+abs(sy)))
    n=max(1,abs(sx),abs(sy))
    for j in range(n,0,-1):
        out.alpha_composite(side,(round(j*sx/n)-ox,round(j*sy/n)-oy))
    out.alpha_composite(face,(-ox,-oy))
    return out,ox,oy

class Parts:
    def __init__(self,path,cfg=None):
        self.path=path
        self.cfg=cfg or json.loads((path/'skin.json').read_text())
        self.items=self.cfg['parts']
        self.spectrum=Spectrum()
        self.system_level=0.0
        self.placements={}
        self.hits=[]
        self.matrix=(1,0,0,0,1,0,0,0)
        self.cfg.setdefault('volume',55)
        self.cfg.setdefault('rows',5)
        self.cfg.setdefault('menu',ACTIONS.copy())
        self.cfg.setdefault('sounds',{})
        self.page=0
        self.color=self.cfg['accent']
        self.clips={}
        self.base={}
        for p in self.items:
            self.base[p['id']]=art(p['id'],self.color)
            if p.get('texture'):self.load(p['id'],'texture',p['texture'],tuple(p['box'][2:]))
            for state,file in p['images'].items():
                self.load(p['id'],state,file,tuple(p['box'][2:]))
        for state,file in self.cfg['effects'].items():
            self.load('@',state,file,(940,700))
    def load(self,id,state,file,size):
        base=ROOT/'assets' if str(file).startswith('library/') else self.path
        f=(base/file).resolve()
        if not f.is_relative_to(base.resolve()): raise ValueError('Use local skin assets')
        self.clips[id,state] = Clip.open(f,size)
    def save(self):
        tmp=self.path/'skin.tmp'
        tmp.write_text(json.dumps(self.cfg,indent=2))
        tmp.replace(self.path/'skin.json')
    def screen(self,rows,status,t):
        im=Image.new('RGBA',(240,150),'#0a161a')
        d=ImageDraw.Draw(im)
        for y in range(0,150,3): d.line((0,y,240,y),fill='#101f23')
        n=self.cfg['rows']
        self.page%=math.ceil(len(rows)/n)
        label(d,(10,15),self.path.name.upper()[:11],13,self.color)
        label(d,(124,15),f'{self.page+1}/{math.ceil(len(rows)/n)} >',12,'#cee5ec','mm')
        label(d,(229,15),status,11,'#a7c7c6','rm')
        step=120/n
        for i,s in enumerate(rows[self.page*n:self.page*n+n]):
            y=30+step*i
            mid=y+step/2-1
            d.rounded_rectangle((7,y,232,y+step-2),5,fill=self.color if i==0 else '#1a2c31')
            label(d,(15,mid),s[:25],min(14,int(step-5)),'#091214' if not i else '#d3e6e2')
            label(d,(220,mid),'>',13,'#081314' if not i else self.color,'mm')
        return im
    def visible(self):
        return 'LCD' in self.base and not self.cfg.get('lcd_hidden',False)
    def toggle_display(self):
        if 'LCD' not in self.base:
            x,y,w,h=self.items[0]['box']
            a,b=min(214,w),min(125,h)
            self.items.append(dict(id='LCD',action='menu',box=[x+(w-a)//2,y+(h-b)//2,a,b],depth=12,radius=14,images={}))
            self.base['LCD']=None
            self.cfg['lcd_hidden']=False
        else:self.cfg['lcd_hidden']=not self.cfg.get('lcd_hidden',False)
    def bounds(self):
        if not self.cfg.get('freeform'):return 0,0,420,300
        rects=[]
        for p in self.items:
            x,y,w,h=p['box']
            pad=abs(p['depth'])+math.ceil(1.3*p.get('thickness',0))+10
            k=p.get('scale',100)+(p.get('pulse',15) if p.get('react') else 0)
            if p.get('react'):pad+=abs(p.get('dz',0))
            px=pad+p.get('orbit_x',0)+math.ceil(max(0,k-100)*w/200)
            py=pad+p.get('orbit_y',0)+math.ceil(max(0,k-100)*h/200)
            if p.get('react'):
                px+=abs(p.get('dx',0))
                py+=abs(p.get('dy',0))
            rects.append((x-px,y-py,x+w+px,y+h+py))
        x,y=min(r[0] for r in rects),min(r[1] for r in rects)
        return x,y,max(r[2] for r in rects)-x,max(r[3] for r in rects)-y
    def draw(self,t,tilt,rows,state,usb,age,pressed=''):
        left,top,W,H=self.bounds()
        im=blank((W,H))
        self.hits=[]
        self.placements={}
        objects=[TYPES[kind(p)](p,self.spectrum,t) for p in self.items]
        for obj in sorted(objects,key=lambda item:item.z):
            p=obj.data
            id=p['id']
            if id=='LCD' and not self.visible():continue
            x,y,w,h=obj.box()
            z=obj.z
            x-=left
            y-=top
            x+=round(tilt[0]*z)
            y+=round(tilt[1]*z)+(3 if id==pressed else 0)
            key=usb if p['action']=='usb' and (id,usb) in self.clips else state
            if p['action']=='display' and not self.visible() and (id,'hidden') in self.clips:key='hidden'
            if p['action']=='follow' and not getattr(self,'follow',True) and (id,'paused') in self.clips:key='paused'
            clip=self.clips.get((id,key),self.clips.get((id,'idle')))
            img=eye(self.color,self.visible()) if id=='Display' else self.base[id]
            if clip: img=clip.frame(age if key in ('impact','lift') else t)
            if img is not None:
                img=keyed(img,p)
                if p.get('tint'):
                    shade=ImageOps.colorize(img.convert('L'),'#081024',p['tint']).convert('RGBA')
                    shade.putalpha(img.getchannel('A'))
                    img=Image.blend(img,shade,.78)
            if id=='LCD':
                lcd=self.screen(rows,usb.upper(),t)
                if clip: lcd=Image.blend(lcd,Image.alpha_composite(lcd,img.resize(lcd.size)),.32)
                if clip and p.get('key'): lcd.putalpha(img.resize(lcd.size).getchannel('A'))
                img=lcd
            if img is None and kind(p)=='visualizer':img=blank((w,h))
            if img is None: continue
            if img.size!=(w,h):img=img.resize((w,h),Image.Resampling.BILINEAR)
            tex=self.clips.get((id,'texture'))
            img=obj.surface(img,tex.frame(t) if tex else None)
            self.placements[id]=(x,y,w,h)
            if p['radius']:
                mask=Image.new('L',(w,h))
                ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1),p['radius'],fill=255)
                img=img.copy()
                img.putalpha(ImageChops.multiply(img.getchannel('A'),mask))
            img,ox,oy=sculpt(img,p,tilt)
            im.alpha_composite(img,(x+ox,y+oy))
            self.hits.append((p,(x+ox,y+oy,*img.size),img,oy,h))
            if id=='USB' and usb!='offline' and not clip:
                c={'busy':'#ffb647','error':'#ff4666'}.get(usb,'#5bfcca')
                ImageDraw.Draw(im).ellipse((x+8,y+9,x+16,y+17),fill=c)
        light=blank(im.size)
        cx,cy=W/2,H/2
        light.paste('#fff8e4',(int(cx+tilt[0]*cx*.86-250),int(cy+tilt[1]*cy*.86-250),int(cx+tilt[0]*cx*.86-250)+500,int(cy+tilt[1]*cy*.86-250)+500),shine((500,500)))
        light.putalpha(ImageChops.multiply(light.getchannel('A'),im.getchannel('A')))
        im=Image.alpha_composite(im,light)
        # Pillow samples from output to input. Use the same projection for clicks.
        u,v=tilt
        g,h=.0441*u/cx,.0435*v/cy
        a,b,d,e=1+.048*u*u,.028*u*v,.021*u*v,1+.065*v*v
        q=1-cx*g-cy*h
        self.matrix=((a+cx*g)/q,(b+cx*h)/q,(cx*q-cx*a-cy*b)/q,
                     (d+cy*g)/q,(e+cy*h)/q,(cy*q-cx*d-cy*e)/q,g/q,h/q)
        if u==0 and v==0:return im
        return im.transform(im.size,Image.Transform.PERSPECTIVE,self.matrix,Image.Resampling.BILINEAR)
    def hit(self,x,y):
        A,B,C,D,E,F,G,H=self.matrix
        den=G*x+H*y+1
        x,y=int((A*x+B*y+C)/den),int((D*x+E*y+F)/den)
        for p,(a,b,w,h),im,oy,fh in reversed(self.hits):
            if a<=x<a+w and b<=y<b+h and im.getpixel((x-a,y-b))[3]>0:
                ly=min(149.99,max(0,(y-b+oy)*150/fh))
                n=self.cfg['rows']
                return p,-1 if ly<30 else self.page*n+int((ly-30)*n/120)
        return None,-1

@lru_cache(2)
def tracks(mode):
    rng=random.Random(44)
    out=[]
    for i in range(24):
        a=i*pi/12+rng.uniform(-.11,.11)
        pts=[(470,350)]
        for j in range(rng.randint(9,15)):
            x,y=pts[-1]
            b=a+rng.uniform(-.57,.57)
            if mode=='pcb': b=round(b*4/pi)*pi/4
            pts.append((round(x+cos(b)*29),round(y+sin(b)*25)))
        out.append(pts)
        if mode!='pcb':
            for j in (5,8):
                sub=[pts[j]]
                for k in range(4):
                    x,y=sub[-1]
                    b=a+rng.uniform(.25,1.35)
                    sub.append((x+int(cos(b)*17),y+int(sin(b)*16)))
                out.append(sub)
    return out

class Master:
    def __init__(self,path):
        self.parts=Parts(path)
        self.state='free'
        self.since=0
        self.page='home'
        self.index=0
        self.usb='offline'
        self.follow=self.parts.cfg.get("follow",True)
        self.pressed=''
        self.until=0
    def splash(self,t):
        if self.state in ('free','locked'):
            self.state='lift' if self.state=='locked' else 'drop'
            self.since=t
            self.page='home'
    def advance(self,t):
        age=t-self.since
        if self.state=='drop' and age>=.46:
            self.state='impact'
            self.since+=.46
        if self.state in ('impact','lift'):
            fx=None if self.parts.cfg.get('builtin') else self.parts.clips.get(('@',self.state))
            duration=max(.88,fx.length if fx else 0)
            if t-self.since>=duration:
                self.state='locked' if self.state=='impact' else 'free'
                self.since=t
    def rows(self):
        names=dict(splash={'free':'Splash to desktop','drop':'Descending','impact':'Seating...','locked':'Lift from desktop','lift':'Releasing...'}[self.state],settings='Skin studio',apps='Apps / Firmware',follow='Follow cursor  '+('ON' if self.follow else 'OFF'),usb='USB  /  '+self.usb.upper(),skin='Next skin',sound='Sound settings',volume='Volume   '+str(self.parts.cfg['volume'])+'%')
        return [names[k] for k in self.parts.cfg['menu']]
    def render(self,t,tilt=(0,0)):
        self.advance(t)
        age=t-self.since
        if self.state=='locked': tilt=tuple(v*.26 for v in tilt)
        self.parts.follow=self.follow
        im=self.parts.draw(t,tilt,self.rows(),self.state,self.usb,age,self.pressed if t<self.until else '')
        k,dy=1,0
        if self.state=='drop':
            v=sin(pi*(age/.46)**1.75)
            k+=.16*v
            dy=-49*v
        if self.state=='impact':
            k-=.08*math.exp(-age*10)*sin(34*age)
            dy=11*math.exp(-age*9)*sin(55*age)
        if self.state=='lift':
            v=sin(pi*min(1,age/.85))
            k+=.14*v
            dy=-52*v
        return im,k,round(dy)
    def effects(self,t,cursor):
        layer=blank((940,700))
        if self.state in ('free','drop'): return layer
        age=t-self.since
        clip=None if self.parts.cfg.get('builtin') else self.parts.clips.get(('@',self.state))
        splash=None
        if clip:
            if self.state!='impact' or not self.parts.cfg.get('blend_splash'):return clip.frame(age,self.state!='locked')
            splash=clip.frame(age,True)
            blend=min(1,max(0,(clip.length-age)/.38))
            if blend<1:
                splash=splash.copy()
                splash.putalpha(splash.getchannel('A').point(lambda v:v*blend))
        f=min(1,age*2.7) if self.state=='impact' else max(0,1-age*1.7) if self.state=='lift' else 1
        if not f: return layer
        d=ImageDraw.Draw(layer)
        col=self.parts.color
        pcb=self.parts.cfg['mode']=='pcb'
        for i,path in enumerate(tracks(self.parts.cfg['mode'])):
            if len(path)<6 and f<.6: continue
            pts=path[:1+int((len(path)-1)*f)]
            if len(pts)<2: continue
            d.line(pts,fill='#0a1119',width=6 if pcb else 4)
            d.line(pts,fill=col+'99',width=2 if pcb else 1)
            x,y=pts[-1]
            if pcb: d.ellipse((x-5,y-5,x+5,y+5),fill='#151a21',outline=col,width=2)
            for j,(x,y) in enumerate(pts[1:],1):
                if math.dist((x,y),cursor)<85 or (j+i*3-int(t*11))%19==0:
                    d.line([pts[j-1],(x,y)],fill=col,width=3)
                    d.line([pts[j-1],(x,y)],fill='#fffde6',width=1)
        if self.state=='impact' and age<.52:
            r=int(90+age*700)
            d.ellipse((470-r,350-r,470+r,350+r),outline=col+('%02x'%int(255*(1-age/.52))),width=3)
            for i in range(62):
                a=i*2.4
                s=(i%7+5)*77
                x=470+cos(a)*(100+s*age)
                y=350+sin(a)*(90+s*age)+240*age*age
                d.line((x,y,x+cos(a)*11,y+sin(a)*11),fill=col,width=2)
        glow=layer.resize((235,175)).filter(ImageFilter.GaussianBlur(2)).resize(layer.size)
        result=Image.alpha_composite(glow,layer)
        if splash is not None:
            result.putalpha(result.getchannel('A').point(lambda v:v*(1-blend)))
            result.alpha_composite(splash)
        return result
