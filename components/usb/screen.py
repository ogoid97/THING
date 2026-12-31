from ..base import Panel


class USBScreen(Panel):
    def build(self, ui):
        ui.button('Open ESP flasher', lambda: ui.go('Apps'))
        ui.note('Set offline, online, busy, ok and error images with Frame.')
