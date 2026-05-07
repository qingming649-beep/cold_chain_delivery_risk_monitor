from dataclasses import dataclass, field
from typing import List, Dict, Any
from .base_risk_calculator import BaseRiskCalculator, RiskDimensionResult
from .temperature_risk import TemperatureRiskCalculator
from .operation_risk import OperationRiskCalculator
from .equipment_risk import EquipmentRiskCalculator
from .duration_risk import DurationRiskCalculator
from .cargo_risk import CargoRiskCalculator
from models.delivery_task import DeliveryTask, RiskLevel


@dataclass
class RiskAssessmentResult:
    order_id: str
    overall_risk_score: float
    overall_risk_level: RiskLevel
    dimension_results: List[RiskDimensionResult]
    risk_explanation: str
    suggestions: List[str]
    cargo_type: str
    cargo_value: float


class ComprehensiveRiskCalculator:
    def __init__(self):
        self.calculators: List[BaseRiskCalculator] = [
            TemperatureRiskCalculator(),
            OperationRiskCalculator(),
            EquipmentRiskCalculator(),
            DurationRiskCalculator(),
            CargoRiskCalculator(),
        ]

    def calculate(self, task: DeliveryTask) -> RiskAssessmentResult:
        dimension_results: List[RiskDimensionResult] = []
        total_weighted_score = 0.0
        total_weight = 0.0

        for calculator in self.calculators:
            result = calculator.calculate(task)
            dimension_results.append(result)
            total_weighted_score += result.risk_score * calculator.weight
            total_weight += calculator.weight

        if total_weight > 0:
            overall_score = total_weighted_score / total_weight
        else:
            overall_score = 0.0

        overall_risk_level = self._determine_overall_risk_level(overall_score, dimension_results)

        risk_explanation = self._generate_overall_explanation(dimension_results, overall_risk_level)
        suggestions = self._generate_overall_suggestions(dimension_results, overall_risk_level)

        return RiskAssessmentResult(
            order_id=task.order_id,
            overall_risk_score=round(overall_score, 4),
            overall_risk_level=overall_risk_level,
            dimension_results=dimension_results,
            risk_explanation=risk_explanation,
            suggestions=suggestions,
            cargo_type=task.cargo_type,
            cargo_value=task.cargo_value,
        )

    def _determine_overall_risk_level(self, score: float, dimension_results: List[RiskDimensionResult]) -> RiskLevel:
        has_critical = any(r.risk_level == RiskLevel.CRITICAL for r in dimension_results)
        if has_critical:
            return RiskLevel.CRITICAL

        has_high = any(r.risk_level == RiskLevel.HIGH for r in dimension_results)
        high_count = sum(1 for r in dimension_results if r.risk_level == RiskLevel.HIGH)

        if high_count >= 2:
            return RiskLevel.HIGH

        if score < 0.2:
            return RiskLevel.LOW
        elif score < 0.4:
            return RiskLevel.MEDIUM
        elif score < 0.7:
            return RiskLevel.HIGH
        else:
            return RiskLevel.CRITICAL

    def _generate_overall_explanation(self, dimension_results: List[RiskDimensionResult], overall_level: RiskLevel) -> str:
        high_risk_dimensions = [
            r for r in dimension_results
            if r.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]
        ]

        if not high_risk_dimensions:
            return "所有风险维度评估结果正常，配送任务风险可控"

        explanation_parts = []
        for dim in high_risk_dimensions:
            explanation_parts.append(f"【{dim.dimension_name}】{dim.explanation}")

        return "；".join(explanation_parts)

    def _generate_overall_suggestions(self, dimension_results: List[RiskDimensionResult], overall_level: RiskLevel) -> List[str]:
        high_risk_dimensions = [
            r for r in dimension_results
            if r.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]
        ]

        all_suggestions = []
        for dim in high_risk_dimensions:
            all_suggestions.extend(dim.suggestions)

        if not all_suggestions:
            return ["继续保持当前监测和操作流程"]

        unique_suggestions = []
        seen = set()
        for suggestion in all_suggestions:
            if suggestion not in seen:
                seen.add(suggestion)
                unique_suggestions.append(suggestion)

        if overall_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            unique_suggestions.insert(0, "【紧急】此配送任务风险等级较高，请优先处理")

        return unique_suggestions
