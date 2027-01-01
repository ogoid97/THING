"""Studio window. The preview and the inspector use the same selected record."""
import copy
import math
import shutil
from PyQt5.QtWidgets import QFileDialog
import time
from pathlib import Path
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
                             QCheckBox, QPushButton, QScrollArea, QSlider, QFrame)
from PIL import Image, ImageDraw, ImageOps

from engine import ACTIONS, ROOT, art
from components import TYPES, kind
from music import BANDS
from widgets import pix, choose, pickcolour

LIBRARY = ROOT / 'assets' / 'library'
STYLE = """
QWidget {background:#0d1421;color:#dfeafa;font:13px 'DejaVu Sans'}
QLabel#heading {font-size:16px;font-weight:bold;color:#6ee8d9;padding:5px 0}
QPushButton, QComboBox {background:#1e2c42;border:1px solid #33435a;border-radius:6px;padding:7px}
QPushButton:hover, QComboBox:hover {background:#304564}
QPushButton:checked {background:#6ee8d9;color:#081526}
QSlider::groove:horizontal {height:5px;background:#283d54}
QSlider::sub-page:horizontal {background:#59ddca}
QSlider::handle:horizontal {background:#efffff;width:14px;margin:-5px 0;border-radius:6px}
QScrollBar:vertical {background:#132034;width:13px}
QScrollBar::handle:vertical {background:#52728b;border-radius:6px;min-height:32px}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0}
"""


class Preview(QLabel):
    def __init__(self, editor):
        super().__init__()
        self.ui = editor
        self.setMinimumSize(320, 300)
        from PyQt5.QtWidgets import QSizePolicy
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.setAlignment(Qt.AlignCenter)
        self.drag_point = None
        self.points = []
        self.setCursor(Qt.CrossCursor)

    def render_device(self):
        studio = self.ui.s
        # The preview must not overwrite the desktop's perspective hit map.
        self.model = copy.copy(studio.parts)
        self.model.follow = studio.m.follow
        now = time.monotonic()
        model = self.model
        image = model.draw(now, (0, 0), studio.m.rows(), studio.m.state,
                           studio.m.usb, now - studio.m.since)
        frame = Image.new('RGBA', (self.width(), self.height()), '#131f31')
        pen = ImageDraw.Draw(frame)
        for x in range(10, frame.width, 22):
            for y in range(10, frame.height, 22):
                pen.point((x,y), '#385069')
        displayed = ImageOps.contain(image, (frame.width-24, frame.height-24), Image.Resampling.BILINEAR)
        self.ratio = displayed.width / image.width
        self.left = (frame.width-displayed.width)//2
        self.top = (frame.height-displayed.height)//2
        frame.alpha_composite(displayed, (self.left, self.top))
        box = model.placements.get(studio.part['id'])
        self.points = []
        if box:
            x,y,w,h = box
            a,b = self.left + self.ratio*x, self.top + self.ratio*y
            self.rect_px = (a,b,w*self.ratio,h*self.ratio)
            pen.rectangle((a,b,a+w*self.ratio,b+h*self.ratio),outline='#5bd8cb',width=1)
            for i,(u,v,_) in enumerate(studio.part.get('points',[])):
                point=(a+u*w*self.ratio,b+v*h*self.ratio)
                self.points.append(point)
            if self.points:
                pen.line(self.points+[self.points[0]],'#83fff5',2)
                for i,(u,v) in enumerate(self.points):
                    pen.ellipse((u-6,v-6,u+6,v+6),fill='#ffc83d' if self.ui.vertex==i else '#eafffc',outline='#112333')
        self.setPixmap(pix(frame))

    def mousePressEvent(self,event):
        x,y = event.x(), event.y()
        for i,point in enumerate(self.points):
            if math.dist((x,y), point)<11:
                self.drag_point = self.ui.vertex = i
                return
        if not hasattr(self,'model'):
            return
        part,_ = self.model.hit(int((x-self.left)/self.ratio),int((y-self.top)/self.ratio))
        if part in self.ui.s.parts.items:
            self.ui.select_part(self.ui.s.parts.items.index(part))

    def mouseMoveEvent(self,event):
        if self.drag_point is None:
            return
        x,y,w,h = self.rect_px
        vertex = self.ui.s.part['points'][self.drag_point]
        vertex[:2] = [min(1,max(0,(event.x()-x)/w)), min(1,max(0,(event.y()-y)/h))]
        self.render_device()

    def mouseReleaseEvent(self,event):
        if self.drag_point is not None:
            self.drag_point = None
            self.ui.s.parts.save()
            self.ui.rebuild()


