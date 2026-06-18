from abc import ABC, abstractmethod
from collections.abc import Callable


class BaseMCPServer(ABC):
    @abstractmethod
    def get_tools(self) -> list[Callable]:
        raise NotImplementedError
