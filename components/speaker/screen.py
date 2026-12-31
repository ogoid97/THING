from ..base import Panel


class SpeakerScreen(Panel):
    def build(self, ui):
        ui.note('Choose Bass below. Pulse changes cone scale. Z changes parallax.')
        ui.button('Load a local track', ui.load_track)
