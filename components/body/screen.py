from ..base import Panel


class BodyScreen(Panel):
    def build(self, ui):
        ui.button('Apply a library texture', ui.texture)
