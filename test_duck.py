import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import tempfile,unittest,shutil
from unittest.mock import patch
import desktop,studio,firmware
from desktop import *
from PyQt5.QtTest import QTest
class DuckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
        cls.tmp=tempfile.TemporaryDirectory()
        path=Path(cls.tmp.name)
        shutil.copytree(SKINS/'CyberDuck',path/'skins/CyberDuck')
        with patch.object(desktop,'ROOT',path),patch.object(desktop,'SKINS',path/'skins'):
            cls.d=Desktop(cls.app)
        cls.d.timer.stop()
        cls.d.play=lambda *a:None
    @classmethod
    def tearDownClass(cls):
        cls.d.studio.close()
        cls.d.body.hide();cls.d.fx.hide()
        cls.tmp.cleanup()
    def test_control_clicks(self):
        d=self.d
        for action in ['follow','follow','display','display','apps','settings','splash']:
            d.tick()
            m=d.m
            before=m.follow,m.parts.visible()
            _,(x,y,w,h),*_=next(z for z in m.parts.hits if z[0]['action']==action)
            pt=QPoint(round((x+w/2)*d.zoom),round((y+h/2)*d.zoom))
            self.assertTrue(d.body.mask().contains(pt))
            QTest.mouseClick(d.body,Qt.LeftButton,pos=pt)
            if action=='display':self.assertNotEqual(before[1],m.parts.visible())
            if action=='follow':self.assertNotEqual(before[0],m.follow)
            if action=='splash':self.assertEqual(m.state,'drop')
            if action in ('apps','settings'):
                self.assertEqual(d.studio.tab,'Apps' if action=='apps' else 'Parts')
                d.studio.close()
        self.assertFalse(d.body.mask().contains(QPoint(2,2)))
        d.m.state='free'
    def test_modes(self):
        s=self.d.studio
        for mode in ('crack','pcb','gif'):
            s.act('mode')
            self.assertEqual(s.cfg['mode'] if s.cfg['builtin'] else 'gif',mode)
            for phase in ('impact','locked','lift'):
                self.d.m.state=phase;self.d.m.since=0
                a=self.d.m.effects(.15,(0,0));b=self.d.m.effects(.39,(60,80))
                self.assertTrue(a.getbbox());self.assertNotEqual(a.tobytes(),b.tobytes())
        self.d.m.state='free'
        for status in ('online','offline','busy','ok','error'):
            self.d.m.usb=status
            self.d.m.render(.2)
            self.assertIn(('Link',status),s.parts.clips)
    def test_picker(self):
        p=Picker(None,'#ff4533','Tint')
        p.show()
        QTest.mouseClick(p,Qt.LeftButton,pos=QPoint(360,120))
        QTest.mouseClick(p,Qt.LeftButton,pos=QPoint(204,105))
        self.assertNotEqual(p.hex,'#ff4533')
        p.value.selectAll();QTest.keyClicks(p.value,'#112233')
        self.assertEqual(p.hex,'#112233')
        QTest.mouseClick(p.apply,Qt.LeftButton)
        self.assertEqual(p.result(),QDialog.Accepted)
    def test_editor(self):
        s=self.d.studio
        s.open('Parts')
        for i,k in enumerate(studio.TABS):
            QTest.mouseClick(s.win.tabs[k],Qt.LeftButton)
            s.win.refresh()
            self.assertEqual(s.tab,k)
        s.act('follow');s.act('follow')
        s.act('toggle');s.act('toggle');s.act('toggle')
        self.assertEqual(s.part['key'],'#00ff00')
        s.act('toggle')
        with patch.object(studio,'pickcolour',return_value='#f22f66'):
            s.act('tint');self.assertEqual(s.part['tint'],'#f22f66')
            s.act('untint');self.assertNotIn('tint',s.part)
            s.act('colour');self.assertEqual(s.part['key'],'#f22f66')
            s.act('toggle')
            s.act('accent');self.assertEqual(s.parts.color,'#f22f66')
        s.close()
    def test_esp32(self):
        data=bytes([0xe9,3]+[0]*110)
        for port in ['COM4','/dev/ttyUSB0','/dev/ttyACM0']:
            args,_=firmware.plan(data,port,'esp32','0x10000')
            self.assertIn(port,args);self.assertIn('esp32',args)
        self.assertRaises(ValueError,firmware.plan,data,'/tmp/test','esp32','0x10000')
    def test_personal_skin(self):
        d=self.d
        s=d.studio
        orig=s.parts.path
        source=str(orig/'idle.gif')
        try:
            with patch.object(studio,'choose',return_value=source),patch.object(studio,'SKINS',orig.parent),patch.object(studio,'ask_text',side_effect=['Test duck','Control']):
                s.act('newform')
                self.assertEqual(len(s.parts.items),1)
                s.act('add')
                s.act('action')
                self.assertEqual(s.part['action'],'display')
                s.act('display')
                self.assertTrue(s.parts.visible())
                s.act('display')
                self.assertFalse(s.parts.visible())
                with patch.object(studio,'confirm',return_value=True):s.act('remove')
                self.assertEqual(len(s.parts.items),2)
                self.assertFalse(Master(s.parts.path).parts.visible())
        finally:d.switch(orig)
    def test_audio_mapping(self):
        s=self.d.studio
        original=s.cfg['sounds']['select']
        with patch.object(studio,'choose',return_value=str(s.parts.path/'ok.wav')),patch.object(self.d,'play') as play:
            s.act('audio')
            s.act('play')
            self.assertTrue(play.called)
            self.assertNotEqual(s.cfg['sounds']['select'],original)
            s.act('reset')
            self.assertNotIn('select',s.cfg['sounds'])
    def test_recheck_device(self):
        hw=Hardware()
        hw.ids={'COM1':('ESP','usb','01','2')}
        with patch.object(hw,'scan',return_value=hw.ids.copy()):self.assertTrue(hw.same_port('COM1'))
        with patch.object(hw,'scan',return_value={'COM1':('ESP','usb','02','2')}):self.assertFalse(hw.same_port('COM1'))
    def test_animation_set(self):
        names=set()
        for f in (SKINS/'CyberDuck').glob('*.gif'):
            with Image.open(f) as im:
                self.assertGreater(im.n_frames,1,f.name)
                frames=set()
                for i in range(im.n_frames):
                    im.seek(i)
                    frames.add(hash(im.convert('RGBA').tobytes()))
                self.assertGreater(len(frames),1,f.name)
                names.add(f.stem)
        self.assertEqual(len(names),19)
    def test_bounds_and_menu(self):
        s=self.d.studio
        old=self.d.m.parts
        try:
            self.d.m.parts=Parts(old.path)
            self.d.m.parts.items=[dict(id='Button',box=[40,40,64,64],depth=2,action='follow',images={},radius=0)]
            with patch.object(s,'commit'):
                s.act('free');self.assertFalse(s.cfg['freeform'])
                s.act('free');self.assertTrue(s.cfg['freeform'])
                s.entry='usb'
                s.act('show');self.assertNotIn('usb',s.cfg['menu'])
                s.act('show');self.assertIn('usb',s.cfg['menu'])
        finally:self.d.m.parts=old
