"""
Droid Visualizer Component
Streams all system state to Rerun for real-time debugging and demo visualization.
Subscribes to: gesture/state, face/expression, robot/command, system/log
"""

import json
import logging
import os
import time

import paho.mqtt.client as mqtt
import rerun as rr

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
RERUN_RECORDING_ID = os.getenv("RERUN_RECORDING_ID", "droid-gesture-control")


class VisualizerComponent:
    def __init__(self):
        self.mqtt_client = mqtt.Client()
        self.setup_mqtt()
        self.setup_rerun()
        logger.info("Visualizer component initialized")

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

    def setup_rerun(self):
        try:
            rr.init(RERUN_RECORDING_ID, spawn=True)
            logger.info("Rerun initialized")
        except Exception as e:
            logger.error(f"Rerun init failed: {e}")

    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            logger.info("MQTT connected")
            client.subscribe("gesture/state")
            client.subscribe("face/expression")
            client.subscribe("robot/command")
            client.subscribe("system/log")
        else:
            logger.error(f"MQTT connection failed: rc={rc}")

    def on_message(self, client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode())

            if msg.topic == "gesture/state":
                gesture = payload.get("gesture", "unknown")
                rr.log("system/gesture", rr.TextDocument(gesture))
                logger.info(f"Gesture: {gesture}")

            elif msg.topic == "face/expression":
                expression = payload.get("expression", "unknown")
                rr.log("system/expression", rr.TextDocument(expression))
                logger.info(f"Expression: {expression}")

            elif msg.topic == "robot/command":
                action   = payload.get("action", "unknown")
                speed    = payload.get("speed", 0)
                source   = payload.get("source", "?")
                duration = payload.get("duration", 0)
                rr.log("system/command/action",   rr.TextDocument(action))
                rr.log("system/command/speed",    rr.Scalar(speed))
                rr.log("system/command/duration", rr.Scalar(duration))
                logger.info(f"Command: {action}  speed={speed}  source={source}")

            elif msg.topic == "system/log":
                component = payload.get("component", "unknown")
                message   = payload.get("msg", "")
                rr.log(f"system/logs/{component}", rr.TextDocument(message))
                logger.info(f"[{component}] {message}")

        except Exception as e:
            logger.error(f"Error processing message: {e}")

    def run(self):
        logger.info("Visualizer running — open Rerun viewer to see live system state")
        try:
            while True:
                time.sleep(0.1)
        except KeyboardInterrupt:
            logger.info("Visualizer shutdown")
            self.mqtt_client.loop_stop()


if __name__ == "__main__":
    visualizer = VisualizerComponent()
    visualizer.run()