class Source(QLabel):
    """Sample source pixels before the chroma key is applied."""
    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        s = editor.s
        key = s.part['id']
        self.name = 'tkey' if s.key_target == 'texture' else 'key'
        if self.name == 'tkey':
            clip = s.parts.clips.get((key,'texture'))
            im = clip.frame(time.monotonic()) if clip else Image.new('RGBA',(340,145),'#101a28')
        else:
            clip = s.parts.clips.get((key,s.state),s.parts.clips.get((key,'idle')))
            im = clip.frame(time.monotonic()) if clip else s.parts.base.get(key)
            if im is None and kind(s.part) == 'visualizer':
                im = self.visualizer_preview(s)
            if im is None:
                im = s.parts.screen(s.m.rows(), s.m.usb, 0)
        self.image = ImageOps.contain(im,(340,145),Image.Resampling.NEAREST)
        self.setFixedSize(*self.image.size)
        self.setPixmap(pix(self.image))
        self.setCursor(Qt.CrossCursor)

    @staticmethod
    def visualizer_preview(s):
        # Full bars so every colour of the visualizer can be sampled, even when no music plays.
        import numpy as np
        from music import Spectrum
        from engine import keyed
        spectrum = Spectrum()
        spectrum.bars = np.full(32, .8)
        spectrum.wave = np.sin(np.arange(128) / 5)
        spectrum.levels.update(bass=.8, mid=.8, treble=.8, level=.8)
        part = dict(s.part, key=None, react=False)
        w, h = part['box'][2:]
        texture = s.parts.clips.get((part['id'], 'texture'))
        frame = keyed(texture.frame(time.monotonic()), part, 'tkey', 'tthreshold') if texture else None
        return TYPES['visualizer'](part, spectrum, time.monotonic()).surface(Image.new('RGBA', (w, h)), frame)

    def mousePressEvent(self,e):
        self.editor.s.part[self.name]='#%02x%02x%02x' % self.image.getpixel((e.x(),e.y()))[:3]
        self.editor.s.parts.save()
        self.editor.rebuild()


