import logging
from .base import DroidAdapter

logger = logging.getLogger(__name__)

_PROMPTS = {
    "move_forward": "▶  Push the joystick FORWARD on your remote",
    "turn_left":    "◀  Push the joystick LEFT on your remote",
    "turn_right":   "▶  Push the joystick RIGHT on your remote",
    "stop":         "⏹  Release the joystick (stop)",
    "spin":         "🔄  Press the SPIN button on your remote",
    "happy":        "😊  Press HAPPY / cheerful beep on your remote",
    "startled":     "😮  Press STARTLED / alert sound on your remote",
    "sad":          "😢  Press SAD / low tone on your remote",
    "idle":         "💤  No action — droid is idle",
}


class ManualRemoteDemoAdapter(DroidAdapter):
    """
    Human-in-the-loop demo mode.

    The full CV + MQTT + decision pipeline runs normally. Instead of sending
    BLE commands, this adapter prints clear prompts so a human operator can
    mirror detected commands on the physical Droid Depot remote in real time.

    Useful for demos where direct Python control isn't available yet.
    """

    def connect(self) -> bool:
        logger.info("ManualRemoteDemoAdapter: ready — watch terminal for remote prompts")
        return True

    def disconnect(self):
        logger.info("ManualRemoteDemoAdapter: disconnected")

    def execute_command(self, command: dict):
        action = command.get("action", "idle")
        speed = command.get("speed", 0)
        duration = command.get("duration", 0)
        source = command.get("source", "gesture")
        prompt = _PROMPTS.get(action, f"Action: {action}")

        print(f"\n{'─' * 52}")
        print(f"  DROID COMMAND  [{source.upper()}]")
        print(f"  {prompt}")
        if speed or duration:
            print(f"  speed={speed}  duration={duration}s")
        print(f"{'─' * 52}\n")

    def move_forward(self, speed: int, duration: float):
        print(_PROMPTS["move_forward"])

    def turn_left(self, speed: int, duration: float):
        print(_PROMPTS["turn_left"])

    def turn_right(self, speed: int, duration: float):
        print(_PROMPTS["turn_right"])

    def stop(self):
        print(_PROMPTS["stop"])

    def spin(self, duration: float):
        print(_PROMPTS["spin"])

    def play_reaction(self, reaction: str):
        print(_PROMPTS.get(reaction, f"Reaction: {reaction}"))
