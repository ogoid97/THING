from ..base import Panel


class VisualizerScreen(Panel):
    def build(self, ui):
        ui.choice('Display style', 'style', ['bars','scope','radial','meters'])
        ui.button('Bar colour', lambda: ui.action('ink'))
        ui.button('Apply a texture to the bars', ui.texture)
        ui.button('Remove texture', ui.remove_texture)
        ui.button('Colour key the texture', lambda: (setattr(ui.s, 'key_target', 'texture'), ui.go('Key')))
        ui.button('Colour key the visualizer', lambda: (setattr(ui.s, 'key_target', 'art'), ui.go('Key')))
        ui.note('Texture % under Artwork and texture blends the material with the bar colour. Tint recolours the bars and any artwork. The visualizer key removes a colour from the finished result, so keying the dark texture leaves only its bright lines, and keying the bar colour removes the bars.')
        ui.button('Load a local track', ui.load_track)
