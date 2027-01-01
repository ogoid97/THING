import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from engine import *
import numpy as np
from unittest import TestCase
from unittest.mock import patch
from types import SimpleNamespace
from music import Player
from widgets import QApplication,Qt,QPoint
from PyQt5.QtTest import QTest
from studio import Studio
import tempfile,shutil,firmware

class MaterialTests(TestCase):
    def test_fft(self):
        for band,hz in [('bass',85),('mid',1100),('treble',5500)]:
            s=Spectrum()
            s.update(.6*np.sin(np.arange(2048)*2*pi*hz/44100),44100)
            self.assertGreater(s.levels[band],.25)
            self.assertLess(max(v for k,v in s.levels.items() if k not in (band,'level')),.04)
            self.assertGreater(s.bars.max(),.4)

    def test_threshold_motion(self):
        from components.speaker import Speaker
        s=Spectrum()
        p=dict(react=True,box=[10,20,100,100],depth=6,pulse=40,dz=10,gate=50,dx=30,dy=20,shake=0,points=[[.1,.2,25]])
        s.levels['bass']=.45
        self.assertEqual(Speaker(p,s,0).box(),(10,20,100,100))
        s.levels['bass']=1
        obj=Speaker(p,s,0)
        self.assertEqual(obj.box(),(20,20,140,140))
        self.assertEqual(obj.z,16)
        self.assertEqual(obj.points(101,101),[(0,12)])

    def test_select_and_edit(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'Impasto'
            shutil.copytree(SKINS/'Impasto',root)
            app=QApplication.instance() or QApplication([])
            m=Master(root)
            s=Studio(SimpleNamespace(m=m,job=firmware.Job(),skins=[root],player=Player(),port=''))
            s.open('Parts')
            app.processEvents()
            w=s.win
            w.refresh()
            preview=w.preview
            x,y,lw,lh=preview.model.placements['LCD']
            QTest.mouseClick(preview,Qt.LeftButton,pos=QPoint(round(preview.left+(x+lw/2)*preview.ratio),round(preview.top+(y+lh/2)*preview.ratio)))
            self.assertEqual(s.part['id'],'LCD')
            w.select_part(0)
            w.points(8)
            self.assertEqual(len(preview.points),8)
            self.assertGreater(w.scroll.verticalScrollBar().maximum(),0)
            x,y=map(round,preview.points[0])
            QTest.mousePress(preview,Qt.LeftButton,pos=QPoint(x,y))
            from PyQt5.QtGui import QMouseEvent
            from PyQt5.QtCore import QEvent
            preview.mouseMoveEvent(QMouseEvent(QEvent.MouseMove,QPoint(x-24,y),Qt.NoButton,Qt.LeftButton,Qt.NoModifier))
            QTest.mouseRelease(preview,Qt.LeftButton,pos=QPoint(x-24,y))
            self.assertLess(s.part['points'][0][0],.95)
            with patch('inspector.QFileDialog.getOpenFileName',return_value=(str(ROOT/'assets/library/textures/Gelato.gif'),'')):
                w.texture()
            self.assertTrue(('Paint','texture') in s.parts.clips)
            self.assertIsNone(s.parts.hit(1,1)[0])
            m.render(.2)
            self.assertTrue(s.parts.hits)
            self.assertIsNone(s.parts.hit(1,1)[0])
            s.close()

    def test_new_skins(self):
        for name in ['Impasto','Phase 01','Gelato','Honeycomb']:
            m=Master(SKINS/name)
            m.splash(0)
            for t in (.6,2):
                m.render(t)
                self.assertIsNotNone(m.effects(t,(10,10)).getbbox())

    def test_file_playback_clock(self):
        import sys
        from unittest.mock import MagicMock
        audio=MagicMock()
        audio.mixer.music.get_busy.return_value=True
        audio.mixer.music.get_pos.return_value=12
        with patch.dict(sys.modules,{'pygame':audio}):
            player=Player()
            player.load(SKINS/'CyberDuck'/'impact.wav')
            player.tick()
            self.assertGreater(player.spectrum.levels['level'],0)
            player.toggle()
            self.assertTrue(player.paused)
            self.assertFalse(any(player.spectrum.levels.values()))
            player.toggle()
            player.stop()
            player.reader.close()

    def test_grab_toggle(self):
        from desktop import Desktop
        import desktop
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            shutil.copytree(SKINS/'Gelato',root/'Gelato')
            app=QApplication.instance() or QApplication([])
            with patch.object(desktop,'ROOT',root),patch.object(desktop,'SKINS',root):
                device=Desktop(app)
            device.timer.stop()
            device.play=lambda *args:None
            pt=QPoint(device.body.width()//2,device.body.height()//2)
            for enabled in (False,True):
                device.m.parts.cfg['grab']=enabled
                QTest.mousePress(device.body,Qt.LeftButton,pos=pt)
                self.assertEqual(device.drag is not None,enabled)
                QTest.mouseRelease(device.body,Qt.LeftButton,pos=pt)
            device.body.hide()

    def test_splash_stays_behind_body(self):
        import desktop
        layer=Image.new('RGBA',(10,10),(255,0,0,255))
        cover=Image.new('RGBA',(4,4),(0,0,255,255))
        out=desktop.behind(layer,cover,3,3)
        self.assertEqual((out.getpixel((4,4))[3],out.getpixel((0,0))[3]),(0,255))
        out=desktop.behind(layer,cover,-2,-2)
        self.assertEqual((out.getpixel((1,1))[3],out.getpixel((2,2))[3]),(0,255))
        if not desktop.LINUX:return
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            shutil.copytree(SKINS/'Gelato',root/'Gelato')
            app=QApplication.instance() or QApplication([])
            with patch.object(desktop,'ROOT',root),patch.object(desktop,'SKINS',root):
                device=desktop.Desktop(app)
            device.timer.stop()
            device.play=lambda *args:None
            device.m.state='locked'
            device.m.since=time.monotonic()-5
            device.tick()
            fx=device.fx.pixmap().toImage()
            bx,by=device.body.x()-device.fx.x(),device.body.y()-device.fx.y()
            solid=next((x,y) for x in range(0,device.body.width(),4) for y in range(0,device.body.height(),4) if device.body.pixmap().toImage().pixelColor(x,y).alpha()==255)
            self.assertEqual(fx.pixelColor(bx+solid[0],by+solid[1]).alpha(),0)
            self.assertGreater(device.fx_image.getpixel((bx+solid[0],by+solid[1]))[3],0)
            device.body.hide()
            device.fx.hide()

    def test_visualizer_texture_key(self):
        import numpy as np
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'Impasto'
            shutil.copytree(SKINS/'Impasto',root)
            m=Master(root)
            halo=next(p for p in m.parts.items if p['id']=='Halo')
            halo.update(mix=100,key=None,tint=None)
            m.parts.spectrum.bars=np.full(32,.6)
            plain=m.render(.5)[0].tobytes()
            halo.update(tkey='#001300',tthreshold=60)
            keyed_out=m.render(.5)[0].tobytes()
            self.assertNotEqual(plain,keyed_out)
            halo['tkey']=None
            self.assertEqual(plain,m.render(.5)[0].tobytes())

    def test_key_tab_targets_texture(self):
        from PyQt5.QtWidgets import QSlider
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'Impasto'
            shutil.copytree(SKINS/'Impasto',root)
            app=QApplication.instance() or QApplication([])
            m=Master(root)
            m.index=2
            s=Studio(SimpleNamespace(m=m,job=firmware.Job(),skins=[root],player=Player(),port=''))
            s.open('Parts')
            self.assertEqual(s.part['id'],'Halo')
            s.act('target')
            s.win.go('Key')
            from inspector import Source
            QTest.mouseClick(s.win.findChild(Source),Qt.LeftButton)
            self.assertTrue(s.part['tkey'].startswith('#'))
            self.assertNotEqual(s.part.get('key'),s.part['tkey'])
            s.win.scroll.widget().findChild(QSlider).setValue(99)
            s.win.flush()
            self.assertEqual(s.part['tthreshold'],99)
            s.act('toggle')
            self.assertIsNone(s.part['tkey'])
            s.close()

    def test_visualizer_output_key(self):
        import numpy as np
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'Impasto'
            shutil.copytree(SKINS/'Impasto',root)
            m=Master(root)
            halo=next(p for p in m.parts.items if p['id']=='Halo')
            halo.update(mix=0,key=None,tint=None,thickness=0,rounding=0,ink='#fff6bc')
            m.parts.spectrum.bars=np.full(32,.6)
            def opaque():
                m.render(.5)
                image=next(im for p,_,im,_,_ in m.parts.hits if p is halo)
                return np.count_nonzero(np.asarray(image.getchannel('A')))
            shown=opaque()
            self.assertGreater(shown,1000)
            halo.update(key='#fff6bc',threshold=10)
            self.assertLess(opaque(),shown//50)

    def test_key_tab_samples_visualizer(self):
        from inspector import Source
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'Impasto'
            shutil.copytree(SKINS/'Impasto',root)
            app=QApplication.instance() or QApplication([])
            m=Master(root)
            m.index=2
            s=Studio(SimpleNamespace(m=m,job=firmware.Job(),skins=[root],player=Player(),port=''))
            s.open('Key')
            source=s.win.findChild(Source)
            self.assertIsNotNone(source.image.getbbox())
            self.assertIsNone(s.part.get('tkey'))
            s.close()
