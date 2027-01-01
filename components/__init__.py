from .base import kind, tint, keyed
from .body import Body
from .button import Button
from .decoration import Decoration
from .display import Display
from .speaker import Speaker
from .visualizer import Visualizer
from .usb import USB

TYPES = {
    'body': Body,
    'button': Button,
    'decoration': Decoration,
    'display': Display,
    'speaker': Speaker,
    'visualizer': Visualizer,
    'usb': USB
}
