import pytest
from models.delivery_task import DeliveryTask, RiskLevel, RefrigeratorStatus
from risk_calculator import ComprehensiveRiskCalculator, RiskAssessmentResult
from risk_monitor import RiskSummarizer, ColdChainRiskMonitor


class TestRiskSummarizer:
    def setup_method(self):
        self.summarizer = RiskSummarizer()
        self.risk_calculator = ComprehensiveRiskCalculator()

    def test_summarize_empty_results_raises_error(self):
        with pytest.raises(ValueError, match="没有配送任务结果可供汇总"):
            self.summarizer.summarize([])

    def test_summarize_single_task(self):
        task = DeliveryTask(
            order_id="ORD101",
            cargo_type="生鲜",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=5.0,
            temp_lower=-2.0,
            recent_temperatures=[2.0, 1.5, 3.0],
            door_open_count=1,
            refrigerator_status=RefrigeratorStatus.NORMAL,
            cargo_value=10000.0,
            is_expiring_soon=False,
        )

        result = self.risk_calculator.calculate(task)
        summary = self.summarizer.summarize([result])

        assert summary.total_tasks == 1
        assert summary.total_cargo_value == 10000.0
        assert summary.highest_risk_order.order_id == "ORD101"

    def test_summarize_multiple_tasks_with_various_risks(self):
        tasks = [
            DeliveryTask(
                order_id="ORD201",
                cargo_type="普通蔬菜",
                origin="北京",
                destination="天津",
                estimated_duration=120.0,
                current_duration=60.0,
                temp_upper=10.0,
                temp_lower=0.0,
                recent_temperatures=[5.0, 4.5, 6.0],
                door_open_count=1,
                refrigerator_status=RefrigeratorStatus.NORMAL,
                cargo_value=5000.0,
                is_expiring_soon=False,
            ),
            DeliveryTask(
                order_id="ORD202",
                cargo_type="高档海鲜",
                origin="青岛",
                destination="济南",
                estimated_duration=180.0,
                current_duration=200.0,
                temp_upper=0.0,
                temp_lower=-5.0,
                recent_temperatures=[2.0, 5.0, 3.0],
                door_open_count=3,
                refrigerator_status=RefrigeratorStatus.WARNING,
                cargo_value=80000.0,
                is_expiring_soon=False,
            ),
            DeliveryTask(
                order_id="ORD203",
                cargo_type="疫苗",
                origin="上海",
                destination="杭州",
                estimated_duration=90.0,
                current_duration=150.0,
                temp_upper=8.0,
                temp_lower=2.0,
                recent_temperatures=[10.0, 12.0, 11.0],
                door_open_count=5,
                refrigerator_status=RefrigeratorStatus.FAULT,
                cargo_value=200000.0,
                is_expiring_soon=True,
            ),
        ]

        results = [self.risk_calculator.calculate(task) for task in tasks]
        summary = self.summarizer.summarize(results)

        assert summary.total_tasks == 3
        assert summary.total_cargo_value == 5000 + 80000 + 200000
        assert summary.highest_risk_order.order_id == "ORD203"
        assert summary.high_risk_cargo_value > 0
        assert len(summary.key_risks) > 0

    def test_risk_distribution(self):
        low_task = DeliveryTask(
            order_id="ORD301",
            cargo_type="普通",
            origin="A",
            destination="B",
            estimated_duration=60.0,
            current_duration=30.0,
            temp_upper=10.0,
            temp_lower=0.0,
            recent_temperatures=[5.0],
            refrigerator_status=RefrigeratorStatus.NORMAL,
        )

        critical_task = DeliveryTask(
            order_id="ORD302",
            cargo_type="贵重",
            origin="C",
            destination="D",
            estimated_duration=60.0,
            current_duration=30.0,
            temp_upper=0.0,
            temp_lower=-10.0,
            recent_temperatures=[10.0],
            refrigerator_status=RefrigeratorStatus.FAULT,
            cargo_value=100000.0,
        )

        results = [
            self.risk_calculator.calculate(low_task),
            self.risk_calculator.calculate(critical_task),
        ]
        summary = self.summarizer.summarize(results)

        assert summary.risk_distribution[RiskLevel.CRITICAL] >= 1


class TestColdChainRiskMonitor:
    def setup_method(self):
        self.monitor = ColdChainRiskMonitor()

    def test_assess_single_task(self):
        task = DeliveryTask(
            order_id="ORD401",
            cargo_type="生鲜",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=5.0,
            temp_lower=-2.0,
        )

        result = self.monitor.assess_single_task(task)
        assert result.order_id == "ORD401"
        assert isinstance(result.overall_risk_score, float)

    def test_assess_multiple_tasks(self):
        tasks = [
            DeliveryTask(
                order_id=f"ORD50{i}",
                cargo_type="生鲜",
                origin="北京",
                destination="天津",
                estimated_duration=120.0,
                current_duration=60.0,
                temp_upper=5.0,
                temp_lower=-2.0,
            )
            for i in range(3)
        ]

        results = self.monitor.assess_multiple_tasks(tasks)
        assert len(results) == 3
        assert all(r.order_id.startswith("ORD50") for r in results)

    def test_generate_full_report(self):
        tasks = [
            DeliveryTask(
                order_id="ORD601",
                cargo_type="普通蔬菜",
                origin="北京",
                destination="天津",
                estimated_duration=120.0,
                current_duration=60.0,
                temp_upper=10.0,
                temp_lower=0.0,
                recent_temperatures=[5.0, 4.5, 6.0],
                door_open_count=1,
                refrigerator_status=RefrigeratorStatus.NORMAL,
                cargo_value=5000.0,
                is_expiring_soon=False,
            ),
            DeliveryTask(
                order_id="ORD602",
                cargo_type="高档海鲜",
                origin="青岛",
                destination="济南",
                estimated_duration=180.0,
                current_duration=270.0,
                temp_upper=0.0,
                temp_lower=-5.0,
                recent_temperatures=[10.0, 12.0, 8.0],
                door_open_count=8,
                refrigerator_status=RefrigeratorStatus.FAULT,
                cargo_value=150000.0,
                is_expiring_soon=True,
            ),
        ]

        report = self.monitor.generate_full_report(tasks)

        assert "summary" in report
        assert "individual_reports" in report
        assert "highest_risk_order" in report

        assert report["summary"]["total_tasks"] == 2
        assert len(report["individual_reports"]) == 2
        assert report["highest_risk_order"]["order_id"] == "ORD602"
