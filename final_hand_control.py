import cv2
import mediapipe as mp
import tkinter as tk
import pyautogui
import math
import threading
import time

pyautogui.FAILSAFE = False

class FinalHandControl:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Hand Control System 🤚")
        self.root.geometry("600x400")
        self.root.configure(bg='#2c3e50')
        
        # MediaPipe
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
        self.mp_draw = mp.solutions.drawing_utils
        
        # Variables
        self.cap = None
        self.is_running = False
        self.control_enabled = False
        self.screen_width, self.screen_height = pyautogui.size()
        self.click_cooldown = 0
        self.is_holding = False
        
        # Smoothing for better drawing
        self.prev_x, self.prev_y = 0, 0
        self.smoothing_factor = 0.3  # Lower = smoother
        pyautogui.MINIMUM_DURATION = 0  # Faster mouse movement
        pyautogui.MINIMUM_SLEEP = 0
        
        self.setup_ui()
        
    def setup_ui(self):
        tk.Label(self.root, text="🤚 Hand Control System", 
                font=("Arial", 18, "bold"), fg="white", bg='#2c3e50').pack(pady=20)
        
        self.status_var = tk.StringVar(value="Ready")
        tk.Label(self.root, textvariable=self.status_var, 
                font=("Arial", 12), fg="#ecf0f1", bg='#2c3e50').pack(pady=5)
        
        self.gesture_var = tk.StringVar(value="No gesture")
        tk.Label(self.root, textvariable=self.gesture_var, 
                font=("Arial", 14, "bold"), fg="#2ecc71", bg='#2c3e50').pack(pady=10)
        
        btn_frame = tk.Frame(self.root, bg='#2c3e50')
        btn_frame.pack(pady=20)
        
        self.camera_btn = tk.Button(btn_frame, text="Start Camera", 
                                   command=self.toggle_camera, 
                                   bg="#27ae60", fg="white", 
                                   font=("Arial", 12, "bold"), padx=20, pady=8)
        self.camera_btn.pack(side=tk.LEFT, padx=10)
        
        self.control_btn = tk.Button(btn_frame, text="Enable Control", 
                                    command=self.toggle_control, 
                                    bg="#f39c12", fg="white", 
                                    font=("Arial", 12, "bold"), padx=20, pady=8, 
                                    state=tk.DISABLED)
        self.control_btn.pack(side=tk.LEFT, padx=10)
        
        instructions = """
🎯 Controls:
👆 Index finger → Move cursor
🤏 Pinch → Left click  
✌️ Victory → Right click
🖐️ 3 fingers → Click & Hold/Drag
👍 Thumbs up → Scroll up
👎 Thumbs down → Scroll down
✊ Fist → Stop/Release

🚨 ESC = Emergency stop
        """
        tk.Label(self.root, text=instructions, 
                font=("Arial", 10), fg="#ecf0f1", bg='#2c3e50').pack(pady=20)
    
    def calculate_distance(self, p1, p2):
        return math.sqrt((p1.x - p2.x)**2 + (p1.y - p2.y)**2)
    
    def detect_gesture(self, landmarks):
        thumb_tip = landmarks[4]
        thumb_ip = landmarks[3]
        index_tip = landmarks[8]
        index_pip = landmarks[6]
        middle_tip = landmarks[12]
        middle_pip = landmarks[10]
        ring_tip = landmarks[16]
        ring_pip = landmarks[14]
        pinky_tip = landmarks[20]
        pinky_pip = landmarks[18]
        
        # Simple finger counting
        fingers = []
        
        # Thumb - check horizontal position
        if thumb_tip.x > thumb_ip.x:
            fingers.append(1)
        else:
            fingers.append(0)
        
        # Index finger
        fingers.append(1 if index_tip.y < index_pip.y else 0)
        
        # Middle finger  
        fingers.append(1 if middle_tip.y < middle_pip.y else 0)
        
        # Ring finger
        fingers.append(1 if ring_tip.y < ring_pip.y else 0)
        
        # Pinky finger
        fingers.append(1 if pinky_tip.y < pinky_pip.y else 0)
        
        pinch_distance = self.calculate_distance(thumb_tip, index_tip)
        total_fingers = sum(fingers)
        
        # Debug print (comment out for better performance)
        # print(f"Fingers: {fingers}, Total: {total_fingers}")
        
        # Gesture detection - More flexible
        if fingers[1] == 1 and fingers[2] == 1 and fingers[3] == 1 and fingers[4] == 0:  # 3 fingers
            return "CLICK_HOLD", (index_tip.x, index_tip.y)
        elif fingers[1] == 1 and fingers[2] == 1 and fingers[3] == 0 and fingers[4] == 0:  # Victory
            return "RIGHT_CLICK", (index_tip.x, index_tip.y)
        elif fingers[1] == 1 and total_fingers <= 2:  # Index finger up (with or without thumb)
            if pinch_distance < 0.05:  # Close to thumb = click
                return "LEFT_CLICK", (index_tip.x, index_tip.y)
            else:  # Far from thumb = move
                return "MOVE", (index_tip.x, index_tip.y)
        elif fingers[0] == 1 and total_fingers == 1:  # Only thumb
            if thumb_tip.y < thumb_ip.y:
                return "SCROLL_UP", (index_tip.x, index_tip.y)
            else:
                return "SCROLL_DOWN", (index_tip.x, index_tip.y)
        elif total_fingers == 0:  # Fist
            return "STOP", None
        else:
            return "MOVE", (index_tip.x, index_tip.y)  # Default to move if unsure
    
    def control_computer(self, gesture, position):
        if not self.control_enabled:
            return
            
        if gesture == "MOVE" and position:
            x, y = position
            screen_x = int(x * self.screen_width)
            screen_y = int(y * self.screen_height)
            
            # Smooth movement
            if self.prev_x == 0 and self.prev_y == 0:
                self.prev_x, self.prev_y = screen_x, screen_y
            
            smooth_x = int(self.prev_x * (1 - self.smoothing_factor) + screen_x * self.smoothing_factor)
            smooth_y = int(self.prev_y * (1 - self.smoothing_factor) + screen_y * self.smoothing_factor)
            
            pyautogui.moveTo(smooth_x, smooth_y, duration=0)
            self.prev_x, self.prev_y = smooth_x, smooth_y
            
        elif gesture == "LEFT_CLICK" and self.click_cooldown <= 0:
            # Left click
            pyautogui.click()
            self.click_cooldown = 15
            
        elif gesture == "RIGHT_CLICK" and self.click_cooldown <= 0:
            # Right click
            pyautogui.rightClick()
            self.click_cooldown = 15
            
        elif gesture == "CLICK_HOLD" and position:
            x, y = position
            screen_x = int(x * self.screen_width)
            screen_y = int(y * self.screen_height)
            
            # Smooth drawing movement
            if self.prev_x == 0 and self.prev_y == 0:
                self.prev_x, self.prev_y = screen_x, screen_y
            
            smooth_x = int(self.prev_x * (1 - self.smoothing_factor) + screen_x * self.smoothing_factor)
            smooth_y = int(self.prev_y * (1 - self.smoothing_factor) + screen_y * self.smoothing_factor)
            
            if not self.is_holding:
                # Starting drag
                pyautogui.mouseDown(smooth_x, smooth_y, button='left')
                self.is_holding = True
            else:
                pyautogui.moveTo(smooth_x, smooth_y, duration=0)
            
            self.prev_x, self.prev_y = smooth_x, smooth_y
                
        elif gesture == "SCROLL_UP" and self.click_cooldown <= 0:
            # Scrolling up
            pyautogui.scroll(3)
            self.click_cooldown = 10
            
        elif gesture == "SCROLL_DOWN" and self.click_cooldown <= 0:
            # Scrolling down
            pyautogui.scroll(-3)
            self.click_cooldown = 10
            
        elif gesture in ["STOP", "UNKNOWN"] and self.is_holding:
            # Releasing drag
            pyautogui.mouseUp(button='left')
            self.is_holding = False
        
        if gesture not in ["CLICK_HOLD", "MOVE"] and self.is_holding:
            pyautogui.mouseUp(button='left')
            self.is_holding = False
        
        if self.click_cooldown > 0:
            self.click_cooldown -= 1
    
    def detection_loop(self):
        while self.is_running:
            ret, frame = self.cap.read()
            if not ret:
                break
                
            frame = cv2.flip(frame, 1)
            results = self.hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            
            gesture_text = "No hand detected"
            
            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    self.mp_draw.draw_landmarks(frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS,
                        self.mp_draw.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=4),
                        self.mp_draw.DrawingSpec(color=(255, 0, 255), thickness=3))
                    
                    gesture, position = self.detect_gesture(hand_landmarks.landmark)
                    self.control_computer(gesture, position)
                    
                    gesture_names = {
                        "MOVE": "🖱️ Moving", "LEFT_CLICK": "👆 Left click", "RIGHT_CLICK": "✌️ Right click", 
                        "CLICK_HOLD": "🖐️ Click & Hold", "SCROLL_UP": "👍 Scroll up", "SCROLL_DOWN": "👎 Scroll down",
                        "STOP": "✊ Stopped", "UNKNOWN": "❓ Unknown"
                    }
                    gesture_text = gesture_names.get(gesture, "Unknown")
                    
                    cv2.putText(frame, gesture_text, (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    cv2.putText(frame, "CONTROL: ON" if self.control_enabled else "CONTROL: OFF", 
                               (10, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.8, 
                               (0, 255, 0) if self.control_enabled else (0, 0, 255), 2)
            
            self.root.after(0, lambda: self.gesture_var.set(gesture_text))
            cv2.imshow('Hand Control', frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q') or key == 27:
                if key == 27:
                    self.control_enabled = False
                    self.root.after(0, self.update_control_ui)
                self.stop_camera()
                break
                
            time.sleep(0.01)  # Faster frame rate for smoother drawing
    
    def start_camera(self):
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            self.status_var.set("❌ Cannot open camera")
            return
            
        self.is_running = True
        self.camera_btn.config(text="Stop Camera", bg="#e74c3c")
        self.control_btn.config(state=tk.NORMAL)
        self.status_var.set("📹 Camera running")
        
        threading.Thread(target=self.detection_loop, daemon=True).start()
    
    def stop_camera(self):
        self.is_running = False
        self.control_enabled = False
        
        if self.is_holding:
            pyautogui.mouseUp(button='left')
            self.is_holding = False
        
        if self.cap:
            self.cap.release()
        cv2.destroyAllWindows()
        
        self.camera_btn.config(text="Start Camera", bg="#27ae60")
        self.control_btn.config(state=tk.DISABLED)
        self.status_var.set("📷 Camera stopped")
        self.gesture_var.set("No gesture")
        self.update_control_ui()
    
    def toggle_camera(self):
        if not self.is_running:
            self.start_camera()
        else:
            self.stop_camera()
    
    def toggle_control(self):
        self.control_enabled = not self.control_enabled
        self.update_control_ui()
    
    def update_control_ui(self):
        if self.control_enabled:
            self.control_btn.config(text="Disable Control", bg="#e74c3c")
        else:
            self.control_btn.config(text="Enable Control", bg="#f39c12")
    
    def run(self):
        self.root.bind('<Escape>', lambda e: setattr(self, 'control_enabled', False) or self.update_control_ui())
        self.root.protocol("WM_DELETE_WINDOW", self.stop_camera)
        self.root.mainloop()

if __name__ == "__main__":
    app = FinalHandControl()
    app.run()