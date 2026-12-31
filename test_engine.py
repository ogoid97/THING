from engine import *
import unittest,tempfile,hardware
class Tests(unittest.TestCase):
    def setUp(self):
        self.m=Master(SKINS/'Via')
    def test_splash(self):
        m=self.m
        m.splash(0)
        for t,state in [(0,'drop'),(.5,'impact'),(.47+m.parts.clips['@','impact'].length,'locked')]:
            m.render(t)
            self.assertEqual(m.state,state)
        self.assertTrue(m.effects(2,(0,0)).getbbox())
        m.splash(3)
        m.render(3.1)
        self.assertEqual(m.state,'lift')
        m.render(4)
        self.assertEqual(m.state,'free')
        self.assertIsNone(m.effects(4,(0,0)).getbbox())
    def test_projection(self):
        for tilt in [(0,0),(.7,-.6),(-.7,.6)]:
            self.m.render(0,tilt)
            p=self.m.parts
            self.assertEqual(p.hit(346,132)[0]['action'],'splash')
            self.assertIsNone(p.hit(0,0)[0])
            self.assertEqual(p.hit(150,132)[1],0)
    def test_gif(self):
        clip=self.m.parts.clips['USB','busy']
        self.assertNotEqual(clip.frame(0).tobytes(),clip.frame(.23).tobytes())
        self.assertEqual(clip.frame(0).tobytes(),clip.frame(clip.length).tobytes())
    def test_bridge(self):
        old=hardware.STATUS
        with tempfile.TemporaryDirectory() as d:
            try:
                hardware.STATUS=Path(d)/'state.json'
                hardware.report('COM7','busy')
                self.assertEqual(hardware.activity('COM7',True),'busy')
                self.assertEqual(hardware.activity('COM9',True),'online')
                hardware.STATUS.write_text('{"at":0,"state":"busy","port":"COM7"}')
                self.assertEqual(hardware.activity('COM7',False),'offline')
            finally: hardware.STATUS=old
if __name__=='__main__': unittest.main()
