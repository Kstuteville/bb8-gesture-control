"""
Droid Decision Component
State machine routing vision inputs (gesture, expression) → droid commands.
Subscribes to: gesture/state, face/expression
Publishes to:  robot/command
"""

import json
import logging
import os
import time
from datetime import datetime, timezone
from enum import Enum

import paho.mqtt.client as mqtt

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))


class GestureState(Enum):
    FORWARD = "forward"
    LEFT    = "left"
    RIGHT   = "right"
    STOP    = "stop"
    SPIN    = "spin"
    IDLE    = "idle"


class ExpressionState(Enum):
    SMILE     = "smile"
    SURPRISED = "surprised"
    NEUTRAL   = "neutral"
    FROWN     = "frown"


# (action, speed, duration) for each gesture
_GESTURE_ACTIONS = {
    GestureState.FORWARD: ("move_forward", 80, 1.0),
    GestureState.LEFT:    ("turn_left",    60, 0.5),
    GestureState.RIGHT:   ("turn_right",   60, 0.5),
    GestureState.SPIN:    ("spin",         80, 1.5),
    GestureState.STOP:    ("stop",          0, 0.0),
    GestureState.IDLE:    ("idle",          0, 0.0),
}


class DecisionComponent:
    def __init__(self):
        self.mqtt_client = mqtt.Client()
        self.setup_mqtt()
        self.current_gesture    = GestureState.IDLE
        self.current_expression = ExpressionState.NEUTRAL
        logger.info("Decision component initialized")

    def setup_mqtt(self):
        self.mqtt_client.on_connect = self.on_connect
        self.mqtt_client.on_message = self.on_message
        try:
            self.mqtt_client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
            self.mqtt_client.loop_start()
            logger.info(f"Connected to MQTT at {MQTT_BROKER}:{MQTT_PORT}")
        except Exception as e:
            logger.error(f"MQTT connection failed: {e}")
            raise

    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            logger.info("MQTT connected")
            client.subscribe("gesture/state")
            client.subscribe("face/expression")
        else:
            logger.error(f"MQTT connection failed: rc={rc}")

    def on_message(self, client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode())

            if msg.topic == "gesture/state":
                gesture = payload.get("gesture", "idle")
                try:
                    self.current_gesture = GestureState(gesture)
                    logger.info(f"Gesture: {gesture}")
                except ValueError:
                    logger.warning(f"Unknown gesture '{gesture}', ignoring")
                    return

            elif msg.topic == "face/expression":
                expression = payload.get("expression", "neutral")
                try:
                    self.current_expression = ExpressionState(expression)
                    logger.info(f"Expression: {expression}")
                except ValueError:
                    logger.warning(f"Unknown expression '{expression}', ignoring")
                    return

            self.publish_command(self.decide_action())

        except Exception as e:
            logger.error(f"Error processing message: {e}")

    def decide_action(self) -> dict:
        """
        Combined gesture + expression → droid command.

        Priority rules:
          1. SURPRISED overrides all movement → startled reaction
          2. Active gesture drives movement; non-neutral expression sets source=combined
          3. Idle gesture: SMILE → happy, FROWN → sad, else idle
        """
        gesture    = self.current_gesture
        expression = self.current_expression
        now        = datetime.now(timezone.utc).isoformat()

        # Rule 1: surprised trumps everything
        if expression == ExpressionState.SURPRISED:
            return {"action": "startled", "speed": 0, "duration": 1.0,
                    "source": "expression", "timestamp": now}

        action, speed, duration = _GESTURE_ACTIONS[gesture]

        # Rule 2: active movement gesture
        if gesture not in (GestureState.IDLE, GestureState.STOP):
            source = "combined" if expression != ExpressionState.NEUTRAL else "gesture"
            return {"action": action, "speed": speed, "duration": duration,
                    "source": source, "timestamp": now}

        # Rule 3: no movement — let expression react
        if gesture == GestureState.STOP:
            return {"action": "stop", "speed": 0, "duration": 0.0,
                    "source": "gesture", "timestamp": now}

        if expression == ExpressionState.SMILE:
            return {"action": "happy", "speed": 0, "duration": 1.0,
                    "source": "expression", "timestamp": now}
        if expression == ExpressionState.FROWN:
            return {"action": "sad", "speed": 0, "duration": 1.0,
                    "source": "expression", "timestamp": now}

        return {"action": "idle", "speed": 0, "duration": 0.0,
                "source": "gesture", "timestamp": now}

    def publish_command(self, command: dict):
        self.mqtt_client.publish("robot/command", json.dumps(command))
        logger.info(f"Command: {command['action']}  source={command['source']}")

    def run(self):
        logger.info("Decision component running...")
        try:
            while True:
                time.sleep(0.1)
        except KeyboardInterrupt:
            logger.info("Decision component shutdown")
            self.mqtt_client.loop_stop()


if __name__ == "__main__":
    decision = DecisionComponent()
    decision.run()
