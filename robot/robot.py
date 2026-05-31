"""
Droid Robot Component
Subscribes to robot/command and routes commands to the configured droid adapter.

Backend is selected via the ROBOT_BACKEND environment variable:
  simulation         — log what the droid would do (default, no hardware needed)
  droid_depot_python — direct BLE control (placeholder, not yet implemented)
  esp32_bridge       — relay commands to an ESP32 via MQTT
  manual_remote_demo — print prompts for a human operator to mirror on the remote
"""

import json
import logging
import os
import queue
import sys

import paho.mqtt.client as mqtt

# Allow running from robot/ directory directly
sys.path.insert(0, os.path.dirname(__file__))
from adapters import (
    DroidDepotAdapter,
    ESP32BridgeAdapter,
    ManualRemoteDemoAdapter,
    SimulationAdapter,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
ROBOT_BACKEND = os.getenv("ROBOT_BACKEND", "simulation")

BACKENDS = {
    "simulation": SimulationAdapter,
    "droid_depot_python": DroidDepotAdapter,
    "esp32_bridge": ESP32BridgeAdapter,
    "manual_remote_demo": ManualRemoteDemoAdapter,
}


class RobotComponent:
    def __init__(self):
        self.command_queue = queue.Queue()

        backend_cls = BACKENDS.get(ROBOT_BACKEND, SimulationAdapter)
        if ROBOT_BACKEND not in BACKENDS:
            logger.warning(f"Unknown backend '{ROBOT_BACKEND}', falling back to simulation")
        self.adapter = backend_cls()
        logger.info(f"Backend: {self.adapter.__class__.__name__}")

        self.mqtt_client = mqtt.Client()
        self.setup_mqtt()
        logger.info("Robot component initialized")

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
            client.subscribe("robot/command")
        else:
            logger.error(f"MQTT connection failed: rc={rc}")

    def on_message(self, client, userdata, msg):
        """Enqueue — adapter calls happen on the main thread."""
        try:
            command = json.loads(msg.payload.decode())
            self.command_queue.put(command)
        except Exception as e:
            logger.error(f"Error parsing command: {e}")

    def run(self):
        logger.info(f"Starting robot component (backend={ROBOT_BACKEND})...")

        if not self.adapter.connect():
            logger.warning(f"{self.adapter.__class__.__name__} failed to connect — falling back to simulation")
            self.adapter = SimulationAdapter()
            self.adapter.connect()

        try:
            while True:
                try:
                    command = self.command_queue.get(timeout=0.1)
                    logger.info(f"Executing: action={command.get('action')} source={command.get('source')}")
                    self.adapter.execute_command(command)
                except queue.Empty:
                    pass
        except KeyboardInterrupt:
            logger.info("Robot component shutdown")
        finally:
            self.adapter.disconnect()
            self.mqtt_client.loop_stop()


if __name__ == "__main__":
    robot = RobotComponent()
    robot.run()
