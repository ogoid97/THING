from engine import *
import firmware
import shutil,uuid
from inspector import StudioWindow
from widgets import QMessageBox,ask as ask_text,confirm,choose,pickcolour
TABS=['Parts','Form','Key','Menu','Audio','Skin','Apps']
EVENTS=['select','impact','lift','online','busy','ok','error','part']
STATES='idle free drop impact locked lift offline online busy ok error hidden paused'.split()
WHITE='#eaf2fe'
DIM='#a4b3cc'
BG='#101521'
class Studio:
    def __init__(self,host):
        self.host=host
        self.win=None
        self.tab='Parts'
        self.state='idle'
        self.event='select'
        self.key_target='art'
        self.entry='splash'
        self.chip='esp32'
        self.offset=''
        self.bin=None
        self.msg=''
    @property
    def m(self):return self.host.m
    @property
    def parts(self):return self.m.parts
    @property
    def cfg(self):return self.parts.cfg
    @property
    def part(self):return self.parts.items[self.m.index]
    def open(self,tab):
        self.tab=tab
        if self.win is None:self.win=StudioWindow(self)
        self.win.go(tab)
        self.win.showNormal()
        self.win.raise_()
        self.win.activateWindow()
    def close(self):
        if self.win:self.win.close()
    def call(self,fn,*args):
        try:fn(*args)
        except Exception as e:
            QMessageBox.warning(self.win,'THING',str(e))
    def commit(self,rebuild=False):
        path=self.parts.path
        if rebuild:
            # Validate the new dimensions before replacing the saved skin.
            try:
                new=Parts(path,json.loads(json.dumps(self.cfg)))
                new.save()
                new.spectrum=self.m.parts.spectrum
                self.m.parts=new
            except Exception:
                self.m.parts=Parts(path)
                self.m.index=0
                raise
        else:self.parts.save()
    def soundname(self):
        if self.event=='part':return self.part.get('sound','Default select')
        return self.cfg['sounds'].get(self.event,self.event+'.wav')
    def act(self,k):
        p=self.part
        cfg=self.cfg
        h=self.host
        path=self.parts.path
        self.msg=''
        def ask(title,body):return ask_text(self.win,title,body)
        def pick(types):return choose(self.win,types)
        def cycle(v,ls):return ls[(ls.index(v)+1)%len(ls)] if v in ls else ls[0]
        if k.startswith('tab'): self.tab=k[3:];return
        kk='tkey' if self.key_target=='texture' else 'key'
        if k=='target':self.key_target='art' if self.key_target=='texture' else 'texture';return
        if k in ('prev','next'):
            self.key_target='art'
            self.m.index=(self.m.index+(1 if k=='next' else -1))%len(self.parts.items)
            self.state='idle'
            return
        if k=='state':self.state=cycle(self.state,STATES);return
        if k=='display':self.parts.toggle_display()
        elif k=='free':
            if cfg.get('freeform') and any(v['box'][0]<0 or v['box'][1]<0 or v['box'][0]+v['box'][2]>420 or v['box'][1]+v['box'][3]>300 for v in self.parts.items):
                raise ValueError('This layout extends beyond 420 × 300. Keep automatic bounds or move the parts inside first.')
            cfg['freeform']=not cfg.get('freeform')
        elif k=='lcd':
            cfg['lcd_hidden']=False
            if 'LCD' in self.parts.base:
                if len(self.parts.items)==1: raise ValueError('Add another part first')
                self.parts.items=[obj for obj in self.parts.items if obj['id']!='LCD']
                cfg['parts']=self.parts.items
                self.m.index=0
            else:
                cfg['freeform']=True
                self.parts.items.append(dict(id='LCD',action='menu',box=[40,320,240,150],depth=12,radius=14,images={}))
                self.m.index=len(self.parts.items)-1
            return self.commit(True)
        elif k=='newform':
            f=pick('*.gif *.png')
            if not f:return
            name=(ask('Create a skin','New skin name') or '').strip()
            if not name:return
            if len(name)>32 or not name.replace(' ','').isalnum():raise ValueError('Use letters, digits and spaces')
            dest=SKINS/name
            with Image.open(f) as src:
                ratio=min(400/src.width,320/src.height)
                w,b=max(1,round(src.width*ratio)),max(1,round(src.height*ratio))
            Clip(f,(w,b))
            dest.mkdir()
            file='body/art'+Path(f).suffix.lower()
            (dest/'body').mkdir()
            shutil.copyfile(f,dest/file)
            body=dict(id='Body',box=[0,0,w,b],depth=0,action='none',radius=0,images={'idle':file})
            data=dict(accent=cfg['accent'],mode='pcb',scale=1,parts=[body],effects={},freeform=True)
            (dest/'skin.json').write_text(json.dumps(data,indent=2))
            h.skins.append(dest)
            h.switch(dest)
            self.tab='Key'
            return
        elif k=='action' and p['id']!='LCD':p['action']=cycle(p['action'],['none','display']+ACTIONS)
        elif k=='remove':
            if len(self.parts.items)==1:raise ValueError('Keep one part or create a new form.')
            if not confirm(self.win,'Remove part',p['id']+'?'):return
            self.parts.items.pop(self.m.index)
            self.m.index=0
            return self.commit(True)
        elif k in ('art','add') or k.startswith('fx'):
            if k=='add':
                name=ask('Add part','Unique name')
                if not name:return
                if name in self.parts.base or name in ('@','LCD'):raise ValueError('Choose a different name')
            f=pick('*.gif *.png')
            if not f:return
            file=uuid.uuid4().hex[:12]+Path(f).suffix.lower()
            folder='effects' if k.startswith('fx') else 'imports'
            (path/folder).mkdir(exist_ok=True)
            file=folder+'/'+file
            shutil.copyfile(f,path/file)
            if k=='add':
                with Image.open(f) as src:
                    w,b=ImageOps.contain(src,(160,100)).size
                self.parts.items.append(dict(id=name,box=[115,16,w,b],depth=15,radius=0,images={'idle':file},action='none'))
                self.m.index=len(self.parts.items)-1
                self.state='idle'
            elif k=='art':p['images'][self.state]=file
            else:
                cfg['effects'][k[2:]]=file
                cfg['builtin']=False
                if k=='fximpact':cfg['blend_splash']=False
            return self.commit(True)
        elif k=='clear':
            if self.state=='idle' and self.parts.base[p['id']] is None and p['id']!='LCD':raise ValueError('Replace the idle image or remove this part')
            p['images'].pop(self.state,None)
            return self.commit(True)
        elif k=='toggle':
            if p.get(kk):p['last_'+kk]=p[kk];p[kk]=None
            else:p[kk]=p.get('last_'+kk,'#00ff00')
        elif k=='untint':p.pop('tint',None)
        elif k=='ink':
            col=pickcolour(self.win,p.get('ink','#66ffb3'),'Bar colour')
            if col:p['ink']=col
        elif k=='tint':
            col=pickcolour(self.win,p.get('tint',cfg['accent']),'Part tint')
            if col:p['tint']=col
        elif k in ('colour','accent'):
            col=pickcolour(self.win,(p.get(kk) or '#00ff00') if k=='colour' else cfg['accent'],'Remove colour' if k=='colour' else 'Accent colour')
            if not col:return
            if k=='colour':p[kk]=col
            else:cfg['accent']=col;self.parts.color=col;return self.commit(True)
        elif k.startswith('entry'):self.entry=k[5:]
        elif k in ('up','down','show'):
            menu=cfg['menu']
            if k=='show':
                if self.entry not in menu:menu.append(self.entry)
                elif len(menu)>1:menu.remove(self.entry)
            elif self.entry in menu:
                i=menu.index(self.entry)
                menu.insert(max(0,i+(1 if k=='down' else -1)),menu.pop(i))
            self.parts.page=0
        elif k.startswith('event'):self.event=k[5:]
        elif k in ('audio','reset','play'):
            obj,key=(p,'sound') if self.event=='part' else (cfg['sounds'],self.event)
            if k=='reset':obj.pop(key,None)
            if k=='audio':
                f=pick('*.wav *.mp3')
                if not f:return
                file=uuid.uuid4().hex[:10]+'_'+Path(f).name
                (path/'sounds').mkdir(exist_ok=True)
                file='sounds/'+file
                shutil.copyfile(f,path/file)
                h.play('select',file,True)
                obj[key]=file
            if k=='play':h.play('select' if self.event=='part' else self.event,obj.get(key),True)
        elif k=='skin':return h.switch()
        elif k=='duplicate':
            name=ask('Duplicate','New folder name (letters, digits, spaces)')
            if not name:return
            if not name.replace(' ','').isalnum() or len(name)>32:raise ValueError('Invalid folder name')
            dest=SKINS/name.strip()
            shutil.copytree(path,dest)
            h.skins.append(dest)
            return h.switch(dest)
        elif k=='mode':
            if cfg['effects'] and not cfg.get('builtin'):cfg.update(builtin=True,mode='crack')
            elif cfg['mode']=='crack':cfg.update(builtin=True,mode='pcb')
            elif cfg['effects']:cfg['builtin']=False
            else:cfg['mode']='crack'
        elif k.startswith('default'):
            cfg['effects'].pop(k[7:],None)
            return self.commit(True)
        elif k=='follow':self.m.follow=not self.m.follow;cfg['follow']=self.m.follow;self.parts.follow=self.m.follow
        elif self.tab=='Apps':
            if h.job.active:return
            shelf=ROOT/'Apps'
            shelf.mkdir(exist_ok=True)
            if k=='binary':
                f=pick('*.bin')
                if not f:return
                if Path(f).stat().st_size>32*1024**2:raise ValueError('Over 32 MiB')
                dest=shelf/Path(f).name
                if dest.exists() and dest.resolve()!=Path(f).resolve():dest=shelf/(uuid.uuid4().hex[:6]+'_'+dest.name)
                if Path(f).resolve()!=dest.resolve():shutil.copyfile(f,dest)
                self.bin=dest
                self.offset=''
            if k=='cycle':
                ls=sorted(shelf.glob('*.bin'))
                self.bin=cycle(self.bin,ls) if ls else None
                self.offset=''
            if k=='chip':self.chip=cycle(self.chip,list(firmware.CHIPS));self.offset=''
            if k=='port':
                ports=list(h.hw.ports)
                if not ports:raise ValueError('No serial port detected')
                h.port=cycle(h.port,ports)
                h.save()
            if k=='offset':self.offset=(ask('Image offset','Hexadecimal offset specified by your build') or '').strip()
            if k=='flash':
                if not self.bin or h.port not in h.hw.ports:raise ValueError('Select a binary and a connected serial port')
                identity=h.hw.ids.get(h.port)
                data=self.bin.read_bytes()
                args,digest=firmware.plan(data,h.port,self.chip,self.offset)
                question=f'{self.bin.name}\n{self.chip}   {h.port}   {h.hw.ports[h.port]}\nOffset {self.offset}    {len(data):,} bytes\nSHA256 {digest}\n\nCheck your board, backup and partition layout. Writing overwrites overlapping sectors. Continue?'
                if confirm(self.win,'Confirm firmware write',question):
                    if identity!=h.hw.ids.get(h.port) or not h.hw.same_port(h.port):raise ValueError('Port changed. Refresh and review the board again.')
                    (ROOT/'flash.log').write_text(question+'\n',encoding='utf8')
                    h.job.start(args,data)
        self.commit()
