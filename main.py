import cv2
import numpy as np
import mediapipe as mp
import subprocess
from collections import deque
import time

class AirCanvas:
    def __init__(self):
        # Initialize MediaPipe Hands with lowest complexity for max FPS
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            model_complexity=0, # Lowest complexity = Highest speed
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        self.mp_draw = mp.solutions.drawing_utils

        # Colors (BGR format)
        self.colors = [
            (255, 0, 0),    # Blue
            (0, 255, 0),    # Green
            (0, 0, 255),    # Red
            (255, 0, 255)   # Magenta
        ]
        self.color_names = ["BLUE", "GREEN", "RED", "MAGENTA", "ERASER", "CLEAR"]
        self.color_index = 0
        
        # Canvas and points storage
        # Index 0: Blue, 1: Green, 2: Red, 3: Magenta, 4: Eraser
        self.points = [deque(maxlen=1024) for _ in range(5)]
        
        # UI Settings
        self.window_name = "Air Canvas Pro"
        self.header_height = 100
        self.canvas = None
        
        # Performance/FPS tracking
        self.prev_time = 0
        self.curr_time = 0
        self.fps = 0
        self.selection_cooldown = 0
        self.cooldown_limit = 15 # frames
        
        # Get Screen Resolution for Fullscreen centering
        self.screen_w, self.screen_h = self.get_screen_resolution()

    def get_screen_resolution(self):
        try:
            output = subprocess.check_output("xrandr --current | grep '*' | awk '{print $1}'", shell=True).decode()
            res = output.split('\n')[0].split('x')
            return int(res[0]), int(res[1])
        except:
            return 1920, 1080 # High-quality fallback

    def setup_canvas(self, frame_shape):
        if self.canvas is None:
            self.canvas = np.zeros(frame_shape, dtype=np.uint8)

    def draw_ui(self, frame):
        h, w, _ = frame.shape
        btn_w = w // 6
        
        # Header background
        cv2.rectangle(frame, (0, 0), (w, self.header_height), (45, 45, 45), -1)
        
        for i, name in enumerate(self.color_names):
            color = (120, 120, 120)
            if i < 4: color = self.colors[i]
            elif i == 4: color = (100, 100, 100) # Eraser
            else: color = (200, 200, 200) # Clear
            
            x_start = i * btn_w
            # Draw button background
            cv2.rectangle(frame, (x_start + 5, 10), (x_start + btn_w - 5, 90), color, -1)
            
            # Highlight selected
            if i == self.color_index:
                cv2.rectangle(frame, (x_start + 2, 5), (x_start + btn_w - 2, 95), (255, 255, 255), 2)
            
            # Text
            text_color = (255, 255, 255) if i != 5 else (0, 0, 0)
            cv2.putText(frame, name, (x_start + 15, 60), cv2.FONT_HERSHEY_DUPLEX, 0.6, text_color, 1)

        # Status Bar
        cv2.rectangle(frame, (0, h - 40), (w, h), (30, 30, 30), -1)
        status_text = f"Color: {self.color_names[self.color_index]} | FPS: {int(self.fps)}"
        cv2.putText(frame, status_text, (20, h - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

    def process_frame(self, frame):
        # Mirror frame
        frame = cv2.flip(frame, 1)
        h, w, c = frame.shape
        self.setup_canvas((h, w, c))
        
        # Calculate FPS
        self.curr_time = time.time()
        self.fps = 1 / (self.curr_time - self.prev_time) if (self.curr_time - self.prev_time) > 0 else 0
        self.prev_time = self.curr_time
        
        # Optimization: Resize for MediaPipe
        small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
        rgb_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
        
        result = self.hands.process(rgb_frame)
        
        drawing_mode = False
        
        if result.multi_hand_landmarks:
            for hand_landmarks in result.multi_hand_landmarks:
                # Map landmarks back to original size
                idx_tip = hand_landmarks.landmark[8]
                mid_tip = hand_landmarks.landmark[12]
                idx_pip = hand_landmarks.landmark[6]
                mid_pip = hand_landmarks.landmark[10]

                ix, iy = int(idx_tip.x * w), int(idx_tip.y * h)
                mx, my = int(mid_tip.x * w), int(mid_tip.y * h)

                # Gestures (Tip y < PIP y means finger is up)
                fingers = []
                # Index
                fingers.append(hand_landmarks.landmark[8].y < hand_landmarks.landmark[6].y)
                # Middle
                fingers.append(hand_landmarks.landmark[12].y < hand_landmarks.landmark[10].y)
                # Ring
                fingers.append(hand_landmarks.landmark[16].y < hand_landmarks.landmark[14].y)
                # Pinky
                fingers.append(hand_landmarks.landmark[20].y < hand_landmarks.landmark[18].y)
                # Thumb (Horizontal comparison usually better for thumb)
                # For simplicity, we'll check tip y vs mcp y for thumb too
                fingers.append(hand_landmarks.landmark[4].y < hand_landmarks.landmark[2].y)

                # Indicator
                cv2.circle(frame, (ix, iy), 8, (255, 255, 255), -1)

                # Gesture logic updated: 5-finger clear removed as requested
                # Index and Middle UP -> Selection Mode
                if fingers[0] and fingers[1] and not fingers[2] and not fingers[3]:
                    if iy < self.header_height and self.selection_cooldown == 0:
                        btn_idx = ix // (w // 6)
                        if btn_idx < 6:
                            if btn_idx == 5: # Clear
                                self.points = [deque(maxlen=1024) for _ in range(5)]
                                self.canvas[:, :, :] = 0
                            else:
                                self.color_index = btn_idx
                            self.selection_cooldown = self.cooldown_limit
                
                # Only Index UP -> Drawing Mode
                elif fingers[0] and not fingers[1]:
                    drawing_mode = True
                    if iy > self.header_height:
                        curr_point = (ix, iy)
                        if self.points[self.color_index] and self.points[self.color_index][0] is not None:
                            prev_point = self.points[self.color_index][0]
                            # Draw ONLY the new segment onto the canvas
                            if self.color_index == 4: # Eraser logic
                                cv2.line(self.canvas, prev_point, curr_point, (0, 0, 0), 40)
                            else:
                                cv2.line(self.canvas, prev_point, curr_point, self.colors[self.color_index], 5)
                        
                        self.points[self.color_index].appendleft(curr_point)
        
        if not drawing_mode:
            # Add break in lines
            for i in range(5):
                if len(self.points[i]) > 0 and self.points[i][0] is not None:
                    self.points[i].appendleft(None)

        if self.selection_cooldown > 0:
            self.selection_cooldown -= 1

        # Optimization: The history loop below is REMOVED as we now draw incrementally
        # for i, color_points in enumerate(self.points):
        #     for j in range(1, len(color_points)):
        #         ...

        # Batch Merge (Optimization)
        canvas_gray = cv2.cvtColor(self.canvas, cv2.COLOR_BGR2GRAY)
        _, mask = cv2.threshold(canvas_gray, 1, 255, cv2.THRESH_BINARY)
        mask_inv = cv2.bitwise_not(mask)
        
        img_bg = cv2.bitwise_and(frame, frame, mask=mask_inv)
        img_fg = cv2.bitwise_and(self.canvas, self.canvas, mask=mask)
        frame = cv2.add(img_bg, img_fg)
        
        self.draw_ui(frame)
        
        # Calculate aspect ratio to avoid stretching
        h, w = frame.shape[:2]
        screen_aspect = self.screen_w / self.screen_h
        frame_aspect = w / h
        
        if frame_aspect > screen_aspect:
            # Frame is wider than screen - scale by width
            new_w = self.screen_w
            new_h = int(new_w / frame_aspect)
        else:
            # Frame is taller than screen - scale by height
            new_h = self.screen_h
            new_w = int(new_h * frame_aspect)
            
        resized = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
        
        # Create a black background of screen size
        final_frame = np.zeros((self.screen_h, self.screen_w, 3), dtype=np.uint8)
        
        # Center the resized frame on the black background
        x_offset = (self.screen_w - new_w) // 2
        y_offset = (self.screen_h - new_h) // 2
        final_frame[y_offset:y_offset+new_h, x_offset:x_offset+new_w] = resized
        
        return final_frame

    def run(self):
        cap = cv2.VideoCapture(0)
        # Performance optimization: set buffer size
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 2)
        
        if not cap.isOpened():
            print("Error: Webcam not found.")
            return

        # Setup Fullscreen Window - aggressive approach
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        cv2.setWindowProperty(self.window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        
        # Try to set standard resolution for the camera (balancing quality and speed)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        while True:
            success, frame = cap.read()
            if not success:
                break

            processed = self.process_frame(frame)
            cv2.imshow(self.window_name, processed)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    app = AirCanvas()
    app.run()
