from studio import *
from widgets import QApplication, Qt
from PyQt5.QtTest import QTest
from inspector import QSlider, Source
from music import Player
from types import SimpleNamespace
import unittest,tempfile,shutil
from unittest.mock import patch

class StudioTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'test'
        shutil.copytree(SKINS/'Via',self.path)
        self.m=Master(self.path)
        self.app=QApplication.instance() or QApplication([])
        self.s=Studio(SimpleNamespace(m=self.m,job=firmware.Job(),port='',skins=[self.path],player=Player()))
        self.addCleanup(self.s.close)
    def test_key(self):
        img=Image.new('RGBA',(3,1))
        img.putdata([(0,255,0,255),(11,245,0,255),(255,28,2,117)])
        p=dict(key='#00ff00',threshold=10)
        self.assertEqual(list(keyed(img,p).getchannel('A').tobytes()),[0,255,117])
        p['threshold']=11
        self.assertEqual(list(keyed(img,p).getchannel('A').tobytes()),[0,0,117])
    def test_transparent_click(self):
        data=Image.new('RGB',(420,300),'#00ff00')
        ImageDraw.Draw(data).rectangle((340,100,350,120),fill='red')
        data.save(self.path/'overlay.png')
        self.s.parts.items.append(dict(id='fire',action='follow',box=[0,0,420,300],depth=35,key='#00ff00',radius=0,images=dict(idle='overlay.png')))
        self.s.commit(True)
        frame=self.m.render(0)[0]
        self.assertEqual(frame.getpixel((3,4))[3],0)
        self.assertIsNone(self.s.parts.hit(3,4)[0])
        self.assertEqual(self.s.parts.hit(346,132)[0]['action'],'splash')
        self.assertEqual(self.s.parts.hit(344,110)[0]['action'],'follow')
    def test_pages(self):
        for n in range(1,9):
            self.s.cfg['rows']=n
            for i in range(8):
                self.s.parts.page=i//n
                self.m.render(0)
                self.assertEqual(self.s.parts.hit(120,119+int((i%n+.5)*120/n))[1],i)
    def test_studio_controls(self):
        s=self.s
        s.open('Parts')
        for tab in TABS:
            s.win.go(tab)
        def sliders(tab):
            s.win.go(tab)
            return s.win.scroll.widget().findChildren(QSlider)
        sliders('Menu')[0].setValue(1)
        self.assertEqual(s.cfg['rows'],1)
        s.act('entryapps');s.act('up')
        sliders('Audio')[0].setValue(0)
        self.assertEqual(s.cfg['volume'],0)
        sliders('Parts')[4].setValue(11)
        s.win.flush()
        restored=Master(self.path)
        self.assertEqual(restored.parts.cfg['menu'][1],'apps')
        self.assertEqual(restored.parts.items[0]['depth'],11)
    def test_all_art(self):
        for path in SKINS.glob('*/skin.json'):
            m=Master(path.parent)
            m.usb='busy'
            m.render(.2,(.2,.3))
            self.assertTrue(m.parts.hits)
    def test_eyedropper(self):
        s=self.s
        s.open('Key')
        source=s.win.findChild(Source)
        QTest.mouseClick(source,Qt.LeftButton)
        self.assertTrue(s.part['key'].startswith('#'))
        s.win.scroll.widget().findChild(QSlider).setValue(255)
        self.assertGreater(s.part['threshold'],250)
    def test_flash_plan(self):
        data=bytes([233,1]+[0]*10+[23]+[0]*100)
        args,digest=firmware.plan(data,'COM4','esp32c5','0x10000')
        self.assertEqual(args[-2:],['write-flash','0x10000'])
        for bad in [(b'file','COM7','esp32c5','0x10000'),(data,'COM4','esp32s3','0x10000'),(data,'COM4','esp32c5',''),(data,'COM1','esp32c5','0x101'),(data,'','esp32c5','0x10000')]:
            self.assertRaises(ValueError,firmware.plan,*bad)
        job=firmware.Job()
        with patch.object(firmware.subprocess,'Popen') as mock:
            mock.return_value.__enter__.return_value.stdout=['test line']
            mock.return_value.__enter__.return_value.wait.return_value=0
            job.worker(args,data)
            self.assertEqual(job.events.get_nowait(),'test line')
            self.assertEqual(job.events.get_nowait(),0)
