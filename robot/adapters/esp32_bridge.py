import json
import logging
import os

import paho.mqtt.client as mqtt

from .base import DroidAdapter

logger = logging.getLogger(__name__)


class ESP32BridgeAdapter(DroidAdapter):
    """
    Relays droid commands to an ESP32 microcontroller over MQTT.

    The ESP32 acts as a BLE bridge: it subscribes to the topic below,
    receives JSON commands, and forwards them to the Droid Depot R2-D2
    over its proprietary BLE protocol.

    Environment variables:
      MQTT_BROKER   — broker host (default: localhost)
      MQTT_PORT     — broker port (default: 1883)
      ESP32_TOPIC   — MQTT topic the ESP32 listens on (default: droid/esp32/command)
    """

    def __init__(self):
        self._broker = os.getenv("MQTT_BROKER", "localhost")
        self._port = int(os.getenv("MQTT_PORT", 1883))
        self._topic = os.getenv("ESP32_TOPIC", "droid/esp32/command")
        self._client = mqtt.Client(client_id="esp32_bridge_adapter")
        self._connected = False

    def connect(self) -> bool:
        try:
            self._client.connect(self._broker, self._port, keepalive=60)
            self._client.loop_start()
            self._connected = True
            logger.info(f"ESP32BridgeAdapter: publishing to {self._broker}:{self._port} → {self._topic}")
            return True
        except Exception as e:
            logger.error(f"ESP32BridgeAdapter: connection failed — {e}")
            return False

    def disconnect(self):
        self._client.loop_stop()
        self._client.disconnect()
        self._connected = False

    def _pub(self, payload: dict):
        if not self._connected:
            logger.warning("ESP32BridgeAdapter: not connected")
            return
        self._client.publish(self._topic, json.dumps(payload))
        logger.info(f"ESP32 ← {payload}")

    def execute_command(self, command: dict):
        self._pub(command)

    def move_forward(self, speed: int, duration: float):
        self._pub({"action": "move_forward", "speed": speed, "duration": duration})

    def turn_left(self, speed: int, duration: float):
        self._pub({"action": "turn_left", "speed": speed, "duration": duration})

    def turn_right(self, speed: int, duration: float):
        self._pub({"action": "turn_right", "speed": speed, "duration": duration})

    def stop(self):
        self._pub({"action": "stop", "speed": 0, "duration": 0})

    def spin(self, duration: float):
        self._pub({"action": "spin", "speed": 80, "duration": duration})

    def play_reaction(self, reaction: str):
        self._pub({"action": reaction, "speed": 0, "duration": 1.0})
