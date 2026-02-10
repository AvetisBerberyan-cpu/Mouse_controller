import cv2
import math
import time
import pyautogui
from src.camera import Camera
from src.hand_tracker import HandTracker
from src.mouse_controller import MouseController

# ---------------- CONFIG ----------------
SCREEN_WIDTH, SCREEN_HEIGHT = pyautogui.size()
SMOOTHING = 7

# Gesture thresholds
CURSOR_MOVE_THRESHOLD = 0.05
LEFT_CLICK_THRESHOLD = 0.04
RIGHT_CLICK_THRESHOLD = 0.04
DRAG_THRESHOLD = 0.03
SCROLL_VERTICAL_THRESHOLD = 0.10
DOUBLE_CLICK_THRESHOLD = 0.04

# Delays to prevent accidental repeated actions
LEFT_CLICK_DELAY = 0.3
RIGHT_CLICK_DELAY = 0.3
DOUBLE_CLICK_DELAY = 0.5
SCROLL_DELAY = 0.05

# ---------------- STATE ----------------
prev_x, prev_y = 0, 0
last_left_click_time = 0
last_right_click_time = 0
last_double_click_time = 0
last_scroll_time = 0
dragging = False
was_pinching_for_drag = False

# ---------------- UTILS ----------------
def distance(point1, point2):
    """Calculate Euclidean distance between two points"""
    if point1 == (None, None) or point2 == (None, None):
        return None
    if None in point1 or None in point2:
        return None
    x1, y1 = point1
    x2, y2 = point2
    return math.hypot(x2 - x1, y2 - y1)

