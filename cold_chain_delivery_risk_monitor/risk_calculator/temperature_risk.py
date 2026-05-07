from dataclasses import dataclass
from typing import List, Tuple
from .base_risk_calculator import BaseRiskCalculator, RiskDimensionResult
from models.delivery_task import DeliveryTask, RiskLevel
from config.cargo_sensitivity import get_cargo_sensitivity_config, CargoSensitivityConfig


@dataclass
class OvertempSegment:
    start_index: int
    end_index: int
    duration_points: int
    max_temp: float
    min_temp: float
    avg_temp: float
    is_continuous: bool


@dataclass
class TemperatureAnalysisResult:
    total_overtemp_points: int
    total_overtemp_ratio: float
    continuous_overtemp_segments: List[OvertempSegment]
    max_continuous_overtemp_points: int
    max_continuous_overtemp_ratio: float
    scattered_overtemp_count: int
    temp_fluctuation: float
    max_overtemp_deviation: float
    avg_overtemp_deviation: float


class TemperatureRiskCalculator(BaseRiskCalculator):
    @property
    def name(self) -> str:
        return "温度风险"

    @property
    def weight(self) -> float:
        return 0.35

    def calculate(self, task: DeliveryTask) -> RiskDimensionResult:
        if not task.recent_temperatures:
            return RiskDimensionResult(
                dimension_name=self.name,
                risk_score=0.0,
                risk_level=RiskLevel.LOW,
                explanation="无温度记录，无法评估温度风险",
                suggestions=["建议检查温度传感器是否正常工作"]
            )

        sensitivity_config = get_cargo_sensitivity_config(task.cargo_type)
        temp_analysis = self._analyze_temperature_data(task)

        base_score = self._calculate_base_risk_score(temp_analysis, task)
        sensitivity_adjusted_score = self._apply_sensitivity_adjustment(
            base_score, temp_analysis, sensitivity_config, task
        )

        risk_score = min(1.0, sensitivity_adjusted_score)
        risk_level = self._determine_risk_level(risk_score)

        explanation = self._generate_detailed_explanation(
            temp_analysis, sensitivity_config, task
        )
        suggestions = self._generate_suggestions(
            risk_level, temp_analysis, sensitivity_config, task
        )

        return RiskDimensionResult(
            dimension_name=self.name,
            risk_score=risk_score,
            risk_level=risk_level,
            explanation=explanation,
            suggestions=suggestions
        )

    def _analyze_temperature_data(self, task: DeliveryTask) -> TemperatureAnalysisResult:
        temps = task.recent_temperatures
        temp_upper = task.temp_upper
        temp_lower = task.temp_lower
        n = len(temps)

        overtemp_flags = [temp > temp_upper or temp < temp_lower for temp in temps]
        total_overtemp_points = sum(overtemp_flags)
        total_overtemp_ratio = total_overtemp_points / n if n > 0 else 0.0

        continuous_segments = self._find_continuous_overtemp_segments(temps, overtemp_flags, temp_upper, temp_lower)
        max_continuous_points = max((s.duration_points for s in continuous_segments), default=0)
        max_continuous_ratio = max_continuous_points / n if n > 0 else 0.0

        scattered_overtemp_count = total_overtemp_points - sum(s.duration_points for s in continuous_segments)

        if n >= 2:
            temp_fluctuation = max(temps) - min(temps)
        else:
            temp_fluctuation = 0.0

        overtemp_deviations = []
        for temp in temps:
            if temp > temp_upper:
                deviation = temp - temp_upper
                overtemp_deviations.append(deviation)
            elif temp < temp_lower:
                deviation = temp_lower - temp
                overtemp_deviations.append(deviation)

        max_overtemp_deviation = max(overtemp_deviations) if overtemp_deviations else 0.0
        avg_overtemp_deviation = sum(overtemp_deviations) / len(overtemp_deviations) if overtemp_deviations else 0.0

        return TemperatureAnalysisResult(
            total_overtemp_points=total_overtemp_points,
            total_overtemp_ratio=total_overtemp_ratio,
            continuous_overtemp_segments=continuous_segments,
            max_continuous_overtemp_points=max_continuous_points,
            max_continuous_overtemp_ratio=max_continuous_ratio,
            scattered_overtemp_count=scattered_overtemp_count,
            temp_fluctuation=temp_fluctuation,
            max_overtemp_deviation=max_overtemp_deviation,
            avg_overtemp_deviation=avg_overtemp_deviation,
        )

    def _find_continuous_overtemp_segments(
        self, temps: List[float], overtemp_flags: List[bool], 
        temp_upper: float, temp_lower: float
    ) -> List[OvertempSegment]:
        segments = []
        n = len(temps)
        min_continuous_length = 3

        i = 0
        while i < n:
            if overtemp_flags[i]:
                start = i
                while i + 1 < n and overtemp_flags[i + 1]:
                    i += 1
                end = i
                duration = end - start + 1

                if duration >= min_continuous_length:
                    segment_temps = temps[start:end + 1]
                    segments.append(OvertempSegment(
                        start_index=start,
                        end_index=end,
                        duration_points=duration,
                        max_temp=max(segment_temps),
                        min_temp=min(segment_temps),
                        avg_temp=sum(segment_temps) / len(segment_temps),
                        is_continuous=True,
                    ))
            i += 1

        return segments

    def _calculate_base_risk_score(
        self, analysis: TemperatureAnalysisResult, task: DeliveryTask
    ) -> float:
        temp_range = task.temp_upper - task.temp_lower
        if temp_range == 0:
            temp_range = 1.0

        scattered_ratio = analysis.scattered_overtemp_count / len(task.recent_temperatures) if task.recent_temperatures else 0.0
        continuous_ratio = analysis.max_continuous_overtemp_ratio

        scattered_score = scattered_ratio * 0.5
        continuous_score = continuous_ratio * 1.5
        total_overtemp_score = scattered_score + continuous_score

        deviation_score = (analysis.max_overtemp_deviation / temp_range) * 0.3 if temp_range > 0 else 0.0

        fluctuation_ratio = analysis.temp_fluctuation / temp_range if temp_range > 0 else 0.0
        fluctuation_score = min(0.2, fluctuation_ratio * 0.5)

        base_score = (
            total_overtemp_score * 0.6 +
            deviation_score * 0.25 +
            fluctuation_score * 0.15
        )

        return base_score

    def _apply_sensitivity_adjustment(
        self, base_score: float, analysis: TemperatureAnalysisResult,
        sensitivity: CargoSensitivityConfig, task: DeliveryTask
    ) -> float:
        if base_score == 0:
            return 0.0

        adjusted_score = base_score

        if analysis.total_overtemp_points > 0:
            adjusted_score *= sensitivity.overtemp_duration_factor

        if analysis.max_continuous_overtemp_points > 0:
            continuous_penalty = (analysis.max_continuous_overtemp_ratio * 
                                   (sensitivity.continuous_overtemp_penalty - 1.0))
            adjusted_score += continuous_penalty

        fluctuation_threshold = (task.temp_upper - task.temp_lower) / sensitivity.fluctuation_tolerance_factor
        if analysis.temp_fluctuation > fluctuation_threshold:
            fluctuation_penalty = (analysis.temp_fluctuation - fluctuation_threshold) / (task.temp_upper - task.temp_lower)
            adjusted_score += fluctuation_penalty * 0.3

        return min(1.0, adjusted_score)

    def _generate_detailed_explanation(
        self, analysis: TemperatureAnalysisResult, 
        sensitivity: CargoSensitivityConfig, task: DeliveryTask
    ) -> str:
        parts = []

        if analysis.total_overtemp_points == 0:
            parts.append("温度记录全部正常")
        else:
            total_percent = round(analysis.total_overtemp_ratio * 100, 1)
            parts.append(f"超温记录占比 {total_percent}%")

            if analysis.max_continuous_overtemp_points > 0:
                continuous_percent = round(analysis.max_continuous_overtemp_ratio * 100, 1)
                parts.append(f"最长连续超温 {analysis.max_continuous_overtemp_points} 个采样点（占比 {continuous_percent}%）")

            if analysis.scattered_overtemp_count > 0:
                parts.append(f"零散超温 {analysis.scattered_overtemp_count} 个采样点")

            if analysis.max_overtemp_deviation > 0:
                temp_range = task.temp_upper - task.temp_lower
                deviation_percent = round(analysis.max_overtemp_deviation / temp_range * 100, 1) if temp_range > 0 else 0
                parts.append(f"最大超温偏差 {analysis.max_overtemp_deviation:.2f}°C（约 {deviation_percent}%）")

        if analysis.temp_fluctuation > 0:
            max_temp = max(task.recent_temperatures)
            min_temp = min(task.recent_temperatures)
            parts.append(f"温度波动范围 {min_temp}°C 至 {max_temp}°C（波动幅度 {analysis.temp_fluctuation:.2f}°C）")

        parts.append(f"货物类型敏感度：{sensitivity.sensitivity_level}")

        return "；".join(parts)

    def _generate_suggestions(
        self, risk_level: RiskLevel, analysis: TemperatureAnalysisResult,
        sensitivity: CargoSensitivityConfig, task: DeliveryTask
    ) -> List[str]:
        suggestions = []

        if risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            suggestions.append("立即检查冷机制冷能力")
            suggestions.append("安排技术人员对制冷系统进行全面检修")

        if analysis.max_continuous_overtemp_points > 0:
            suggestions.append("连续超温情况严重，请重点排查制冷系统故障")
            suggestions.append("增加温度监测频率，建议实时监控")

        if analysis.total_overtemp_points > 0:
            suggestions.append("检查温度传感器校准情况")
            
            if sensitivity.sensitivity_level in ["极高", "高"]:
                suggestions.append(f"{task.cargo_type}敏感度为{sensitivity.sensitivity_level}级，建议优先处理")

        if analysis.temp_fluctuation > (task.temp_upper - task.temp_lower) * 0.3:
            suggestions.append("温度波动较大，检查车门密封性能")
            suggestions.append("减少不必要的开门次数")

        if not suggestions:
            suggestions.append("继续保持当前监测频率")

        return suggestions
