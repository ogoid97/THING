from ..base import Panel


class ButtonScreen(Panel):
    def build(self, ui):
        ui.note('Choose a click action below. Buttons can float outside the body.')
