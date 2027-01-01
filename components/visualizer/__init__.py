from ..base import Component, tint, keyed
from .screen import VisualizerScreen


class Visualizer(Component):
    screen = VisualizerScreen()
    tints_itself = True

    def surface(self, image, texture):
        from PIL import ImageDraw
        from math import cos, sin, pi
        image = image.copy()
        width, height = image.size
        d = ImageDraw.Draw(image)
        style = self.data.get('style', 'bars')
        color = self.data.get('ink', '#66ffb3')
        bars = self.spectrum.bars
        if style == 'scope':
            points = [(round(i*width/127), round(height*(.5-.45*v)))
                      for i,v in enumerate(self.spectrum.wave)]
            d.line(points, color, max(1,height//20))
        elif style == 'radial':
            for i,v in enumerate(bars):
                a = i*2*pi/len(bars)
                line = [(width/2+cos(a)*r*width, height/2+sin(a)*r*height)
                        for r in (.27,.32+.17*v)]
                d.line(line, color, max(1,width//40))
        elif style == 'meters':
            for i,band in enumerate(('bass','mid','treble')):
                y = round(i*height/3)
                d.rectangle((0,y,round(width*self.spectrum.levels[band]),y+height*.24),color)
        else:
            for i,v in enumerate(bars):
                x = i*width/32
                d.rectangle((x, max(0,height-2-height*v*.95), x+width/44,height), color)
        if self.data.get('tint'):
            image = tint(image, self.data['tint'])
        # The colour key acts on the finished visualizer, texture included.
        return keyed(super().surface(image,texture), self.data)
