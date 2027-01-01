import os,sys,traceback,time,queue
if sys.platform.startswith('linux') and os.environ.get('DISPLAY') and not os.getenv('QT_QPA_PLATFORM'):
    os.environ['QT_QPA_PLATFORM']='xcb'
from widgets import *
from studio import Studio
from hardware import Hardware
import firmware
from music import Player
from audio_motion import SystemAudio
LINUX=sys.platform.startswith('linux')
def behind(layer,cover,x,y):
    """Make layer transparent where cover is drawn. The cover sits at (x, y) in layer pixels."""
    keep=Image.new('L',layer.size,255)
    keep.paste(ImageChops.invert(cover.getchannel('A')),(x,y))
    layer=layer.copy()
    layer.putalpha(ImageChops.multiply(layer.getchannel('A'),keep))
    return layer
class Surface(QLabel):
    def __init__(self,host,fx=False):
        flags=Qt.FramelessWindowHint|Qt.Tool|Qt.WindowDoesNotAcceptFocus
        if fx:flags|=Qt.WindowTransparentForInput
        super().__init__(None,flags)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setStyleSheet('background: transparent; border: 0px')
        self.host=host
        self.fx=fx
    def present(self,im,x,y):
        pm=pix(im)
        self.setGeometry(round(x),round(y),im.width,im.height)
        self.setPixmap(pm)
        if not self.fx:
            # One bit per pixel. Never turn a fully empty mask into a solid window.
            bits=im.getchannel('A').point(lambda a:255 if a>0 else 0).convert('1')
            raw=bits.tobytes()
            bmp=QBitmap.fromData(pm.size(),raw,QImage.Format_Mono)
            mask=QRegion(bmp)
            if mask.isEmpty():self.hide();return
            self.setMask(mask)
        if not self.isVisible():self.show()
    def mousePressEvent(self,e):
        h=self.host
        if e.button()==Qt.RightButton:h.menu(e.globalPos());return
        if e.button()!=Qt.LeftButton:return
        p,row=h.m.parts.hit(int(e.x()/h.zoom),int(e.y()/h.zoom))
        if not p or h.m.state not in ('free','locked'):return
        h.play('select',p.get('sound'))
        h.m.pressed=p['id']
        h.m.until=time.monotonic()+.16
        if p['action']=='none' and h.m.state=='free' and p.get('grab', True) and h.m.parts.cfg.get('grab',True):
            h.drag=(e.globalX()-h.cx,e.globalY()-h.cy)
        else:h.action(p['action'],row)
    def mouseMoveEvent(self,e):
        h=self.host
        if h.drag and e.buttons()&Qt.LeftButton:
            h.cx=e.globalX()-h.drag[0];h.cy=e.globalY()-h.drag[1]
            h.m.follow=False
    def mouseReleaseEvent(self,e):
        if self.host.drag:
            self.host.drag=None
            self.host.m.parts.cfg['follow']=self.host.m.follow
            self.host.m.parts.save()
