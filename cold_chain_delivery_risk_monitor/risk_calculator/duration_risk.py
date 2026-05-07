from typing import List
from .base_risk_calculator import BaseRiskCalculator, RiskDimensionResult
from models.delivery_task import DeliveryTask, RiskLevel


class DurationRiskCalculator(BaseRiskCalculator):
    @property
    def name(self) -> str:
        return "时效风险"

    @property
    def weight(self) -> float:
        return 0.15

    def calculate(self, task: DeliveryTask) -> RiskDimensionResult:
        current_duration = task.current_duration
        estimated_duration = task.estimated_duration

        risk_score = self._calculate_duration_risk(current_duration, estimated_duration)
        risk_level = self._determine_risk_level(risk_score)

        explanation = self._generate_explanation(current_duration, estimated_duration)
        suggestions = self._generate_suggestions(risk_level, current_duration, estimated_duration)

        return RiskDimensionResult(
            dimension_name=self.name,
            risk_score=risk_score,
            risk_level=risk_level,
            explanation=explanation,
            suggestions=suggestions
        )

    def _calculate_duration_risk(self, current_duration: float, estimated_duration: float) -> float:
        if estimated_duration <= 0:
            return 0.0

        overtime_ratio = current_duration / estimated_duration

        if overtime_ratio <= 1.0:
            return 0.0
        elif overtime_ratio < 1.1:
            return 0.1
        elif overtime_ratio < 1.2:
            return 0.25
        elif overtime_ratio < 1.3:
            return 0.4
        elif overtime_ratio < 1.5:
            return 0.6
        else:
            return 1.0

    def _generate_explanation(self, current_duration: float, estimated_duration: float) -> str:
        overtime_ratio = current_duration / estimated_duration if estimated_duration > 0 else 0

        if overtime_ratio <= 1.0:
            return f"当前运输时长 {current_duration} 分钟，预计 {estimated_duration} 分钟，进度正常"
        elif overtime_ratio < 1.2:
            return f"当前运输时长 {current_duration} 分钟，超时约 {round((overtime_ratio - 1) * 100, 1)}%，存在轻微超时风险"
        elif overtime_ratio < 1.5:
            return f"当前运输时长 {current_duration} 分钟，超时约 {round((overtime_ratio - 1) * 100, 1)}%，超时风险较高"
        else:
            return f"当前运输时长 {current_duration} 分钟，超时约 {round((overtime_ratio - 1) * 100, 1)}%，严重超时"

    def _generate_suggestions(self, risk_level: RiskLevel, current_duration: float, estimated_duration: float) -> List[str]:
        suggestions = []
        overtime_ratio = current_duration / estimated_duration if estimated_duration > 0 else 0

        if overtime_ratio > 1.2:
            suggestions.append("优化配送路线，避开拥堵路段")
            suggestions.append("联系客户沟通延迟情况")

        if overtime_ratio > 1.5:
            suggestions.append("考虑临时调整配送计划，优先保证高价值货物")
            suggestions.append("增加温度监测频率，延长冷链暴露时间")

        if not suggestions:
            suggestions.append("继续保持当前运输进度")

        return suggestions
