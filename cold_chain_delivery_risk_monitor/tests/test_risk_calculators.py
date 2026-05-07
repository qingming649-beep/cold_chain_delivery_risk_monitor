import pytest
from models.delivery_task import DeliveryTask, RiskLevel, RefrigeratorStatus
from risk_calculator import (
    TemperatureRiskCalculator,
    OperationRiskCalculator,
    EquipmentRiskCalculator,
    DurationRiskCalculator,
    CargoRiskCalculator,
    ComprehensiveRiskCalculator,
)


class TestTemperatureRiskCalculator:
    def setup_method(self):
        self.calculator = TemperatureRiskCalculator()

    def test_name_and_weight(self):
        assert self.calculator.name == "温度风险"
        assert self.calculator.weight == 0.35

    def test_no_temperature_records(self):
        task = DeliveryTask(
            order_id="ORD001",
            cargo_type="生鲜",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=5.0,
            temp_lower=-2.0,
            recent_temperatures=[],
        )

        result = self.calculator.calculate(task)
        assert result.dimension_name == "温度风险"
        assert result.risk_score == 0.0
        assert result.risk_level == RiskLevel.LOW
        assert "无温度记录" in result.explanation

    def test_normal_temperature(self):
        task = DeliveryTask(
            order_id="ORD002",
            cargo_type="生鲜",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=5.0,
            temp_lower=-2.0,
            recent_temperatures=[2.0, 1.5, 3.0, 0.5, 2.5],
        )

        result = self.calculator.calculate(task)
        assert result.risk_score < 0.2
        assert result.risk_level == RiskLevel.LOW

    def test_overtemperature(self):
        task = DeliveryTask(
            order_id="ORD003",
            cargo_type="冰淇淋",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=-10.0,
            temp_lower=-20.0,
            recent_temperatures=[-5.0, -3.0, 0.0, -2.0, -8.0],
        )

        result = self.calculator.calculate(task)
        assert result.risk_score > 0.0
        assert "超温" in result.explanation

    def test_temperature_fluctuation(self):
        task = DeliveryTask(
            order_id="ORD004",
            cargo_type="生鲜",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=5.0,
            temp_lower=-5.0,
            recent_temperatures=[4.0, -3.0, 3.5, -4.0, 2.0],
        )

        result = self.calculator.calculate(task)
        assert "波动" in result.explanation


class TestOperationRiskCalculator:
    def setup_method(self):
        self.calculator = OperationRiskCalculator()

    def test_name_and_weight(self):
        assert self.calculator.name == "操作风险"
        assert self.calculator.weight == 0.15

    def test_no_door_opens(self):
        task = DeliveryTask(
            order_id="ORD005",
            cargo_type="生鲜",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=5.0,
            temp_lower=-2.0,
            door_open_count=0,
        )

        result = self.calculator.calculate(task)
        assert result.risk_score == 0.0
        assert result.risk_level == RiskLevel.LOW
        assert "无开门记录" in result.explanation

    def test_frequent_door_opens(self):
        task = DeliveryTask(
            order_id="ORD006",
            cargo_type="生鲜",
            origin="北京",
            destination="天津",
            estimated_duration=60.0,
            current_duration=30.0,
            temp_upper=5.0,
            temp_lower=-2.0,
            door_open_count=5,
        )

        result = self.calculator.calculate(task)
        assert result.risk_score > 0.3
        assert "频率过高" in result.explanation


class TestEquipmentRiskCalculator:
    def setup_method(self):
        self.calculator = EquipmentRiskCalculator()

    def test_name_and_weight(self):
        assert self.calculator.name == "设备风险"
        assert self.calculator.weight == 0.25

    def test_normal_status(self):
        task = DeliveryTask(
            order_id="ORD007",
            cargo_type="生鲜",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=5.0,
            temp_lower=-2.0,
            refrigerator_status=RefrigeratorStatus.NORMAL,
        )

        result = self.calculator.calculate(task)
        assert result.risk_score == 0.0
        assert result.risk_level == RiskLevel.LOW
        assert "运行状态正常" in result.explanation

    def test_warning_status(self):
        task = DeliveryTask(
            order_id="ORD008",
            cargo_type="生鲜",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=5.0,
            temp_lower=-2.0,
            refrigerator_status=RefrigeratorStatus.WARNING,
        )

        result = self.calculator.calculate(task)
        assert result.risk_score == 0.5
        assert result.risk_level == RiskLevel.HIGH
        assert "预警信号" in result.explanation

    def test_fault_status(self):
        task = DeliveryTask(
            order_id="ORD009",
            cargo_type="生鲜",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=5.0,
            temp_lower=-2.0,
            refrigerator_status=RefrigeratorStatus.FAULT,
        )

        result = self.calculator.calculate(task)
        assert result.risk_score == 1.0
        assert result.risk_level == RiskLevel.CRITICAL
        assert "故障" in result.explanation