class Desktop:
    def __init__(self,app):
        self.root=app
        app.setQuitOnLastWindowClosed(False)
        self.skins=sorted(p.parent for p in SKINS.glob('*/skin.json'))
        self.pref=ROOT/'preferences.json'
        saved=json.loads(self.pref.read_text()) if self.pref.exists() else {}
        self.m=Master(next((p for p in self.skins if p.name==saved.get('skin')),next((p for p in self.skins if p.name=='Impasto'),self.skins[0])))
        self.port=saved.get('port','')
        self.player=Player()
        self.system_audio=SystemAudio()
        self.system_audio.start()
        app.aboutToQuit.connect(self.system_audio.stop)
        self.studio=Studio(self)
        self.hw=Hardware()
        self.job=firmware.Job()
        self.last_state='free';self.last_usb='offline'
        self.cache={}
        self.fx=Surface(self,True);self.body=Surface(self)
        self.drag=None;self.freeze=time.monotonic()+1
        self.zoom=1;self.last_fx=0;self.tilt=(0,0);self.fx_image=None;self.fx_dirty=False
        self.prev=QCursor.pos()
        area=QApplication.primaryScreen().availableGeometry()
        self.cx=area.center().x();self.cy=area.center().y()
        self.timer=QTimer()
        self.timer.timeout.connect(self.tick)
        self.tick()
        self.timer.start()
        if '--studio' in sys.argv:self.studio.open('Parts')
    def save(self):
        self.pref.write_text(json.dumps(dict(skin=self.m.parts.path.name,port=self.port)))
    def switch(self,path=None):
        current=self.skins.index(self.m.parts.path)
        self.m.parts=Parts(path or self.skins[(current+1)%len(self.skins)])
        self.m.follow=self.m.parts.cfg.get('follow',True)
        self.m.index=0
        self.studio.state='idle'
        self.save()
    def play(self,event,override=None,strict=False):
        try:
            from pygame import mixer
            if not mixer.get_init():mixer.init(buffer=512)
            part=self.m.parts
            source=override or part.cfg['sounds'].get(event)
            f=(part.path/source).resolve() if source else ROOT/'assets'/'sounds'/(event+'.wav')
            if source and not f.is_relative_to(part.path.resolve()):raise ValueError('Use a local sound')
            if f not in self.cache:
                if len(self.cache)>24:self.cache.clear()
                self.cache[f]=mixer.Sound(str(f))
            snd=self.cache[f]
            snd.set_volume(part.cfg['volume']/100)
            snd.play()
        except Exception as e:
            if strict:raise
            self.studio.msg='Audio unavailable / '+str(e)
    def action(self,a,row=-1):
        m=self.m
        cfg=m.parts.cfg
        if a=='menu':
            if row<0:
                m.parts.page=(m.parts.page+1)%math.ceil(len(cfg['menu'])/cfg['rows'])
                return
            if row>=len(cfg['menu']):return
            a=cfg['menu'][row]
        if a=='splash':m.splash(time.monotonic())
        elif a=='display':m.parts.toggle_display();m.parts.save()
        elif a=='follow':m.follow=not m.follow;cfg['follow']=m.follow;m.parts.save()
        elif a=='skin':self.switch()
        elif a=='grab':cfg['grab']=not cfg.get('grab',True);m.parts.save()
        elif a=='playmusic':
            if self.player.path:self.studio.call(self.player.toggle)
            else:self.studio.open('Audio');self.studio.call(self.studio.win.load_track)
        elif a=='stopmusic':self.player.stop()
        elif a=='exit':
            if self.job.active:QMessageBox.information(self.body,'THING','Wait until the flash job finishes.')
            else:self.root.quit()
        elif a!='none':
            self.studio.open(dict(apps='Apps',usb='Apps',sound='Audio',volume='Audio',settings='Parts',key='Key',layout='Menu',theme='Skin').get(a,'Parts'))
        self.freeze=time.monotonic()+.55

    def menu(self,pos):
        menu=QMenu()
        actions={}
        for text,a in [('Splash / lift','splash'),('Show / hide display','display'),('Toggle follow','follow'),('Toggle grabbing','grab'),('Play / pause','playmusic'),('Stop music','stopmusic'),('Skin studio','settings'),('Colour key','key'),('LCD layout','layout'),('Audio','sound'),('Skin effects','theme'),('Apps / Firmware','apps'),('Next skin','skin'),('Exit','exit')]:
            actions[menu.addAction(text)]=a
        self.busy=True
        try:
            item=menu.exec_(pos)
            if item in actions:self.action(actions[item])
        finally:self.busy=False
    def poll(self,t):
        m=self.m
        m.usb=self.hw.poll(t,self.port)
        while not self.job.events.empty():
            item=self.job.events.get()
            if isinstance(item,int):
                self.job.active=False
                self.job.status='Write complete' if item==0 else 'Write failed. Check flash.log'
                import hardware
                hardware.report(self.port,'ok' if item==0 else 'error')
                m.usb='ok' if item==0 else 'error'
            else:
                self.job.status=item
                with (ROOT/'flash.log').open('a',encoding='utf8') as f:f.write(item+'\n')
        if self.job.active:m.usb='busy'
        if m.usb!=self.last_usb and m.usb!='offline':self.play(m.usb)
        self.last_usb=m.usb
        m.advance(t)
        if m.state!=self.last_state and m.state in ('impact','lift'):self.play(m.state)
        self.last_state=m.state
    def tick(self):
        t=time.monotonic()
        target_ms = round(1000/self.m.parts.cfg.get('fps', 30))
        if self.timer.interval() != target_ms:
            self.timer.setInterval(target_ms)
        pt=QCursor.pos();x,y=pt.x(),pt.y()
        m=self.m
        self.poll(t)
        self.player.volume=m.parts.cfg['volume']
        try:
            self.player.tick()
        except (RuntimeError, ValueError, OSError) as exc:
            self.player.stop()
            QMessageBox.warning(self.body, 'Playback stopped', str(exc))
        m.parts.spectrum=self.system_audio.spectrum if self.system_audio.available else self.player.spectrum
        m.parts.spectrum.system_level=self.system_audio.level
        if not hasattr(self,'audio_debug_time'):self.audio_debug_time=0
        if t-self.audio_debug_time>=1:
            self.audio_debug_time=t
            print(f'AUDIO={self.system_audio.level:.3f} AVAILABLE={self.system_audio.available} ERROR={self.system_audio.error}')
            print(f'COMPONENTS={[(p["id"],p.get("react"),p.get("gate"),p.get("pulse")) for p in m.parts.items]}')
        _,_,W,H=m.parts.bounds()
        screen=QApplication.screenAt(QPoint(round(self.cx),round(self.cy))) or QApplication.primaryScreen()
        if self.drag:screen=QApplication.screenAt(pt) or screen
        area=screen.availableGeometry()
        sc=min(m.parts.cfg['scale'],area.width()/W,area.height()/H)
        if not self.drag and not getattr(self,'busy',False) and not self.studio.win and m.follow and m.state=='free' and t>self.freeze and pt!=self.prev:
            if abs(x-self.cx)>(W/2+8)*sc or abs(y-self.cy)>(H/2+10)*sc:
                self.cx+=(x+(W/2+38)*sc-self.cx)*.15
                self.cy+=(y-self.cy)*.15
                area=(QApplication.screenAt(pt) or screen).availableGeometry()
        self.prev=pt
        self.cx=min(area.right()+1-W/2*sc,max(area.left()+W/2*sc,self.cx))
        self.cy=min(area.bottom()+1-H/2*sc,max(area.top()+H/2*sc,self.cy))
        dx,dy=(x-self.cx)/sc,(y-self.cy)/sc
        self.tilt=tuple(v*.78+.22*max(-1,min(1,d)) for v,d in zip(self.tilt,(dx/(W*.48),dy/(H*.48))))
        im,k,off=m.render(t,self.tilt)
        self.zoom=sc*k
        def scale(img,f):
            return img if f==1 else img.resize((round(img.width*f),round(img.height*f)),Image.Resampling.BILINEAR)
        im=scale(im,self.zoom)
        body_x,body_y=round(self.cx-im.width/2),round(self.cy-im.height/2+off*sc)
        active=m.state in ('impact','locked','lift')
        if active:
            if t-self.last_fx>.04 or self.fx_image is None:
                self.fx_image=scale(m.effects(t,(470+dx,350+dy)),sc)
                self.last_fx=t
                self.fx_dirty=True
            # Window managers on Linux may ignore stackUnder, so cut the body out of the effect instead.
            if self.fx_dirty or LINUX:
                fx=behind(self.fx_image,im,body_x-round(self.cx-self.fx_image.width/2),body_y-round(self.cy-self.fx_image.height/2)) if LINUX else self.fx_image
                was=self.fx.isVisible()
                self.fx.present(fx,self.cx-fx.width/2,self.cy-fx.height/2)
                if not was:self.fx.stackUnder(self.body);self.body.raise_()
                self.fx_dirty=False
        else:
            self.fx_image=None
            self.fx.hide()
        self.body.present(im,body_x,body_y)
        if not self.body.isVisible() and not self.studio.win:self.studio.open('Key')
def main():
    app=QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    app.setWindowIcon(QIcon(str(ROOT/'thing.png')))
    def error(kind,val,tb):
        (ROOT/'error.log').write_text(''.join(traceback.format_exception(kind,val,tb)),encoding='utf8')
        QMessageBox.critical(None,'THING Studio',str(val)+'\nSee error.log.')
        app.exit(1)
    sys.excepthook=error
    desktop=Desktop(app)
    return app.exec_()
if __name__=='__main__':sys.exit(main())
