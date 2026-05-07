from typing import List
from .base_risk_calculator import BaseRiskCalculator, RiskDimensionResult
from models.delivery_task import DeliveryTask, RiskLevel, RefrigeratorStatus


class EquipmentRiskCalculator(BaseRiskCalculator):
    @property
    def name(self) -> str:
        return "设备风险"

    @property
    def weight(self) -> float:
        return 0.25

    def calculate(self, task: DeliveryTask) -> RiskDimensionResult:
        fridge_status = task.refrigerator_status

        risk_score = self._calculate_equipment_risk(fridge_status)
        risk_level = self._determine_risk_level(risk_score)

        explanation = self._generate_explanation(fridge_status)
        suggestions = self._generate_suggestions(risk_level, fridge_status)

        return RiskDimensionResult(
            dimension_name=self.name,
            risk_score=risk_score,
            risk_level=risk_level,
            explanation=explanation,
            suggestions=suggestions
        )

    def _calculate_equipment_risk(self, fridge_status: RefrigeratorStatus) -> float:
        if fridge_status == RefrigeratorStatus.NORMAL:
            return 0.0
        elif fridge_status == RefrigeratorStatus.WARNING:
            return 0.5
        elif fridge_status == RefrigeratorStatus.FAULT:
            return 1.0
        else:
            return 0.3

    def _generate_explanation(self, fridge_status: RefrigeratorStatus) -> str:
        if fridge_status == RefrigeratorStatus.NORMAL:
            return "车辆冷机运行状态正常"
        elif fridge_status == RefrigeratorStatus.WARNING:
            return "车辆冷机运行状态异常，存在预警信号"
        elif fridge_status == RefrigeratorStatus.FAULT:
            return "车辆冷机故障，无法正常制冷"
        else:
            return "冷机状态未知"

    def _generate_suggestions(self, risk_level: RiskLevel, fridge_status: RefrigeratorStatus) -> List[str]:
        suggestions = []

        if fridge_status == RefrigeratorStatus.FAULT:
            suggestions.append("立即安排车辆紧急维修")
            suggestions.append("考虑货物转运，使用备用冷链车辆")
            suggestions.append("密切监测货舱温度变化")

        if fridge_status == RefrigeratorStatus.WARNING:
            suggestions.append("安排技术人员检查冷机预警原因")
            suggestions.append("增加温度监测频率")
            suggestions.append("准备应急方案，如备用制冷设备")

        if not suggestions:
            suggestions.append("定期维护冷机设备，确保正常运行")

        return suggestions