class TestDurationRiskCalculator:
    def setup_method(self):
        self.calculator = DurationRiskCalculator()

    def test_name_and_weight(self):
        assert self.calculator.name == "时效风险"
        assert self.calculator.weight == 0.15

    def test_on_time(self):
        task = DeliveryTask(
            order_id="ORD010",
            cargo_type="生鲜",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=5.0,
            temp_lower=-2.0,
        )

        result = self.calculator.calculate(task)
        assert result.risk_score == 0.0
        assert result.risk_level == RiskLevel.LOW
        assert "进度正常" in result.explanation

    def test_slight_overtime(self):
        task = DeliveryTask(
            order_id="ORD011",
            cargo_type="生鲜",
            origin="北京",
            destination="天津",
            estimated_duration=100.0,
            current_duration=115.0,
            temp_upper=5.0,
            temp_lower=-2.0,
        )

        result = self.calculator.calculate(task)
        assert 0.0 < result.risk_score < 0.4
        assert "超时" in result.explanation

    def test_severe_overtime(self):
        task = DeliveryTask(
            order_id="ORD012",
            cargo_type="生鲜",
            origin="北京",
            destination="天津",
            estimated_duration=100.0,
            current_duration=180.0,
            temp_upper=5.0,
            temp_lower=-2.0,
        )

        result = self.calculator.calculate(task)
        assert result.risk_score >= 0.6
        assert "严重超时" in result.explanation


class TestCargoRiskCalculator:
    def setup_method(self):
        self.calculator = CargoRiskCalculator()

    def test_name_and_weight(self):
        assert self.calculator.name == "货物风险"
        assert self.calculator.weight == 0.10

    def test_low_value_not_expiring(self):
        task = DeliveryTask(
            order_id="ORD013",
            cargo_type="普通蔬菜",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=10.0,
            temp_lower=0.0,
            cargo_value=5000.0,
            is_expiring_soon=False,
        )

        result = self.calculator.calculate(task)
        assert result.risk_score < 0.2
        assert result.risk_level == RiskLevel.LOW
        assert "价值较低" in result.explanation

    def test_high_value(self):
        task = DeliveryTask(
            order_id="ORD014",
            cargo_type="高档海鲜",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=5.0,
            temp_lower=-5.0,
            cargo_value=150000.0,
            is_expiring_soon=False,
        )

        result = self.calculator.calculate(task)
        assert result.risk_score >= 0.5
        assert "高价值货物" in result.explanation

    def test_expiring_soon(self):
        task = DeliveryTask(
            order_id="ORD015",
            cargo_type="生鲜牛奶",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=8.0,
            temp_lower=2.0,
            cargo_value=20000.0,
            is_expiring_soon=True,
        )

        result = self.calculator.calculate(task)
        assert "即将临期" in result.explanation


class TestComprehensiveRiskCalculator:
    def setup_method(self):
        self.calculator = ComprehensiveRiskCalculator()

    def test_normal_task_low_risk(self):
        task = DeliveryTask(
            order_id="ORD020",
            cargo_type="普通蔬菜",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=10.0,
            temp_lower=0.0,
            recent_temperatures=[5.0, 4.5, 6.0, 3.5, 5.5],
            door_open_count=1,
            refrigerator_status=RefrigeratorStatus.NORMAL,
            cargo_value=5000.0,
            is_expiring_soon=False,
        )

        result = self.calculator.calculate(task)
        assert result.overall_risk_level in [RiskLevel.LOW, RiskLevel.MEDIUM]
        assert result.order_id == "ORD020"
        assert len(result.suggestions) > 0

    def test_high_risk_task_with_critical_equipment(self):
        task = DeliveryTask(
            order_id="ORD021",
            cargo_type="高档海鲜",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=180.0,
            temp_upper=0.0,
            temp_lower=-10.0,
            recent_temperatures=[5.0, 8.0, 10.0, 6.0],
            door_open_count=10,
            refrigerator_status=RefrigeratorStatus.FAULT,
            cargo_value=200000.0,
            is_expiring_soon=True,
        )

        result = self.calculator.calculate(task)
        assert result.overall_risk_level == RiskLevel.CRITICAL
        assert "紧急" in result.suggestions[0]

    def test_dimension_results_count(self):
        task = DeliveryTask(
            order_id="ORD022",
            cargo_type="水果",
            origin="上海",
            destination="杭州",
            estimated_duration=90.0,
            current_duration=45.0,
            temp_upper=8.0,
            temp_lower=2.0,
        )

        result = self.calculator.calculate(task)
        assert len(result.dimension_results) == 5