class StudioWindow(QWidget):
    sections = ['Parts','Form','Key','Menu','Audio','Skin','Apps']

    def __init__(self, controller):
        super().__init__()
        self.s = controller
        self.vertex = 0
        self.setWindowTitle('THING   /   Material Studio')
        self.setStyleSheet(STYLE)
        self.resize(1060, 710)
        self.setMinimumSize(875, 530)
        self.setAttribute(Qt.WA_DeleteOnClose)
        root = QVBoxLayout(self)
        root.setContentsMargins(18,16,18,16)
        nav = QHBoxLayout()
        root.addLayout(nav)
        title = QLabel('T H I N G   /   Studio    ')
        title.setObjectName('heading')
        nav.addWidget(title)
        self.tabs = {}
        for name in self.sections:
            b = QPushButton(name)
            b.setCheckable(True)
            b.clicked.connect(lambda _,n=name:self.go(n))
            nav.addWidget(b)
            self.tabs[name] = b
        split = QHBoxLayout()
        root.addLayout(split,1)
        left = QVBoxLayout()
        split.addLayout(left, 6)
        self.device = QComboBox()
        self.device.activated.connect(lambda i:self.safe(self.switch_device,i))
        left.addWidget(self.device)
        self.preview = Preview(self)
        left.addWidget(self.preview,1)
        self.selection = QComboBox()
        self.selection.activated.connect(self.select_part)
        left.addWidget(self.selection)
        bar = QHBoxLayout()
        left.addLayout(bar)
        self.type_box = QComboBox()
        self.type_box.addItems(list(TYPES))
        bar.addWidget(self.type_box,1)
        for title,fn in [('+ Add',self.add_part),('Remove',lambda:self.action('remove'))]:
            b=QPushButton(title)
            b.clicked.connect(lambda _,f=fn:self.safe(f))
            bar.addWidget(b)
        self.status=QLabel()
        left.addWidget(self.status)
        self.scroll=QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.scroll.setMinimumWidth(425)
        split.addWidget(self.scroll,5)
        self.pending_save=QTimer(self)
        self.pending_save.setSingleShot(True)
        self.pending_save.timeout.connect(self.s.parts.save)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(83)

    def safe(self, fn, *args):
        self.s.call(fn,*args)

    def go(self,tab):
        self.flush()
        self.s.tab=tab
        self.rebuild(True)

    def switch_device(self,i):
        self.flush()
        self.s.host.switch(self.s.host.skins[i])
        self.vertex=0
        self.go('Parts')

    def select_part(self,i):
        self.flush()
        self.s.m.index = i
        self.s.state='idle'
        self.s.key_target='art'
        self.vertex=0
        self.go('Parts')

    def refresh(self):
        if self.isMinimized():return
        if self.current is not self.s.parts:
            self.rebuild()
            return
        self.preview.render_device()
        h=self.s.host
        track=h.player.path.name if h.player.path else 'No track'
        self.status.setText(f'{track[:26]}    •    {h.job.status[-26:]}    •    {self.s.m.usb}')
        if self.s.tab=='Apps':
            self.job_label.setText(h.job.status[-90:])

    def rebuild(self,top=False):
        pos=0 if top else self.scroll.verticalScrollBar().value()
        self.current=self.s.parts
        self.pending_save.timeout.disconnect()
        self.pending_save.timeout.connect(self.current.save)
        s=self.s
        self.device.clear()
        self.device.addItems([f'Device    /    {p.name}' for p in s.host.skins])
        self.device.setCurrentIndex(s.host.skins.index(s.parts.path))
        self.selection.clear()
        self.selection.addItems([f"{p['id']}     /     {kind(p)}" for p in s.parts.items])
        self.selection.setCurrentIndex(s.m.index)
        for k,b in self.tabs.items():
            b.setChecked(k==s.tab)
        page=QWidget()
        self.layout_right=QVBoxLayout(page)
        self.layout_right.setContentsMargins(12,2,16,16)
        self.layout_right.setSpacing(10)
        getattr(self,'build_'+s.tab.lower())()
        self.layout_right.addStretch()
        old=self.scroll.takeWidget()
        if old:old.deleteLater()
        self.scroll.setWidget(page)
        self.scroll.verticalScrollBar().setValue(pos)
        self.refresh()

    def flush(self):
        if self.pending_save.isActive():
            self.pending_save.stop()
            self.s.parts.save()

    def action(self,key):
        self.flush()
        self.s.act(key)
        self.rebuild(key in ('skin','newform','remove','duplicate'))

    def heading(self,title):
        label=QLabel(title)
        label.setObjectName('heading')
        self.layout_right.addWidget(label)

    def note(self,text):
        label=QLabel(text)
        label.setWordWrap(True)
        label.setStyleSheet('color:#aabed4')
        self.layout_right.addWidget(label)
        return label

    def button(self,title,fn):
        button=QPushButton(title)
        button.clicked.connect(lambda _:self.safe(fn))
        self.layout_right.addWidget(button)

    def buttons(self,*items):
        bar=QHBoxLayout()
        self.layout_right.addLayout(bar)
        for title,key in items:
            b=QPushButton(title)
            b.clicked.connect(lambda _,k=key:self.safe(self.action,k))
            bar.addWidget(b)

    def check(self,title,key,default=False,obj=None):
        data=self.s.part if obj is None else obj
        c=QCheckBox(title)
        c.setChecked(data.get(key,default))
        def update(value):
            data[key]=value
            self.s.parts.save()
        c.toggled.connect(update)
        self.layout_right.addWidget(c)

    def choice(self,title,key,items,obj=None,callback=None):
        data=self.s.part if obj is None else obj
        b=QComboBox()
        b.addItems([title+'   /   '+i for i in items])
        if data.get(key) in items:b.setCurrentIndex(items.index(data[key]))
        def update(index):
            if callback:
                self.safe(callback,items[index])
            else:
                data[key]=items[index]
                self.s.parts.save()
        b.activated.connect(update)
        self.layout_right.addWidget(b)

    def slider(self,title,key,lo,hi,default=0,obj=None):
        data=self.s.part if obj is None else obj
        row=QHBoxLayout()
        self.layout_right.addLayout(row)
        name=QLabel(title)
        name.setMinimumWidth(105)
        row.addWidget(name)
        bar=QSlider(Qt.Horizontal)
        bar.setRange(lo,hi)
        row.addWidget(bar,1)
        value=data[key] if isinstance(data,list) else data.get(key,default)
        factor=100 if key=='scale' and data is self.s.cfg else 1
        bar.setValue(round(factor*value))
        readout=QLabel(str(bar.value()))
        readout.setMinimumWidth(38)
        row.addWidget(readout)
        def update(number):
            data[key]=number if factor==1 else number/100
            readout.setText(str(number))
            if key=='rows':self.s.parts.page=0
            self.pending_save.start(180)
        bar.sliderReleased.connect(self.flush)
        bar.valueChanged.connect(update)

    def add_part(self):
        name=self.type_box.currentText()
        s=self.s
        if name=='display':
            if 'LCD' not in s.parts.base:s.act('lcd')
            s.cfg['lcd_hidden']=False
            s.parts.save()
            self.select_part(next(i for i,p in enumerate(s.parts.items) if p['id']=='LCD'))
            return
        if name in ('speaker','visualizer'):
            i=1
            while name+str(i) in s.parts.base:i+=1
            data=dict(id=name+str(i),kind=name,action='none',depth=15,radius=0,images={},box=[80,80,170,70])
            if name=='speaker':
                data.update(box=[80,80,146,146],react=True,pulse=18,band='bass',images={'idle':'library/speaker/Bass.gif'})
            s.parts.items.append(data)
        else:
            count=len(s.parts.items)
            s.act('add')
            if len(s.parts.items)==count:return
            s.parts.items[-1].update(kind=name,action={'button':'splash','usb':'usb'}.get(name,'none'))
        s.cfg['freeform']=True
        s.commit(True)
        self.select_part(len(s.parts.items)-1)

    def texture(self):
        file=QFileDialog.getOpenFileName(self,'Choose animated material',str(LIBRARY/'textures'),'Images (*.gif *.png)')[0]
        if not file:return
        file=Path(file).resolve()
        if file.is_relative_to(LIBRARY):
            value='library/'+file.relative_to(LIBRARY).as_posix()
        else:
            import uuid
            value='textures/'+uuid.uuid4().hex+file.suffix
            (self.s.parts.path/'textures').mkdir(exist_ok=True)
            shutil.copyfile(file,self.s.parts.path/value)
        self.s.part['texture']=value
        self.s.commit(True)
        self.rebuild()

    def remove_texture(self):
        self.s.part.pop('texture',None)
        self.s.commit(True)
        self.rebuild()

    def points(self,n):
        data=self.s.part
        if n==4:
            data['points']=[[0,0,0],[1,0,0],[1,1,0],[0,1,0]]
        elif n:
            data['points']=[[.5+.47*math.cos(i*2*math.pi/n),.5+.47*math.sin(i*2*math.pi/n),0] for i in range(n)]
        else:
            data.pop('points',None)
        self.vertex=0
        self.s.parts.save()
        self.rebuild()

    def load_track(self):
        file=choose(self,'*.mp3 *.wav')
        if file:self.s.host.player.load(file)

    def build_parts(self):
        s=self.s
        p=s.part
        self.heading(p['id']+'   /   '+kind(p))
        TYPES[kind(p)].screen.build(self)
        if p['id']!='LCD':
            self.choice('Click','action',['none','display']+ACTIONS+['playmusic','stopmusic'])
        self.check('Allow this part to drag THING when Click is none','grab',True)
        free=s.cfg.get('freeform')
        x,y,w,h=p['box']
        for i,(name,lo,hi) in enumerate([('X',-320 if free else 0,800 if free else 420-w),('Y',-320 if free else 0,700 if free else 300-h),('Width',1,840 if free else 420),('Height',1,700 if free else 300)]):
            self.slider(name,i,lo,hi,obj=p['box'])
        self.slider('Z depth','depth',-30,45)
        self.slider('Scale %','scale',15,180,100)
        self.slider('Corners','radius',0,150)
        self.slider('Rounding','rounding',0,24)
        self.slider('Extrusion','thickness',0,26)
        self.heading('Music response')
        self.check('Respond to local playback','react')
        self.choice('Band','band',['bass','mid','treble','level'])
        self.slider('Threshold %','gate',0,99,12)
        self.slider('Scale gain %','pulse',0,80,15)
        self.slider('Shake','shake',0,50,12)
        for k,title in [('dx','X travel'),('dy','Y travel'),('dz','Z travel')]:
            self.slider(title,k,-85,85)
        self.heading('Outline points')
        self.note('Drag a handle in the preview. A positive point gain expands that vertex from the centre on a beat.')
        for title,n in [('Rectangle',4),('Octagon',8),('16 points',16),('Clear outline',0)]:
            self.button(title,lambda n=n:self.points(n))
        if p.get('points'):
            self.vertex=min(self.vertex,len(p['points'])-1)
            self.slider('Point '+str(self.vertex+1)+' %',2,-100,100,obj=p['points'][self.vertex])
        self.heading('Artwork and texture')
        self.buttons(('Frame / '+s.state,'state'),('Replace','art'),('Clear','clear'))
        self.button('Choose material',self.texture)
        self.note(Path(p.get('texture','No texture')).name)
        self.slider('Texture %','mix',0,100,75)
        self.button('Remove texture',self.remove_texture)
        self.buttons(('Tint','tint'),('Clear tint','untint'))
        self.button('Chroma key',lambda:self.go('Key'))

    def build_form(self):
        self.heading('Device shape')
        self.buttons(('New device from GIF or PNG','newform'))
        self.buttons(('Auto bounds / '+str(bool(self.s.cfg.get('freeform'))),'free'))
        self.buttons(('Remove LCD' if 'LCD' in self.s.parts.base else 'Add LCD','lcd'),('Hide' if self.s.parts.visible() else 'Show','display'))
        self.check('Allow grabbing the whole THING','grab',True,self.s.cfg)
        self.note('Use the component selector below the preview to add or remove a part. Select any visible piece to open its inspector.')
        self.button('Edit selected part',lambda:self.go('Parts'))

    def build_key(self):
        s=self.s
        p=s.part
        if s.key_target=='texture' and not s.parts.clips.get((p['id'],'texture')):s.key_target='art'
        texture=s.key_target=='texture'
        kk,limit=('tkey','tthreshold') if texture else ('key','threshold')
        self.heading('Colour key   /   '+p['id'])
        if s.parts.clips.get((p['id'],'texture')):
            self.buttons(('Keying / '+('texture' if texture else 'artwork'),'target'))
        else:
            self.note('Choose a material under Parts to key the texture separately.')
        self.note(('Click a pixel of the visualizer. Its colour is removed from the finished result.' if kind(p)=='visualizer' else 'Click a pixel here to remove its colour from every frame.') if not texture else 'Click a pixel of the texture. Removed pixels show the part underneath instead.')
        self.layout_right.addWidget(Source(self))
        if texture:self.buttons(('Pick colour','colour'),('Disable' if p.get(kk) else 'Enable','toggle'))
        else:
            self.buttons(('Frame / '+s.state,'state'),('Import','art'))
            self.buttons(('Pick colour','colour'),('Disable' if p.get(kk) else 'Enable','toggle'))
        self.note(p.get(kk) or 'Disabled')
        self.slider('Threshold',limit,0,255,26)

    def build_menu(self):
        self.heading('LCD layout')
        self.slider('Rows','rows',1,8,5,self.s.cfg)
        self.note('Visible items in order. Click the LCD header to change pages.')
        self.note('   •   '.join(self.s.cfg['menu']))
        def select(item):
            self.s.entry=item
        self.choice('Entry','entry',ACTIONS,vars(self.s),select)
        self.buttons(('Earlier','up'),('Later','down'),('Hide / show','show'))

    def build_audio(self):
        s=self.s
        self.heading('File playback')
        self.note('Play a local MP3 or WAV. The meters also follow system output when loopback is available. No microphone is used.')
        self.button('Load MP3 or WAV',self.load_track)
        self.button('Play / pause',lambda:s.host.action('playmusic'))
        self.button('Stop',s.host.player.stop)
        self.slider('Volume %','volume',0,100,55,s.cfg)
        self.note('System output drives the spectrum when available, otherwise the loaded track. Set the response and threshold for each part in Parts.')
        self.heading('Event sounds')
        def select(event):
            s.event=event
            self.rebuild()
        self.choice('Event','event',['select','impact','lift','online','busy','ok','error','part'],vars(s),select)
        self.note(s.soundname())
        self.buttons(('Import','audio'),('Listen','play'),('Reset','reset'))

    def build_skin(self):
        s=self.s
        self.heading('Device preferences')
        self.buttons(('Next device','skin'),('Duplicate','duplicate'))
        self.slider('Size %','scale',55,250,1,s.cfg)
        self.slider('Frame cap','fps',10,60,30,s.cfg)
        self.buttons(('Accent','accent'),('Follow / '+str(s.m.follow),'follow'))
        self.check('Allow grabbing the whole THING','grab',True,s.cfg)
        self.heading('Desktop effects')
        mode='GIF' if s.cfg['effects'] and not s.cfg.get('builtin') else s.cfg['mode']
        self.buttons(('Effect / '+mode,'mode'))
        for state in ('impact','locked','lift'):
            self.buttons(('Set '+state+' GIF','fx'+state),('Reset','default'+state))

    def build_apps(self):
        s=self.s
        self.heading('ESP firmware')
        self.buttons(('Import binary','binary'),('Next file','cycle'))
        self.note(s.bin.name if s.bin else 'No image selected')
        self.buttons(('Chip / '+s.chip,'chip'),('Port / '+(s.host.port or 'Choose'),'port'))
        self.buttons(('Offset / '+(s.offset or 'Enter from build manifest'),'offset'))
        self.note('Review the board, backup and exact build offset. A write replaces the corresponding flash sectors.')
        self.buttons(('Review and flash','flash'))
        self.job_label=self.note(s.host.job.status)

    def closeEvent(self,event):
        self.timer.stop()
        self.flush()
        self.s.parts.save()
        self.s.win=None
        event.accept()