# ---------------- MAIN ----------------
def main():
    global prev_x, prev_y
    global last_left_click_time, last_right_click_time, last_double_click_time, last_scroll_time
    global dragging, was_pinching_for_drag

    cam = Camera()
    tracker = HandTracker()
    mouse = MouseController()

    print("=== Virtual Touchpad Started ===")
    print("Gestures:")
    print("  • Cursor Move: Pinch index + middle fingers")
    print("  • Left Click: Pinch index + thumb (quick)")
    print("  • Right Click: Pinch middle + thumb")
    print("  • Drag & Drop: Hold index + thumb tight (< 0.03)")
    print("  • Scroll: Pinch index + ring, move hand up/down")
    print("  • Double Click: Pinch ring + thumb")
    print("Press ESC to exit\n")

    try:
        while True:
            frame = cam.get_frame()
            if frame is None:
                break

            # Detect hands and draw landmarks
            frame = tracker.find_hands(frame)

            # Get all finger tips
            index_finger = tracker.get_finger_tip_position(finger_index=8)
            middle_finger = tracker.get_finger_tip_position(finger_index=12)
            ring_finger = tracker.get_finger_tip_position(finger_index=16)
            thumb_tip = tracker.get_finger_tip_position(finger_index=4)

            now = time.time()

            # Check if hand is detected
            hand_detected = index_finger != (None, None)

            # Release drag if hand is lost
            if not hand_detected and dragging:
                mouse.mouse.release(int(prev_x), int(prev_y))
                dragging = False
                was_pinching_for_drag = False
                print("⚠ Hand lost - drag released")

            # Calculate all distances once
            index_middle_dist = distance(index_finger, middle_finger)
            index_thumb_dist = distance(index_finger, thumb_tip)
            middle_thumb_dist = distance(middle_finger, thumb_tip)
            ring_thumb_dist = distance(ring_finger, thumb_tip)

            # ========== PRIORITY 1: DRAG & DROP ==========
            if index_thumb_dist is not None and index_thumb_dist < DRAG_THRESHOLD:
                was_pinching_for_drag = True
                if not dragging:
                    mouse.mouse.press(int(prev_x), int(prev_y))
                    dragging = True
                    print("🖱 Drag started")
            else:
                if dragging:
                    mouse.mouse.release(int(prev_x), int(prev_y))
                    dragging = False
                    was_pinching_for_drag = False
                    print("🖱 Drag released")

            # ========== PRIORITY 2: CLICKS (only when NOT dragging) ==========
            if not dragging and not was_pinching_for_drag:
                if index_thumb_dist is not None and index_thumb_dist < LEFT_CLICK_THRESHOLD:
                    if now - last_left_click_time > LEFT_CLICK_DELAY:
                        mouse.click("left")
                        last_left_click_time = now
                        print("👆 Left click")

                elif middle_thumb_dist is not None and middle_thumb_dist < RIGHT_CLICK_THRESHOLD:
                    if now - last_right_click_time > RIGHT_CLICK_DELAY:
                        mouse.click("right")
                        last_right_click_time = now
                        print("👆 Right click")

                elif ring_thumb_dist is not None and ring_thumb_dist < DOUBLE_CLICK_THRESHOLD:
                    if now - last_double_click_time > DOUBLE_CLICK_DELAY:
                        mouse.click("left")
                        time.sleep(0.05)
                        mouse.click("left")
                        last_double_click_time = now
                        print("👆👆 Double click")

            # ========== PRIORITY 3: SCROLL ==========
            index_ring_dist = distance(index_finger, ring_finger)
            if index_ring_dist is not None and index_ring_dist < 0.06:
                if not dragging and (index_thumb_dist is None or index_thumb_dist > 0.08):
                    hand_y = (index_finger[1] + ring_finger[1]) / 2
                    scroll_delta = 0.5 - hand_y
                    if abs(scroll_delta) > 0.15:
                        if now - last_scroll_time > SCROLL_DELAY:
                            scroll_amount = int(scroll_delta * 100)
                            mouse.mouse.scroll(scroll_amount)
                            last_scroll_time = now
                            direction = "↑ UP" if scroll_delta > 0 else "↓ DOWN"
                            cv2.putText(frame, f"Scroll {direction}", (10, 60),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)

            # ========== PRIORITY 4: CURSOR MOVEMENT ==========
            if index_middle_dist is not None and index_middle_dist < CURSOR_MOVE_THRESHOLD:
                # Midpoint of index and middle fingers
                x_norm = (index_finger[0] + middle_finger[0]) / 2
                y_norm = (index_finger[1] + middle_finger[1]) / 2

                # Full-screen mapping (0..1)
                x_norm = min(max(x_norm, 0), 1)
                y_norm = min(max(y_norm, 0), 1)

                # Map to screen coordinates
                x_screen = int(x_norm * SCREEN_WIDTH)
                y_screen = int(y_norm * SCREEN_HEIGHT)

                # Smooth movement
                x_screen = prev_x + (x_screen - prev_x) / SMOOTHING
                y_screen = prev_y + (y_screen - prev_y) / SMOOTHING
                prev_x, prev_y = x_screen, y_screen

                # Move system cursor
                mouse.mouse.move(int(x_screen), int(y_screen))

                # Draw cursor on camera frame
                cam_x = int(x_norm * frame.shape[1])
                cam_y = int(y_norm * frame.shape[0])
                color = (0, 0, 255) if dragging else (0, 255, 0)
                cv2.circle(frame, (cam_x, cam_y), 10, color, 2)

            # ========== VISUAL FEEDBACK ==========
            status_text = []
            if dragging:
                status_text.append("DRAGGING")
            if now - last_left_click_time < 0.2:
                status_text.append("LEFT CLICK")
            if now - last_right_click_time < 0.2:
                status_text.append("RIGHT CLICK")

            if status_text:
                cv2.putText(frame, " | ".join(status_text), (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

            # Show camera feed
            cv2.imshow("Virtual Touchpad", frame)

            # Exit on ESC
            if cv2.waitKey(1) & 0xFF == 27:
                break

    except KeyboardInterrupt:
        print("\n⚠ Interrupted by user")
    finally:
        if dragging:
            mouse.mouse.release(int(prev_x), int(prev_y))
            print("🖱 Drag released on exit")
        cam.release()
        cv2.destroyAllWindows()
        print("=== Virtual Touchpad Stopped ===")

if __name__ == "__main__":
    main()
