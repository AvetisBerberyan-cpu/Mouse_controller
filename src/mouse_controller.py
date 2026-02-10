from pymouse import PyMouse
from src.utils import map_coordinates

class MouseController:
    def __init__(self):
        self.mouse = PyMouse()

    def move_cursor(self, x_norm, y_norm):
        x, y = map_coordinates(x_norm, y_norm)
        self.mouse.move(x, y)

    def click(self, button="left"):
        x, y = self.mouse.position()
        btn = 1 if button == "left" else 2
        self.mouse.click(x, y, btn)
