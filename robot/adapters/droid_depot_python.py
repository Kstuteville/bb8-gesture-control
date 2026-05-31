import logging
from .base import DroidAdapter

logger = logging.getLogger(__name__)


class DroidDepotAdapter(DroidAdapter):
    """
    Direct BLE control of a Droid Depot R2-D2.

    No stable open-source Python library for the Droid Depot BLE protocol exists yet.
    This adapter is a placeholder. When a library becomes available, implement the
    methods below and set ROBOT_BACKEND=droid_depot_python.

    Research starting points:
    - The Droid Depot remote uses a custom BLE GATT profile
    - The droid advertises as "R2D2_XXXX" over BLE
    - Community reverse-engineering efforts can be found on GitHub and the Sphero forums
    """

    def connect(self) -> bool:
        logger.warning(
            "DroidDepotAdapter: No open-source Python BLE library for the Droid Depot "
            "protocol is currently available. Returning False so robot.py falls back to "
            "simulation. Implement connect() here when a library becomes available."
        )
        return False

    def disconnect(self):
        pass

    def execute_command(self, command: dict):
        raise NotImplementedError("DroidDepotAdapter not yet implemented")

    def move_forward(self, speed: int, duration: float):
        raise NotImplementedError

    def turn_left(self, speed: int, duration: float):
        raise NotImplementedError

    def turn_right(self, speed: int, duration: float):
        raise NotImplementedError

    def stop(self):
        raise NotImplementedError

    def spin(self, duration: float):
        raise NotImplementedError

    def play_reaction(self, reaction: str):
        raise NotImplementedError
