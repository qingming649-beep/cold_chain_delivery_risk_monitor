import pytest
from models.delivery_task import DeliveryTask, RiskLevel, RefrigeratorStatus


class TestDeliveryTask:
    def test_valid_task_creation(self):
        task = DeliveryTask(
            order_id="ORD001",
            cargo_type="生鲜肉类",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=5.0,
            temp_lower=-2.0,
            recent_temperatures=[2.0, 1.5, 3.0, 0.5],
            door_open_count=2,
            refrigerator_status=RefrigeratorStatus.NORMAL,
            cargo_value=50000.0,
            is_expiring_soon=False,
        )

        assert task.order_id == "ORD001"
        assert task.cargo_type == "生鲜肉类"
        assert task.estimated_duration == 120.0
        assert task.current_duration == 60.0
        assert task.temp_upper == 5.0
        assert task.temp_lower == -2.0
        assert task.recent_temperatures == [2.0, 1.5, 3.0, 0.5]
        assert task.door_open_count == 2
        assert task.refrigerator_status == RefrigeratorStatus.NORMAL
        assert task.cargo_value == 50000.0
        assert task.is_expiring_soon is False

    def test_default_values(self):
        task = DeliveryTask(
            order_id="ORD002",
            cargo_type="蔬菜",
            origin="上海",
            destination="杭州",
            estimated_duration=90.0,
            current_duration=30.0,
            temp_upper=8.0,
            temp_lower=2.0,
        )

        assert task.recent_temperatures == []
        assert task.door_open_count == 0
        assert task.refrigerator_status == RefrigeratorStatus.NORMAL
        assert task.cargo_value == 0.0
        assert task.is_expiring_soon is False

    def test_negative_current_duration_raises_error(self):
        with pytest.raises(ValueError, match="当前运输时长不能为负数"):
            DeliveryTask(
                order_id="ORD003",
                cargo_type="水果",
                origin="广州",
                destination="深圳",
                estimated_duration=60.0,
                current_duration=-10.0,
                temp_upper=10.0,
                temp_lower=0.0,
            )

    def test_zero_estimated_duration_raises_error(self):
        with pytest.raises(ValueError, match="预计运输时长必须大于0"):
            DeliveryTask(
                order_id="ORD004",
                cargo_type="海鲜",
                origin="青岛",
                destination="济南",
                estimated_duration=0.0,
                current_duration=30.0,
                temp_upper=2.0,
                temp_lower=-5.0,
            )

    def test_invalid_temp_range_raises_error(self):
        with pytest.raises(ValueError, match="温度上限必须大于温度下限"):
            DeliveryTask(
                order_id="ORD005",
                cargo_type="乳制品",
                origin="成都",
                destination="重庆",
                estimated_duration=120.0,
                current_duration=60.0,
                temp_upper=0.0,
                temp_lower=5.0,
            )

    def test_negative_door_open_count_raises_error(self):
        with pytest.raises(ValueError, match="开门次数不能为负数"):
            DeliveryTask(
                order_id="ORD006",
                cargo_type="冰淇淋",
                origin="南京",
                destination="苏州",
                estimated_duration=90.0,
                current_duration=45.0,
                temp_upper=-10.0,
                temp_lower=-20.0,
                door_open_count=-1,
            )

    def test_negative_cargo_value_raises_error(self):
        with pytest.raises(ValueError, match="货物价值不能为负数"):
            DeliveryTask(
                order_id="ORD007",
                cargo_type="疫苗",
                origin="武汉",
                destination="长沙",
                estimated_duration=180.0,
                current_duration=90.0,
                temp_upper=8.0,
                temp_lower=2.0,
                cargo_value=-1000.0,
            )


class TestRiskLevel:
    def test_risk_level_values(self):
        assert RiskLevel.LOW.value == "低风险"
        assert RiskLevel.MEDIUM.value == "中风险"
        assert RiskLevel.HIGH.value == "高风险"
        assert RiskLevel.CRITICAL.value == "极高风险"


class TestRefrigeratorStatus:
    def test_refrigerator_status_values(self):
        assert RefrigeratorStatus.NORMAL.value == "正常"
        assert RefrigeratorStatus.WARNING.value == "预警"
        assert RefrigeratorStatus.FAULT.value == "故障"
