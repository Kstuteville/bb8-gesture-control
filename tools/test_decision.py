"""Quick test for decide_action() without requiring MQTT.

Usage:
  python tools/test_decision.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from decision.decision import DecisionComponent, GestureState, ExpressionState


def make_decision(gesture: GestureState, expression: ExpressionState) -> dict:
    dc = DecisionComponent.__new__(DecisionComponent)
    dc.mqtt_client       = None
    dc.current_gesture   = gesture
    dc.current_expression = expression
    return dc.decide_action()


if __name__ == "__main__":
    cases = [
        (GestureState.FORWARD, ExpressionState.NEUTRAL,   "forward only"),
        (GestureState.FORWARD, ExpressionState.SMILE,     "forward + smile (combined)"),
        (GestureState.LEFT,    ExpressionState.SURPRISED, "surprised overrides left → startled"),
        (GestureState.SPIN,    ExpressionState.SMILE,     "spin + smile (combined)"),
        (GestureState.STOP,    ExpressionState.NEUTRAL,   "fist stop"),
        (GestureState.IDLE,    ExpressionState.SMILE,     "idle + smile → happy"),
        (GestureState.IDLE,    ExpressionState.FROWN,     "idle + frown → sad"),
        (GestureState.IDLE,    ExpressionState.NEUTRAL,   "all idle"),
    ]

    print(f"\n{'GESTURE':<10} {'EXPRESSION':<12} {'→ ACTION':<16} SOURCE     DESCRIPTION")
    print("─" * 75)
    for g, e, desc in cases:
        cmd = make_decision(g, e)
        print(f"{g.value:<10} {e.value:<12} {cmd['action']:<16} {cmd['source']:<10} {desc}")
    print()
