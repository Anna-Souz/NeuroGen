"""Base class for all agents with common functionality."""
import json
from abc import ABC, abstractmethod
from typing import Dict, Any

class BaseAgent(ABC):
    """Base class for all NeuroGen agents."""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.learning_history = []
        self.metrics = {}
    
    @abstractmethod
    def process(self, *args, **kwargs):
        """Main processing method - must be implemented by each agent."""
        pass
    
    def learn(self, feedback: Dict[str, Any]):
        """Record feedback for learning and evolution."""
        self.learning_history.append(feedback)
        # Update metrics based on feedback
        for key, value in feedback.items():
            if key in self.metrics:
                self.metrics[key].append(value)
            else:
                self.metrics[key] = [value]
    
    def get_learned_params(self) -> Dict[str, Any]:
        """Return learned parameters for this agent."""
        return self.metrics
    
    def update_config(self, new_params: Dict[str, Any]):
        """Update agent configuration with learned parameters."""
        self.config.update(new_params)

