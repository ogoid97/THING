from ..base import Panel


class DisplayScreen(Panel):
    def build(self, ui):
        ui.button('Hide or show LCD', lambda: ui.action('display'))
        ui.button('Edit rows and menu', lambda: ui.go('Menu'))
