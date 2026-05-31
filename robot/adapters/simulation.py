import logging
from .base import DroidAdapter

logger = logging.getLogger(__name__)

_REACTIONS = {
    "happy":    "R2-D2 beeps cheerfully and pulses blue LEDs",
    "startled": "R2-D2 lets out a startled whistle and freezes",
    "sad":      "R2-D2 makes a slow descending tone",
}

_DISPATCH = {
    "move_forward": lambda a, s, d: a.move_forward(s, d),
    "turn_left":    lambda a, s, d: a.turn_left(s, d),
    "turn_right":   lambda a, s, d: a.turn_right(s, d),
    "stop":         lambda a, s, d: a.stop(),
    "spin":         lambda a, s, d: a.spin(d),
    "happy":        lambda a, s, d: a.play_reaction("happy"),
    "startled":     lambda a, s, d: a.play_reaction("startled"),
    "sad":          lambda a, s, d: a.play_reaction("sad"),
    "idle":         lambda a, s, d: logger.info("[SIM] R2-D2 idle"),
}


class SimulationAdapter(DroidAdapter):
    def connect(self) -> bool:
        logger.info("[SIM] Droid connected (simulation mode — no hardware required)")
        return True

    def disconnect(self):
        logger.info("[SIM] Droid disconnected")

    def execute_command(self, command: dict):
        action = command.get("action", "idle")
        speed = int(command.get("speed", 0))
        duration = float(command.get("duration", 1.0))
        fn = _DISPATCH.get(action)
        if fn:
            fn(self, speed, duration)
        else:
            logger.warning(f"[SIM] Unknown action: {action}")

    def move_forward(self, speed: int, duration: float):
        logger.info(f"[SIM] R2-D2 rolls forward  speed={speed}  duration={duration}s")

    def turn_left(self, speed: int, duration: float):
        logger.info(f"[SIM] R2-D2 turns left     speed={speed}  duration={duration}s")

    def turn_right(self, speed: int, duration: float):
        logger.info(f"[SIM] R2-D2 turns right    speed={speed}  duration={duration}s")

    def stop(self):
        logger.info("[SIM] R2-D2 stops")

    def spin(self, duration: float):
        logger.info(f"[SIM] R2-D2 spins in place  duration={duration}s")

    def play_reaction(self, reaction: str):
        msg = _REACTIONS.get(reaction, f"R2-D2 reacts: {reaction}")
        logger.info(f"[SIM] {msg}")
