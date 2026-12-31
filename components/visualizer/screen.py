from ..base import Panel


class VisualizerScreen(Panel):
    def build(self, ui):
        ui.choice('Display style', 'style', ['bars','scope','radial','meters'])
        ui.button('Load a local track', ui.load_track)
