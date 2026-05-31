"""
Droid Vision Component
Detects hand gestures and facial expressions using MediaPipe
Publishes to MQTT topics: gesture/state, face/expression
"""

import cv2
import mediapipe as mp
import paho.mqtt.client as mqtt
import json
import os
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# MQTT Configuration
MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))

# MediaPipe setup
mp_hands = mp.solutions.hands
mp_face_mesh = mp.solutions.face_mesh
mp_drawing = mp.solutions.drawing_utils

class VisionComponent:
    def __init__(self):
        self.mqtt_client = mqtt.Client()
        self.mqtt_connected = False
        self.setup_mqtt()
        
        self.hands = mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        
        self.face_mesh = mp_face_mesh.FaceMesh(
            static_image_mode=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            raise RuntimeError("Failed to open webcam")
        
        # Track current state for display and debouncing
        self.current_gesture = "idle"
        self.current_expression = "neutral"
        self.last_published_gesture = None
        self.last_published_expression = None
        
        logger.info("Vision component initialized")
    
    def setup_mqtt(self):
        """Connect to MQTT broker"""
        self.mqtt_client.on_connect = self.on_connect
        self.mqtt_client.on_disconnect = self.on_disconnect
        
        try:
            self.mqtt_client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
            self.mqtt_client.loop_start()
            # Will set mqtt_connected in on_connect callback
            logger.info(f"Attempting MQTT connection to {MQTT_BROKER}:{MQTT_PORT}")
        except Exception as e:
            logger.warning(f"Failed to connect to MQTT broker at {MQTT_BROKER}:{MQTT_PORT}: {e}")
            logger.warning("Continuing without MQTT — detections will be logged locally")
            self.mqtt_client = None
            self.mqtt_connected = False
    
    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            logger.info("MQTT connected successfully")
            self.mqtt_connected = True
        else:
            logger.error(f"MQTT connection failed with code {rc}")
    
    def on_disconnect(self, client, userdata, rc):
        if rc != 0:
            logger.warning(f"Unexpected MQTT disconnection: {rc}")
    
    def detect_gesture(self, hand_landmarks, handedness):
        """
        Analyze hand landmarks and return gesture type.
        Returns: "forward", "left", "right", "stop", or "idle"

        Finger extension: tip.y < pip.y (y increases downward in image space).
        Tilt: measured by horizontal offset of middle-finger MCP (lm[9]) vs wrist (lm[0])
        on the mirrored frame — positive dx = tilted right, negative = tilted left.
        """
        try:
            lm = hand_landmarks.landmark

            # Finger extended = tip above PIP in image (lower y value)
            fingers_extended = [
                lm[8].y < lm[6].y,   # index
                lm[12].y < lm[10].y,  # middle
                lm[16].y < lm[14].y,  # ring
                lm[20].y < lm[18].y,  # pinky
            ]
            extended_count = sum(fingers_extended)

            # Fist = stop
            if extended_count == 0:
                return "stop"

            # Open hand (3+ fingers up) = directional based on tilt
            if extended_count >= 3:
                wrist_x = lm[0].x
                mid_mcp_x = lm[9].x
                dx = mid_mcp_x - wrist_x

                if dx < -0.08:
                    return "left"
                elif dx > 0.08:
                    return "right"
                else:
                    return "forward"

            return "idle"

        except Exception:
            return "idle"
    
    def detect_expression(self, face_landmarks):
        """
        Analyze face landmarks with NORMALIZATION to work at any head distance/angle.
        Normalize by face bounding box so relative proportions stay consistent.
        Returns: "smile", "surprised", "neutral", "frown"
        """
        try:
            landmarks = face_landmarks.landmark
            
            # Get face bounding box for normalization
            face_x_coords = [lm.x for lm in landmarks]
            face_y_coords = [lm.y for lm in landmarks]
            face_width = max(face_x_coords) - min(face_x_coords)
            face_height = max(face_y_coords) - min(face_y_coords)
            
            if face_width < 0.01 or face_height < 0.01:
                return "neutral"
            
            # Mouth landmarks: 61 (right), 291 (left), 17 (bottom center)
            mouth_left = landmarks[61]
            mouth_right = landmarks[291]
            mouth_bottom = landmarks[17]
            
            # Eyes: right (159, 145), left (386, 374)
            right_eye_top = landmarks[159]
            right_eye_bottom = landmarks[145]
            left_eye_top = landmarks[386]
            left_eye_bottom = landmarks[374]
            
            # NORMALIZED calculations (divide by face size)
            # Mouth curvature: positive = smile
            mouth_corners_y = (mouth_left.y + mouth_right.y) / 2
            mouth_curve = (mouth_corners_y - mouth_bottom.y) / face_height
            
            # Eye openness: higher = more open = surprised
            right_eye_open = abs(right_eye_top.y - right_eye_bottom.y) / face_height
            left_eye_open = abs(left_eye_top.y - left_eye_bottom.y) / face_height
            eye_openness = (right_eye_open + left_eye_open) / 2
            
            # Mouth width: wider = more expressive
            mouth_width = abs(mouth_left.x - mouth_right.x) / face_width
            
            # Debug: log normalized values
            logger.debug(f"[NORMALIZED] curve:{mouth_curve:.3f}, eye_open:{eye_openness:.3f}, mouth_width:{mouth_width:.3f}")
            
            # Detection logic with normalized thresholds (position-invariant)
            if mouth_curve > 0.04 and mouth_width > 0.15:
                logger.info("→ SMILE detected")
                return "smile"
            elif eye_openness > 0.13:
                logger.info("→ SURPRISED detected")
                return "surprised"
            elif mouth_curve < -0.03 and mouth_width < 0.12:
                logger.info("→ FROWN detected")
                return "frown"
            else:
                return "neutral"
        
        except Exception as e:
            logger.debug(f"Error detecting expression: {e}")
            return "neutral"
    
    def run(self):
        """Main vision loop"""
        logger.info("Starting vision capture...")
        
        while True:
            ret, frame = self.cap.read()
            if not ret:
                logger.error("Failed to read frame from webcam")
                break
            
            # Flip frame for selfie-view
            frame = cv2.flip(frame, 1)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Detect hands
            hand_results = self.hands.process(rgb_frame)
            if hand_results.multi_hand_landmarks:
                # Two hands raised -> spin
                if len(hand_results.multi_hand_landmarks) > 1:
                    self.current_gesture = "spin"
                else:
                    for hand_landmarks, handedness in zip(
                        hand_results.multi_hand_landmarks,
                        hand_results.multi_handedness
                    ):
                        gesture = self.detect_gesture(hand_landmarks, handedness)
                        self.current_gesture = gesture
            else:
                self.current_gesture = "idle"
            
            # Publish gesture only if it changed (debouncing)
            if self.current_gesture != self.last_published_gesture:
                gesture_msg = {"gesture": self.current_gesture}
                if self.mqtt_client and self.mqtt_connected:
                    self.mqtt_client.publish("gesture/state", json.dumps(gesture_msg))
                    logger.info(f"Published gesture: {self.current_gesture}")
                else:
                    logger.info(f"Detected gesture (MQTT offline): {self.current_gesture}")
                self.last_published_gesture = self.current_gesture
            
            # Detect face expressions
            face_results = self.face_mesh.process(rgb_frame)
            if face_results.multi_face_landmarks:
                logger.debug(f"Face detected! {len(face_results.multi_face_landmarks)} face(s) found")
                for face_landmarks in face_results.multi_face_landmarks:
                    expression = self.detect_expression(face_landmarks)
                    self.current_expression = expression
            else:
                logger.debug("No face detected in this frame")
                self.current_expression = "neutral"
            
            # Publish expression only if it changed (debouncing)
            if self.current_expression != self.last_published_expression:
                expression_msg = {"expression": self.current_expression}
                if self.mqtt_client and self.mqtt_connected:
                    self.mqtt_client.publish("face/expression", json.dumps(expression_msg))
                    logger.info(f"Published expression: {self.current_expression}")
                else:
                    logger.info(f"Detected expression (MQTT offline): {self.current_expression}")
                self.last_published_expression = self.current_expression
            
            # Draw MediaPipe landmarks on frame for visualization
            if hand_results.multi_hand_landmarks:
                for hand_landmarks in hand_results.multi_hand_landmarks:
                    mp_drawing.draw_landmarks(
                        frame,
                        hand_landmarks,
                        mp_hands.HAND_CONNECTIONS,
                        mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=2),
                        mp_drawing.DrawingSpec(color=(255, 0, 0), thickness=2)
                    )
            
            if face_results.multi_face_landmarks:
                for face_landmarks in face_results.multi_face_landmarks:
                    mp_drawing.draw_landmarks(
                        frame,
                        face_landmarks,
                        mp_face_mesh.FACEMESH_CONTOURS,
                        mp_drawing.DrawingSpec(color=(100, 255, 100), thickness=1, circle_radius=1),
                        mp_drawing.DrawingSpec(color=(100, 100, 255), thickness=1)
                    )
            
            # Display gesture and expression labels on frame
            h, w, _ = frame.shape
            label_text = f"Gesture: {self.current_gesture} | Expression: {self.current_expression}"
            cv2.putText(frame, label_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(frame, "Press 'q' to quit", (10, h - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
            
            # Display frame with overlays
            cv2.imshow("Droid Vision - Hand & Face Tracking", frame)
            
            # Exit on 'q'
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        self.cleanup()
    
    def cleanup(self):
        """Clean up resources"""
        self.cap.release()
        cv2.destroyAllWindows()
        self.hands.close()
        self.face_mesh.close()
        if self.mqtt_client:
            self.mqtt_client.loop_stop()
        logger.info("Vision component shutdown")

if __name__ == "__main__":
    vision = VisionComponent()
    vision.run()
