from dataclasses import dataclass
from typing import List, Tuple
from .base_risk_calculator import BaseRiskCalculator, RiskDimensionResult
from models.delivery_task import DeliveryTask, RiskLevel


@dataclass
class OperationAnalysisResult:
    door_open_count: int
    opens_per_hour: float
    temp_fluctuation_after_open: float
    temp_fluctuation_ratio: float
    is_door_causing_fluctuation: bool
    base_door_risk_score: float
    fluctuation_enhancement_factor: float


class OperationRiskCalculator(BaseRiskCalculator):
    @property
    def name(self) -> str:
        return "操作风险"

    @property
    def weight(self) -> float:
        return 0.15

    def calculate(self, task: DeliveryTask) -> RiskDimensionResult:
        door_count = task.door_open_count
        estimated_duration = task.estimated_duration

        analysis = self._analyze_operation_risk(task, door_count, estimated_duration)

        base_score = analysis.base_door_risk_score
        enhanced_score = base_score * analysis.fluctuation_enhancement_factor

        risk_score = min(1.0, enhanced_score)
        risk_level = self._determine_risk_level(risk_score)

        explanation = self._generate_explanation(analysis, door_count, estimated_duration)
        suggestions = self._generate_suggestions(risk_level, analysis, door_count)

        return RiskDimensionResult(
            dimension_name=self.name,
            risk_score=risk_score,
            risk_level=risk_level,
            explanation=explanation,
            suggestions=suggestions
        )

    def _analyze_operation_risk(
        self, task: DeliveryTask, door_count: int, estimated_duration: float
    ) -> OperationAnalysisResult:
        if estimated_duration <= 0:
            estimated_duration = 60.0

        opens_per_hour = door_count / (estimated_duration / 60) if estimated_duration > 0 else 0.0

        temp_fluctuation = 0.0
        temp_fluctuation_ratio = 0.0
        is_door_causing_fluctuation = False

        if task.recent_temperatures and len(task.recent_temperatures) >= 2:
            temps = task.recent_temperatures
            max_temp = max(temps)
            min_temp = min(temps)
            temp_fluctuation = max_temp - min_temp

            temp_range = task.temp_upper - task.temp_lower
            if temp_range > 0:
                temp_fluctuation_ratio = temp_fluctuation / temp_range

            if door_count > 0 and temp_fluctuation_ratio > 0.3:
                is_door_causing_fluctuation = True

        base_door_risk_score = self._calculate_base_door_risk(opens_per_hour, door_count)

        fluctuation_enhancement_factor = 1.0
        if door_count > 0:
            if is_door_causing_fluctuation:
                if temp_fluctuation_ratio > 0.6:
                    fluctuation_enhancement_factor = 2.5
                elif temp_fluctuation_ratio > 0.4:
                    fluctuation_enhancement_factor = 2.0
                else:
                    fluctuation_enhancement_factor = 1.5
            elif door_count > 3:
                fluctuation_enhancement_factor = 1.2

        return OperationAnalysisResult(
            door_open_count=door_count,
            opens_per_hour=opens_per_hour,
            temp_fluctuation_after_open=temp_fluctuation,
            temp_fluctuation_ratio=temp_fluctuation_ratio,
            is_door_causing_fluctuation=is_door_causing_fluctuation,
            base_door_risk_score=base_door_risk_score,
            fluctuation_enhancement_factor=fluctuation_enhancement_factor,
        )

    def _calculate_base_door_risk(self, opens_per_hour: float, door_count: int) -> float:
        if opens_per_hour == 0:
            return 0.0
        elif opens_per_hour < 1:
            return 0.08
        elif opens_per_hour < 2:
            return 0.2
        elif opens_per_hour < 3:
            return 0.35
        elif opens_per_hour < 4:
            return 0.5
        elif opens_per_hour < 6:
            return 0.7
        else:
            return 1.0

    def _generate_explanation(
        self, analysis: OperationAnalysisResult, door_count: int, estimated_duration: float
    ) -> str:
        if door_count == 0:
            return "运输过程中无开门记录，操作规范"

        parts = []
        opens_per_hour = round(analysis.opens_per_hour, 2)

        if opens_per_hour < 2:
            parts.append(f"开门次数 {door_count} 次（每小时 {opens_per_hour} 次），频率较低")
        elif opens_per_hour < 4:
            parts.append(f"开门次数 {door_count} 次（每小时 {opens_per_hour} 次），频率偏高")
        else:
            parts.append(f"开门次数 {door_count} 次（每小时 {opens_per_hour} 次），频率过高")

        if analysis.is_door_causing_fluctuation:
            fluctuation_percent = round(analysis.temp_fluctuation_ratio * 100, 1)
            parts.append(f"开门后温度波动明显（波动幅度占温度范围的 {fluctuation_percent}%），操作风险显著提升")
        elif door_count > 2:
            parts.append("开门次数较多，建议关注对冷链温度的影响")

        if analysis.fluctuation_enhancement_factor > 1.0:
            parts.append(f"因温度波动，操作风险评分提升至 {analysis.fluctuation_enhancement_factor:.1f} 倍")

        return "；".join(parts)

    def _generate_suggestions(
        self, risk_level: RiskLevel, analysis: OperationAnalysisResult, door_count: int
    ) -> List[str]:
        suggestions = []

        if analysis.is_door_causing_fluctuation:
            suggestions.append("开门操作已导致明显温度波动，需立即整改")
            suggestions.append("检查门封条密封性能，确保关门后温度快速回落")
            suggestions.append("规范开门作业流程，减少开门时间")

        if risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            suggestions.append("优化配送路线规划，减少停靠次数")
            suggestions.append("加强司机操作培训，规范开门作业流程")
            suggestions.append("考虑使用多温区车辆，减少频繁开门需求")

        if door_count > 3:
            suggestions.append("评估卸货效率，研究是否可以合并卸货点")
            suggestions.append("检查是否存在不必要的开门操作")

        if door_count > 0 and not suggestions:
            suggestions.append("继续保持良好的操作习惯，关注开门对温度的影响")

        if not suggestions:
            suggestions.append("继续保持良好的操作习惯")

        return suggestions
