from PyQt5.QtCore import Qt,QTimer,QPoint,QRect
from PyQt5.QtWidgets import QApplication,QWidget,QLabel,QLineEdit,QPushButton,QDialog,QMessageBox,QInputDialog,QFileDialog,QMenu
from PyQt5.QtGui import QImage,QPixmap,QPainter,QCursor,QIcon,QBitmap,QRegion
from engine import *
import colorsys,re

STYLE="""
QWidget{background:#0d1424;color:#edfaff;font-size:14px}
QPushButton, QLineEdit, QMenu::item{border:1px solid #293852; background-color:#16243b; padding:7px; border-radius:5px}
QPushButton:hover, QMenu::item:selected{background:#26556d}
QPushButton#apply{background:#52f3da;color:#0b1528;font-weight:bold}
"""
def pix(im):
    im=im.convert('RGBA')
    raw=im.tobytes()
    return QPixmap.fromImage(QImage(raw,im.width,im.height,im.width*4,QImage.Format_RGBA8888))

def ask(parent,title,text):
    val,ok=QInputDialog.getText(parent,title,text)
    return val if ok else ''
def confirm(parent,title,text):
    return QMessageBox.question(parent,title,text,QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes
def choose(parent,types):
    return QFileDialog.getOpenFileName(parent,'Import into THING','',f'Files ({types})')[0]

def rgbhex(h,s,v):
    return '#%02x%02x%02x'%tuple(round(255*x) for x in colorsys.hsv_to_rgb(h,s,v))
def hsv(hexcode):return colorsys.rgb_to_hsv(*(i/255 for i in bytes.fromhex(hexcode[1:])))
@lru_cache(12)
def spectrum(hue):
    base=Image.new('RGB',(310,204),rgbhex(hue,1,1))
    row=Image.linear_gradient('L').rotate(90).resize(base.size)
    col=Image.linear_gradient('L').resize(base.size)
    return Image.composite(Image.new('RGB',base.size,'black'),Image.composite(base,Image.new('RGB',base.size,'white'),row),col)
class Picker(QDialog):
    palette=['#44ffeb','#ffcc18','#ff4685','#2684ff','#bb70ff','#00ff00','#ffffff','#000000']
    def __init__(self,parent,old,title):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setFixedSize(404,398)
        self.old=old
        self.h,self.s,self.v=hsv(old)
        self.drag=None
        self.value=QLineEdit(self)
        self.value.setGeometry(20,299,168,38)
        self.value.textEdited.connect(self.typed)
        for label_,x,fn in [('Cancel',20,self.reject),('Use colour',206,self.accept)]:
            b=QPushButton(label_,self);b.setGeometry(x,350,178,36)
            b.clicked.connect(fn)
            if x==206:self.apply=b;b.setObjectName('apply');b.setDefault(True)
        self.redraw()
    def typed(self,val):
        good=bool(re.fullmatch('#[0-9A-Fa-f]{6}',val))
        self.apply.setEnabled(good)
        if good:self.h,self.s,self.v=hsv(val);self.redraw(False)
    def redraw(self,reset=True):
        self.hex=rgbhex(self.h,self.s,self.v)
        if reset:self.value.setText(self.hex);self.apply.setEnabled(True)
        self.update()
    def artwork(self):
        im=Image.new('RGB',(404,398),'#0d1424')
        im.paste(spectrum(self.h),(20,38))
        d=ImageDraw.Draw(im)
        label(d,(20,19),'CHROMA    /    SATURATION + VALUE',13,'#b3c9e6')
        for y in range(204): d.line((349,y+38,383,y+38),fill=rgbhex(y/203,1,1))
        x,y=20+self.s*309,38+(1-self.v)*203
        for r,c in [(8,'#071323'),(6,'white')]:d.ellipse((x-r,y-r,x+r,y+r),outline=c,width=2)
        y=38+self.h*203
        d.rectangle((346,y-3,386,y+3),outline='white',width=2)
        for i,col in enumerate(self.palette):d.rounded_rectangle((20+i*46,257,60+i*46,285),6,fill=col)
        d.rounded_rectangle((201,299,285,337),6,fill=self.old)
        d.rounded_rectangle((292,299,383,337),6,fill=self.hex)
        return im
    def paintEvent(self,e):
        p=QPainter(self);p.drawPixmap(0,0,pix(self.artwork()));p.end()
    def mousePressEvent(self,e):
        x,y=e.x(),e.y()
        if 257<=y<=285 and 20<=x<384:
            self.h,self.s,self.v=hsv(self.palette[(x-20)//46]);self.redraw()
        elif 38<=y<=241 and 20<=x<=383:
            self.drag='sv' if x<340 else 'h';self.mouseMoveEvent(e)
    def mouseMoveEvent(self,e):
        if not self.drag:return
        y=min(1,max(0,(e.y()-38)/203))
        if self.drag=='h':self.h=y
        else:self.s=min(1,max(0,(e.x()-20)/309));self.v=1-y
        self.redraw()
    def mouseReleaseEvent(self,e):self.drag=None

def pickcolour(parent,old,title):
    p=Picker(parent,old,title)
    return p.hex if p.exec_()==QDialog.Accepted else None
