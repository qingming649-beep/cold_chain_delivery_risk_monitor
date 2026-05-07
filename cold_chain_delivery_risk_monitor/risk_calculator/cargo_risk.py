from typing import List
from .base_risk_calculator import BaseRiskCalculator, RiskDimensionResult
from models.delivery_task import DeliveryTask, RiskLevel


class CargoRiskCalculator(BaseRiskCalculator):
    @property
    def name(self) -> str:
        return "货物风险"

    @property
    def weight(self) -> float:
        return 0.10

    def calculate(self, task: DeliveryTask) -> RiskDimensionResult:
        cargo_value = task.cargo_value
        is_expiring_soon = task.is_expiring_soon

        risk_score = self._calculate_cargo_risk(cargo_value, is_expiring_soon)
        risk_level = self._determine_risk_level(risk_score)

        explanation = self._generate_explanation(cargo_value, is_expiring_soon)
        suggestions = self._generate_suggestions(risk_level, cargo_value, is_expiring_soon)

        return RiskDimensionResult(
            dimension_name=self.name,
            risk_score=risk_score,
            risk_level=risk_level,
            explanation=explanation,
            suggestions=suggestions
        )

    def _calculate_cargo_risk(self, cargo_value: float, is_expiring_soon: bool) -> float:
        value_score = 0.0
        if cargo_value > 100000:
            value_score = 0.8
        elif cargo_value > 50000:
            value_score = 0.5
        elif cargo_value > 10000:
            value_score = 0.3
        elif cargo_value > 0:
            value_score = 0.1

        expiring_score = 0.3 if is_expiring_soon else 0.0

        combined_score = value_score * 0.7 + expiring_score * 0.3
        return min(1.0, combined_score)

    def _generate_explanation(self, cargo_value: float, is_expiring_soon: bool) -> str:
        parts = []

        if cargo_value > 100000:
            parts.append(f"货物价值 {cargo_value:,.2f} 元，属于高价值货物")
        elif cargo_value > 50000:
            parts.append(f"货物价值 {cargo_value:,.2f} 元，属于较高价值货物")
        elif cargo_value > 10000:
            parts.append(f"货物价值 {cargo_value:,.2f} 元，属于中等价值货物")
        else:
            parts.append(f"货物价值 {cargo_value:,.2f} 元，价值较低")

        if is_expiring_soon:
            parts.append("货物即将临期，对运输时效要求更高")

        return "；".join(parts)

    def _generate_suggestions(self, risk_level: RiskLevel, cargo_value: float, is_expiring_soon: bool) -> List[str]:
        suggestions = []

        if cargo_value > 100000:
            suggestions.append("购买额外货运保险")
            suggestions.append("安排专人跟踪配送进度")
            suggestions.append("优先选择高等级冷链车辆")

        if cargo_value > 50000:
            suggestions.append("增加运输途中的安全检查")

        if is_expiring_soon:
            suggestions.append("优先安排此货物的配送路线")
            suggestions.append("确保到达后快速交接")
            suggestions.append("提前联系收货人准备接收")

        if not suggestions:
            suggestions.append("按正常流程进行配送")

        return suggestions
