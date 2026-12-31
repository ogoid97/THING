from ..base import Component
from .screen import USBScreen


class USB(Component):
    screen = USBScreen()
