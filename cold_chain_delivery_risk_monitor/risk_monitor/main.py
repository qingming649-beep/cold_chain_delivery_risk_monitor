from typing import List, Dict, Any
from models.delivery_task import DeliveryTask, RiskLevel, RefrigeratorStatus
from risk_calculator import ComprehensiveRiskCalculator, RiskAssessmentResult
from .risk_summarizer import RiskSummarizer, RiskSummary


class ColdChainRiskMonitor:
    def __init__(self):
        self.risk_calculator = ComprehensiveRiskCalculator()
        self.risk_summarizer = RiskSummarizer()

    def assess_single_task(self, task: DeliveryTask) -> RiskAssessmentResult:
        return self.risk_calculator.calculate(task)

    def assess_multiple_tasks(self, tasks: List[DeliveryTask]) -> List[RiskAssessmentResult]:
        results = []
        for task in tasks:
            result = self.risk_calculator.calculate(task)
            results.append(result)
        return results

    def generate_full_report(self, tasks: List[DeliveryTask]) -> Dict[str, Any]:
        results = self.assess_multiple_tasks(tasks)
        summary = self.risk_summarizer.summarize(results)

        individual_reports = []
        for result in results:
            individual_reports.append(self._format_individual_report(result))

        return {
            "summary": self._format_summary(summary),
            "individual_reports": individual_reports,
            "highest_risk_order": self._format_individual_report(summary.highest_risk_order),
        }

    def _format_summary(self, summary: RiskSummary) -> Dict[str, Any]:
        risk_distribution = {
            level.value: count
            for level, count in summary.risk_distribution.items()
        }

        return {
            "total_tasks": summary.total_tasks,
            "risk_distribution": risk_distribution,
            "overall_risk_score": summary.overall_risk_score,
            "overall_risk_level": summary.overall_risk_level.value,
            "key_risks": summary.key_risks,
            "total_cargo_value": summary.total_cargo_value,
            "high_risk_cargo_value": summary.high_risk_cargo_value,
        }

    def _format_individual_report(self, result: RiskAssessmentResult) -> Dict[str, Any]:
        dimension_details = []
        for dim in result.dimension_results:
            dimension_details.append({
                "dimension": dim.dimension_name,
                "risk_score": dim.risk_score,
                "risk_level": dim.risk_level.value,
                "explanation": dim.explanation,
                "suggestions": dim.suggestions,
            })

        return {
            "order_id": result.order_id,
            "cargo_type": result.cargo_type,
            "cargo_value": result.cargo_value,
            "overall_risk_score": result.overall_risk_score,
            "overall_risk_level": result.overall_risk_level.value,
            "risk_explanation": result.risk_explanation,
            "suggestions": result.suggestions,
            "dimension_details": dimension_details,
        }

    def print_report(self, tasks: List[DeliveryTask]):
        report = self.generate_full_report(tasks)
        summary = report["summary"]
        highest_risk = report["highest_risk_order"]

        print("=" * 80)
        print("冷链配送风险监控报告")
        print("=" * 80)
        print()

        print("【整体风险汇总】")
        print(f"  配送任务总数: {summary['total_tasks']} 个")
        print(f"  整体风险评分: {summary['overall_risk_score']:.4f}")
        print(f"  整体风险等级: {summary['overall_risk_level']}")
        print(f"  货物总价值: {summary['total_cargo_value']:,.2f} 元")
        print(f"  高风险货物价值: {summary['high_risk_cargo_value']:,.2f} 元")
        print()

        print("  风险分布:")
        for level, count in summary["risk_distribution"].items():
            print(f"    - {level}: {count} 个")
        print()

        print("  主要风险类型:")
        for risk in summary["key_risks"]:
            print(f"    - {risk}")
        print()

        print("【最高风险订单详情】")
        print(f"  订单号: {highest_risk['order_id']}")
        print(f"  货物类型: {highest_risk['cargo_type']}")
        print(f"  货物价值: {highest_risk['cargo_value']:,.2f} 元")
        print(f"  风险评分: {highest_risk['overall_risk_score']:.4f}")
        print(f"  风险等级: {highest_risk['overall_risk_level']}")
        print(f"  风险解释: {highest_risk['risk_explanation']}")
        print()

        print("  建议处置动作:")
        for suggestion in highest_risk["suggestions"]:
            print(f"    - {suggestion}")
        print()

        print("【各任务风险详情】")
        for report in report["individual_reports"]:
            print(f"\n  订单: {report['order_id']} | 等级: {report['overall_risk_level']} | 评分: {report['overall_risk_score']:.4f}")
            print(f"    解释: {report['risk_explanation']}")

        print()
        print("=" * 80)
        print("报告结束")
        print("=" * 80)
