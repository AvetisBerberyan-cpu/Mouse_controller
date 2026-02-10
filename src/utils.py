import pyautogui

SCREEN_WIDTH, SCREEN_HEIGHT = pyautogui.size()


CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480

def map_coordinates(x_cam, y_cam, camera_width=640, camera_height=480):
    """
    Map camera pixel coordinates to screen pixels
    """
    x_norm = x_cam / camera_width
    y_norm = y_cam / camera_height

    screen_x = int(x_norm * SCREEN_WIDTH)
    screen_y = int(y_norm * SCREEN_HEIGHT)
    return screen_x, screen_y
