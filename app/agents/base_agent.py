from abc import ABC, abstractmethod
from typing import Any, Dict


class BaseAgent(ABC):
    """
    Base interface for all agents in OrchestrAI.
    Every agent must implement the execute() method and
    return the standard agent contract.
    """

    @abstractmethod
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the agent task.

        Args:
            task: Input payload.

        Returns:
            Standardized agent response.
        """
        raise NotImplementedError