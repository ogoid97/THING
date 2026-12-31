from engine import *
import unittest, tempfile, shutil
from studio import Studio
from types import SimpleNamespace
class FreeformTests(unittest.TestCase):
    def test_islands(self):
        for name in ('Nimbus','Acrylic'):
            m=Master(SKINS/name)
            for i in (0,7,17,28):
                im=m.render(.08*i)[0]
                left,top,w,h=m.parts.bounds()
                self.assertEqual((w,h),im.size)
                self.assertNotEqual(im.size,(420,300))
                self.assertNotIn('LCD',m.parts.base)
                for p in m.parts.items[1:]:
                    x,y,_,_=p['box']
                    self.assertEqual(m.parts.hit(x-left+27,y-top+27)[0],p)
                x,y=(188,217) if name=='Nimbus' else (348,90)
                self.assertIsNone(m.parts.hit(x-left,y-top)[0])
                self.assertEqual(im.getpixel((x-left,y-top))[3],0)
    def test_move_controls(self):
        m=Master(SKINS/'Nimbus')
        p=m.parts.items[1]
        p['box'][:2]=[-210,525]
        m.render(0)
        x,y,w,h=m.parts.bounds()
        self.assertGreater(w,550)
        self.assertGreater(h,550)
        self.assertEqual(m.parts.hit(-210-x+27,525-y+27)[0],p)
    def test_optional_display(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'shape'
            shutil.copytree(SKINS/'Acrylic',path)
            m=Master(path)
            s=Studio(SimpleNamespace(m=m))
            s.tab='Form'
            s.act('lcd')
            self.assertIn('LCD',m.parts.base)
            m.render(.1)
            s.act('lcd')
            self.assertNotIn('LCD',Master(path).parts.base)
    def test_body_only(self):
        m=Master(SKINS/'Nimbus')
        m.parts.items[:]=m.parts.items[:1]
        im=m.render(.1)[0]
        self.assertEqual(m.parts.hit(im.width//2,im.height//2)[0]['id'],'Nimbus')
        self.assertIsNone(m.parts.hit(0,0)[0])
