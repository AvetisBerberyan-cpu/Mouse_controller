import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import urllib.request
import os

class HandTracker:
    def __init__(self, max_hands=1, detection_confidence=0.7, tracking_confidence=0.7):
        self.max_hands = max_hands
        self.detection_confidence = detection_confidence
        self.tracking_confidence = tracking_confidence
        
        # Download model if not exists
        model_path = 'hand_landmarker.task'
        if not os.path.exists(model_path):
            print("Downloading hand landmarker model...")
            url = 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task'
            urllib.request.urlretrieve(url, model_path)
            print("Model downloaded!")
        
        # Initialize hands using new API
        base_options = python.BaseOptions(model_asset_path=model_path)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.VIDEO,
            num_hands=self.max_hands,
            min_hand_detection_confidence=self.detection_confidence,
            min_tracking_confidence=self.tracking_confidence
        )
        self.landmarker = vision.HandLandmarker.create_from_options(options)
        
        self.results = None
        self.frame_timestamp_ms = 0

    def find_hands(self, frame, draw=True):
        """Detect hands and draw landmarks"""
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        
        # Process frame
        self.results = self.landmarker.detect_for_video(mp_image, self.frame_timestamp_ms)
        self.frame_timestamp_ms += 1
        
        # Draw landmarks
        if self.results.hand_landmarks and draw:
            for hand_landmarks in self.results.hand_landmarks:
                # Draw each landmark
                for landmark in hand_landmarks:
                    x = int(landmark.x * frame.shape[1])
                    y = int(landmark.y * frame.shape[0])
                    cv2.circle(frame, (x, y), 5, (0, 255, 0), -1)
                
                # Draw connections
                connections = [
                    (0, 1), (1, 2), (2, 3), (3, 4),  # Thumb
                    (0, 5), (5, 6), (6, 7), (7, 8),  # Index
                    (5, 9), (9, 10), (10, 11), (11, 12),  # Middle
                    (9, 13), (13, 14), (14, 15), (15, 16),  # Ring
                    (13, 17), (17, 18), (18, 19), (19, 20),  # Pinky
                    (0, 17)  # Palm
                ]
                for connection in connections:
                    start_idx, end_idx = connection
                    start = hand_landmarks[start_idx]
                    end = hand_landmarks[end_idx]
                    start_point = (int(start.x * frame.shape[1]), int(start.y * frame.shape[0]))
                    end_point = (int(end.x * frame.shape[1]), int(end.y * frame.shape[0]))
                    cv2.line(frame, start_point, end_point, (255, 0, 0), 2)
        
        return frame

    def get_finger_tip_position(self, hand_index=0, finger_index=8):
        """Return normalized (x, y) of a specific finger tip"""
        if self.results.hand_landmarks and len(self.results.hand_landmarks) > hand_index:
            hand = self.results.hand_landmarks[hand_index]
            x = hand[finger_index].x
            y = hand[finger_index].y
            return x, y
        return None, None