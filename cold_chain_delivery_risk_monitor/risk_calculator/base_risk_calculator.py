from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Dict, Any
from models.delivery_task import DeliveryTask, RiskLevel


@dataclass
class RiskDimensionResult:
    dimension_name: str
    risk_score: float
    risk_level: RiskLevel
    explanation: str
    suggestions: List[str]


class BaseRiskCalculator(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @property
    @abstractmethod
    def weight(self) -> float:
        pass

    @abstractmethod
    def calculate(self, task: DeliveryTask) -> RiskDimensionResult:
        pass

    def _determine_risk_level(self, score: float) -> RiskLevel:
        if score < 0.2:
            return RiskLevel.LOW
        elif score < 0.4:
            return RiskLevel.MEDIUM
        elif score < 0.7:
            return RiskLevel.HIGH
        else:
            return RiskLevel.CRITICAL
