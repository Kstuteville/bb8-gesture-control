from abc import ABC, abstractmethod


class DroidAdapter(ABC):
    """Interface all droid backends must implement."""

    @abstractmethod
    def connect(self) -> bool: ...

    @abstractmethod
    def disconnect(self): ...

    @abstractmethod
    def execute_command(self, command: dict): ...

    @abstractmethod
    def move_forward(self, speed: int, duration: float): ...

    @abstractmethod
    def turn_left(self, speed: int, duration: float): ...

    @abstractmethod
    def turn_right(self, speed: int, duration: float): ...

    @abstractmethod
    def stop(self): ...

    @abstractmethod
    def spin(self, duration: float): ...

    @abstractmethod
    def play_reaction(self, reaction: str): ...
