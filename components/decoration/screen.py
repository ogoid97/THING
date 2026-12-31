from ..base import Panel


class DecorationScreen(Panel):
    def build(self, ui):
        ui.slider('Flight width', 'orbit_x', 0, 180)
        ui.slider('Flight height', 'orbit_y', 0, 100)
        ui.slider('Loop seconds', 'period', 1, 15, 3)
