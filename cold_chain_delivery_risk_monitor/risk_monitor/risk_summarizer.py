from dataclasses import dataclass, field
from typing import List, Dict, Any
from collections import Counter
from models.delivery_task import RiskLevel
from risk_calculator import RiskAssessmentResult


@dataclass
class RiskSummary:
    total_tasks: int
    risk_distribution: Dict[RiskLevel, int]
    highest_risk_order: RiskAssessmentResult
    overall_risk_score: float
    overall_risk_level: RiskLevel
    key_risks: List[str]
    total_cargo_value: float
    high_risk_cargo_value: float


class RiskSummarizer:
    def summarize(self, results: List[RiskAssessmentResult]) -> RiskSummary:
        if not results:
            raise ValueError("没有配送任务结果可供汇总")

        total_tasks = len(results)
        risk_distribution = self._calculate_risk_distribution(results)
        highest_risk_order = self._find_highest_risk_order(results)
        overall_risk_score = self._calculate_overall_score(results)
        overall_risk_level = self._determine_overall_level(overall_risk_score, risk_distribution)
        key_risks = self._identify_key_risks(results)
        total_cargo_value = sum(r.cargo_value for r in results)
        high_risk_cargo_value = sum(
            r.cargo_value for r in results
            if r.overall_risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]
        )

        return RiskSummary(
            total_tasks=total_tasks,
            risk_distribution=risk_distribution,
            highest_risk_order=highest_risk_order,
            overall_risk_score=round(overall_risk_score, 4),
            overall_risk_level=overall_risk_level,
            key_risks=key_risks,
            total_cargo_value=total_cargo_value,
            high_risk_cargo_value=high_risk_cargo_value,
        )

    def _calculate_risk_distribution(self, results: List[RiskAssessmentResult]) -> Dict[RiskLevel, int]:
        distribution = {
            RiskLevel.LOW: 0,
            RiskLevel.MEDIUM: 0,
            RiskLevel.HIGH: 0,
            RiskLevel.CRITICAL: 0,
        }
        for result in results:
            distribution[result.overall_risk_level] += 1
        return distribution

    def _find_highest_risk_order(self, results: List[RiskAssessmentResult]) -> RiskAssessmentResult:
        priority_order = {
            RiskLevel.CRITICAL: 4,
            RiskLevel.HIGH: 3,
            RiskLevel.MEDIUM: 2,
            RiskLevel.LOW: 1,
        }

        sorted_results = sorted(
            results,
            key=lambda x: (priority_order[x.overall_risk_level], x.overall_risk_score),
            reverse=True
        )
        return sorted_results[0]

    def _calculate_overall_score(self, results: List[RiskAssessmentResult]) -> float:
        if not results:
            return 0.0

        weighted_sum = 0.0
        total_weight = 0.0

        for result in results:
            if result.cargo_value > 0:
                weight = result.cargo_value
            else:
                weight = 1.0

            weighted_sum += result.overall_risk_score * weight
            total_weight += weight

        if total_weight == 0:
            return sum(r.overall_risk_score for r in results) / len(results)

        return weighted_sum / total_weight

    def _determine_overall_level(self, score: float, distribution: Dict[RiskLevel, int]) -> RiskLevel:
        critical_count = distribution.get(RiskLevel.CRITICAL, 0)
        high_count = distribution.get(RiskLevel.HIGH, 0)
        total_tasks = sum(distribution.values())

        if critical_count > 0:
            critical_ratio = critical_count / total_tasks
            if critical_ratio >= 0.2:
                return RiskLevel.CRITICAL
            elif critical_ratio >= 0.1:
                return RiskLevel.HIGH

        if high_count + critical_count >= total_tasks * 0.3:
            return RiskLevel.HIGH

        if score < 0.2:
            return RiskLevel.LOW
        elif score < 0.4:
            return RiskLevel.MEDIUM
        elif score < 0.7:
            return RiskLevel.HIGH
        else:
            return RiskLevel.CRITICAL

    def _identify_key_risks(self, results: List[RiskAssessmentResult]) -> List[str]:
        high_risk_results = [
            r for r in results
            if r.overall_risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]
        ]

        if not high_risk_results:
            return ["当前所有配送任务风险可控"]

        risk_types = []
        for result in high_risk_results:
            for dim in result.dimension_results:
                if dim.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
                    risk_types.append(dim.dimension_name)

        if not risk_types:
            return ["存在高风险任务，请详细查看各任务风险报告"]

        risk_counter = Counter(risk_types)
        total_high_risk = len(high_risk_results)

        key_risks = []
        for risk_type, count in risk_counter.most_common(3):
            ratio = count / total_high_risk * 100
            key_risks.append(f"{risk_type}问题（影响 {count} 个任务，占比 {ratio:.1f}%）")

        return key_risks
