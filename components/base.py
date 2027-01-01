"""A component wraps one editable JSON record. Coordinates are design pixels."""
from PIL import Image, ImageDraw, ImageChops, ImageOps
from math import sin, cos, pi


def kind(record):
    if 'kind' in record:
        return record['kind']
    if record['id'] == 'LCD':
        return 'display'
    if record['action'] == 'usb':
        return 'usb'
    return 'button' if record['action'] != 'none' else 'body'


def keyed(img,p,key='key',limit='threshold'):
    if not p.get(key): return img
    ref=Image.new('RGB',img.size,p[key])
    channels=ImageChops.difference(img.convert('RGB'),ref).split()
    dist=ImageChops.lighter(ImageChops.lighter(*channels[:2]),channels[2])
    keep=dist.point(lambda v: 255 if v>p.get(limit,26) else 0)
    out=img.copy()
    out.putalpha(ImageChops.multiply(img.getchannel('A'),keep))
    return out


def tint(image, colour):
    shade = ImageOps.colorize(image.convert('L'), '#081024', colour).convert('RGBA')
    shade.putalpha(image.getchannel('A'))
    return Image.blend(image, shade, .78)


class Component:
    # True when surface() applies the part tint itself, after drawing its own content.
    tints_itself = False

    def __init__(self, record, spectrum, time):
        self.data = record
        self.spectrum = spectrum
        self.time = time
        raw=max(spectrum.levels.get(record.get('band','bass'),0),getattr(spectrum,'system_level',0))
        floor=min(.99,max(0,record.get('gate',12)/100))
        self.drive=min(1,max(0,(raw-floor)/(1-floor))) if record.get('react') else 0
        self.z = record['depth'] + self.drive * record.get('dz', 0)

    def box(self):
        p = self.data
        x, y, w, h = p['box']
        scale = p.get('scale',100)/100 + self.drive*p.get('pulse',15)/100
        width, height = max(1, round(w*scale)), max(1, round(h*scale))
        x += (w-width)/2 + self.drive*p.get('dx',0)
        y += (h-height)/2 + self.drive*p.get('dy',0)
        phase = self.time * 2*pi / p.get('period', 3)
        x += p.get('orbit_x',0)*sin(phase)
        if self.drive>0:
            shake=self.drive*p.get('shake',12)
            x+=sin(self.time*47)*shake
            y+=cos(self.time*53)*shake
        y += p.get('orbit_y',0)*cos(phase*2)
        return round(x), round(y), width, height

    def points(self, width, height):
        """Vertices store fractions of the object and an individual pulse percent."""
        result = []
        for x, y, weight in self.data.get('points', []):
            factor = 1 + self.drive*weight/100
            result.append((round((.5+(x-.5)*factor)*(width-1)),
                           round((.5+(y-.5)*factor)*(height-1))))
        return result

    def surface(self, image, texture):
        """Map the moving texture to the object's alpha and editable outline."""
        if texture:
            texture = texture.resize(image.size, Image.Resampling.BILINEAR)
            if self.data.get('tkey'):
                # Pixels removed by the texture key keep the original artwork instead of fading out.
                weight = ImageChops.multiply(texture.getchannel('A'), image.getchannel('A')).point(lambda v: v*self.data.get('mix',75)//100)
                texture.putalpha(image.getchannel('A'))
                image = Image.composite(texture, image, weight)
            else:
                texture.putalpha(ImageChops.multiply(texture.getchannel('A'), image.getchannel('A')))
                image = Image.blend(image, texture, self.data.get('mix',75)/100)
        points = self.points(*image.size)
        if len(points) >= 3:
            mask = Image.new('L', image.size)
            ImageDraw.Draw(mask).polygon(points, fill=255)
            image = image.copy()
            image.putalpha(ImageChops.multiply(mask, image.getchannel('A')))
        return image


class Panel:
    """Kind-specific controls appear above the shared inspector."""
    def build(self, ui):
        pass
