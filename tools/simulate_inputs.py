#!/usr/bin/env python3
"""Simulate vision outputs by publishing MQTT messages to test the pipeline.

Usage examples:
  # Single publish
  python tools/simulate_inputs.py --gesture forward --expression smile

  # Loop every 1s
  python tools/simulate_inputs.py --gesture forward --expression smile --loop 1

  # Random sequence
  python tools/simulate_inputs.py --random --interval 0.5
"""
import time
import json
import argparse
import random
import os
import paho.mqtt.client as mqtt

DEFAULT_BROKER = os.getenv("MQTT_BROKER", "localhost")
DEFAULT_PORT = int(os.getenv("MQTT_PORT", 1883))

GESTURES = ["forward", "left", "right", "stop", "spin", "idle"]
EXPRESSIONS = ["smile", "surprised", "neutral", "frown"]


def publish(client, topic, payload):
    client.publish(topic, json.dumps(payload))
    print(f"PUB {topic}: {payload}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gesture", type=str, choices=GESTURES, help="Gesture to publish")
    parser.add_argument("--expression", type=str, choices=EXPRESSIONS, help="Expression to publish")
    parser.add_argument("--loop", type=float, default=0.0, help="If set, publish repeatedly every N seconds")
    parser.add_argument("--random", action="store_true", help="Publish random gesture+expression pairs repeatedly")
    parser.add_argument("--broker", type=str, default=DEFAULT_BROKER)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args()

    client = mqtt.Client()
    client.connect(args.broker, args.port, keepalive=60)
    client.loop_start()

    try:
        if args.random:
            interval = args.loop if args.loop > 0 else 1.0
            while True:
                g = random.choice(GESTURES)
                e = random.choice(EXPRESSIONS)
                publish(client, "gesture/state", {"gesture": g})
                publish(client, "face/expression", {"expression": e})
                time.sleep(interval)
        elif args.loop > 0 and (args.gesture or args.expression):
            while True:
                if args.gesture:
                    publish(client, "gesture/state", {"gesture": args.gesture})
                if args.expression:
                    publish(client, "face/expression", {"expression": args.expression})
                time.sleep(args.loop)
        else:
            if args.gesture:
                publish(client, "gesture/state", {"gesture": args.gesture})
            if args.expression:
                publish(client, "face/expression", {"expression": args.expression})
    except KeyboardInterrupt:
        pass
    finally:
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()
