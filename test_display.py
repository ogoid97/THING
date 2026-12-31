import unittest, hashlib
from engine import *
class DisplayTests(unittest.TestCase):
    def test_skins(self):
        digests=set()
        for path in SKINS.glob('*/skin.json'):
            cfg=json.loads(path.read_text())
            if cfg['effects'].get('impact')!='splash.gif':continue
            f=path.parent/cfg['effects']['impact']
            digests.add(hashlib.sha256(f.read_bytes()).digest())
            m=Master(path.parent)
            parts=m.parts
            if 'LCD' not in parts.base:parts.toggle_display()
            self.assertTrue(parts.visible())
            lcd=next(p for p in parts.items if p['id']=='LCD')
            x,y,w,h=lcd['box']
            left,top,W,H=parts.bounds()
            screen=(x+w//2-left,y+h//2-top)
            button=next(p for p in parts.items if p['action']=='display')
            bx,by,bw,bh=button['box']
            pt=(bx+bw//2-left,by+bh//2-top)
            for visible in (True,False,True):
                m.render(.1)
                self.assertEqual(parts.hit(*pt)[0]['action'],'display')
                self.assertEqual(parts.hit(*screen)[0] is lcd,visible)
                self.assertEqual(parts.bounds(),(left,top,W,H))
                parts.toggle_display()
            m.splash(0)
            for t,expected in [(.2,'drop'),(1.25,'impact'),(2.4,'locked')]:
                m.advance(t)
                self.assertEqual(m.state,expected)
                if t>.5:self.assertIsNotNone(m.effects(t,(0,0)).getbbox())
            m.splash(3)
            m.advance(4)
            self.assertEqual(m.state,'free')
        self.assertEqual(len(digests),9)
