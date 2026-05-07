import pytest
from models.delivery_task import DeliveryTask, RefrigeratorStatus
from risk_calculator import (
    TemperatureRiskCalculator,
    OperationRiskCalculator,
    ComprehensiveRiskCalculator,
)
from config.cargo_sensitivity import get_cargo_sensitivity_config


class TestCargoSensitivityComparison:
    """
    测试场景1：同样超温但货物类型不同
    验证不同货物类型（疫苗 vs 普通蔬菜）对相同超温情况的风险评估差异
    """

    def setup_method(self):
        self.temp_calculator = TemperatureRiskCalculator()
        self.comprehensive_calculator = ComprehensiveRiskCalculator()

    def test_same_overtemp_different_cargo_types(self):
        """
        测试场景：相同超温数据，不同货物类型
        - 疫苗（极高敏感度）vs 普通蔬菜（低敏感度）
        - 同样的超温数据：50%超温，有连续超温段
        """
        base_temps = [5.0, 4.5, 12.0, 11.5, 13.0, 3.0, 4.0, 10.0, 11.0, 2.0]
        temp_upper = 8.0
        temp_lower = 2.0

        vaccine_task = DeliveryTask(
            order_id="VAC001",
            cargo_type="疫苗",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=temp_upper,
            temp_lower=temp_lower,
            recent_temperatures=base_temps,
            door_open_count=0,
            refrigerator_status=RefrigeratorStatus.NORMAL,
            cargo_value=200000.0,
            is_expiring_soon=False,
        )

        veg_task = DeliveryTask(
            order_id="VEG001",
            cargo_type="普通蔬菜",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=temp_upper,
            temp_lower=temp_lower,
            recent_temperatures=base_temps,
            door_open_count=0,
            refrigerator_status=RefrigeratorStatus.NORMAL,
            cargo_value=5000.0,
            is_expiring_soon=False,
        )

        vaccine_result = self.temp_calculator.calculate(vaccine_task)
        veg_result = self.temp_calculator.calculate(veg_task)

        assert vaccine_result.risk_score > veg_result.risk_score, \
            "疫苗的温度风险评分应该高于普通蔬菜"
        
        assert "极高" in vaccine_result.explanation, \
            "疫苗的敏感度应该是极高"
        assert "低" in veg_result.explanation or "中低" in veg_result.explanation, \
            "普通蔬菜的敏感度应该是低或中低"

        vaccine_comprehensive = self.comprehensive_calculator.calculate(vaccine_task)
        veg_comprehensive = self.comprehensive_calculator.calculate(veg_task)

        assert vaccine_comprehensive.overall_risk_score >= veg_comprehensive.overall_risk_score, \
            "疫苗的综合风险评分应该高于或等于普通蔬菜"

        print("\n【货物敏感度对比测试结果】")
        print(f"  疫苗温度风险评分: {vaccine_result.risk_score:.4f}, 等级: {vaccine_result.risk_level.value}")
        print(f"  普通蔬菜温度风险评分: {veg_result.risk_score:.4f}, 等级: {veg_result.risk_level.value}")
        print(f"  疫苗综合风险评分: {vaccine_comprehensive.overall_risk_score:.4f}, 等级: {vaccine_comprehensive.overall_risk_level.value}")
        print(f"  普通蔬菜综合风险评分: {veg_comprehensive.overall_risk_score:.4f}, 等级: {veg_comprehensive.overall_risk_level.value}")


class TestContinuousVsScatteredOvertemp:
    """
    测试场景2：连续超温 vs 零散超温
    验证连续超温比零散超温风险更高
    """

    def setup_method(self):
        self.temp_calculator = TemperatureRiskCalculator()

    def test_continuous_vs_scattered_same_overtemp_ratio(self):
        """
        测试场景：相同超温比例，不同分布
        - 连续超温：[正常, 正常, 超温, 超温, 超温, 超温, 超温, 正常, 正常, 正常] (50%超温，连续5个)
        - 零散超温：[超温, 正常, 超温, 正常, 超温, 正常, 超温, 正常, 超温, 正常] (50%超温，零散分布)
        """
        temp_upper = 8.0
        temp_lower = 2.0
        normal_temp = 5.0
        overtemp = 12.0

        continuous_temps = [
            normal_temp, normal_temp,
            overtemp, overtemp, overtemp, overtemp, overtemp,
            normal_temp, normal_temp, normal_temp
        ]

        scattered_temps = [
            overtemp, normal_temp,
            overtemp, normal_temp,
            overtemp, normal_temp,
            overtemp, normal_temp,
            overtemp, normal_temp
        ]

        continuous_task = DeliveryTask(
            order_id="CONT001",
            cargo_type="生鲜肉类",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=temp_upper,
            temp_lower=temp_lower,
            recent_temperatures=continuous_temps,
            door_open_count=0,
            refrigerator_status=RefrigeratorStatus.NORMAL,
            cargo_value=50000.0,
            is_expiring_soon=False,
        )

        scattered_task = DeliveryTask(
            order_id="SCAT001",
            cargo_type="生鲜肉类",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=temp_upper,
            temp_lower=temp_lower,
            recent_temperatures=scattered_temps,
            door_open_count=0,
            refrigerator_status=RefrigeratorStatus.NORMAL,
            cargo_value=50000.0,
            is_expiring_soon=False,
        )

        continuous_result = self.temp_calculator.calculate(continuous_task)
        scattered_result = self.temp_calculator.calculate(scattered_task)

        assert continuous_result.risk_score > scattered_result.risk_score, \
            "连续超温的风险评分应该高于零散超温"
        
        assert "连续超温" in continuous_result.explanation, \
            "连续超温的解释应该包含'连续超温'"

        print("\n【连续超温 vs 零散超温对比测试结果】")
        print(f"  连续超温 (50%比例, 连续5个): 评分 {continuous_result.risk_score:.4f}, 等级 {continuous_result.risk_level.value}")
        print(f"  零散超温 (50%比例, 交叉分布): 评分 {scattered_result.risk_score:.4f}, 等级 {scattered_result.risk_level.value}")
        print(f"  连续超温比零散超温风险高出: {(continuous_result.risk_score - scattered_result.risk_score) * 100:.2f}%")

    def test_long_continuous_vs_short_continuous(self):
        """
        测试场景：不同长度的连续超温
        - 长连续超温：连续8个超温
        - 短连续超温：连续3个超温
        """
        temp_upper = 8.0
        temp_lower = 2.0
        normal_temp = 5.0
        overtemp = 12.0

        long_continuous_temps = [normal_temp] + [overtemp] * 8 + [normal_temp]
        short_continuous_temps = [normal_temp] * 3 + [overtemp] * 3 + [normal_temp] * 3

        long_task = DeliveryTask(
            order_id="LONG001",
            cargo_type="生鲜肉类",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=temp_upper,
            temp_lower=temp_lower,
            recent_temperatures=long_continuous_temps,
            door_open_count=0,
            refrigerator_status=RefrigeratorStatus.NORMAL,
            cargo_value=50000.0,
            is_expiring_soon=False,
        )

        short_task = DeliveryTask(
            order_id="SHORT001",
            cargo_type="生鲜肉类",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=temp_upper,
            temp_lower=temp_lower,
            recent_temperatures=short_continuous_temps,
            door_open_count=0,
            refrigerator_status=RefrigeratorStatus.NORMAL,
            cargo_value=50000.0,
            is_expiring_soon=False,
        )

        long_result = self.temp_calculator.calculate(long_task)
        short_result = self.temp_calculator.calculate(short_task)

        assert long_result.risk_score > short_result.risk_score, \
            "长连续超温的风险评分应该更高"

        print("\n【长连续超温 vs 短连续超温对比测试结果】")
        print(f"  长连续超温 (连续8个): 评分 {long_result.risk_score:.4f}")
        print(f"  短连续超温 (连续3个): 评分 {short_result.risk_score:.4f}")


class TestDoorOpenWithTemperatureFluctuation:
    """
    测试场景3：开门次数与温度波动关联
    验证开门多且温度波动大的风险高于开门多但温度稳定的
    """

    def setup_method(self):
        self.operation_calculator = OperationRiskCalculator()

    def test_door_open_with_fluctuation_vs_stable(self):
        """
        测试场景：相同开门次数，不同温度波动
        - 场景A：开门5次，温度波动大（超出正常范围的30%）
        - 场景B：开门5次，温度稳定
        """
        temp_upper = 8.0
        temp_lower = 2.0
        temp_range = temp_upper - temp_lower

        high_fluctuation_temps = [0.0, 10.0, 1.0, 9.0, 2.0, 8.0, 3.0, 7.0]
        stable_temps = [5.0, 5.2, 4.8, 5.1, 4.9, 5.0, 5.1, 4.8]

        fluctuation_task = DeliveryTask(
            order_id="FLUC001",
            cargo_type="生鲜肉类",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=temp_upper,
            temp_lower=temp_lower,
            recent_temperatures=high_fluctuation_temps,
            door_open_count=5,
            refrigerator_status=RefrigeratorStatus.NORMAL,
            cargo_value=50000.0,
            is_expiring_soon=False,
        )

        stable_task = DeliveryTask(
            order_id="STAB001",
            cargo_type="生鲜肉类",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=temp_upper,
            temp_lower=temp_lower,
            recent_temperatures=stable_temps,
            door_open_count=5,
            refrigerator_status=RefrigeratorStatus.NORMAL,
            cargo_value=50000.0,
            is_expiring_soon=False,
        )

        fluctuation_result = self.operation_calculator.calculate(fluctuation_task)
        stable_result = self.operation_calculator.calculate(stable_task)

        assert fluctuation_result.risk_score > stable_result.risk_score, \
            "开门后温度波动大的操作风险评分应该更高"
        
        assert "温度波动明显" in fluctuation_result.explanation or "风险显著提升" in fluctuation_result.explanation, \
            "开门导致温度波动的解释应该包含相关描述"
        
        assert "提升至" in fluctuation_result.explanation or "2.0倍" in fluctuation_result.explanation or "1.5倍" in fluctuation_result.explanation, \
            "开门导致温度波动应该有风险评分提升倍数"

        print("\n【开门关联温度波动对比测试结果】")
        print(f"  开门5次 + 温度波动大: 评分 {fluctuation_result.risk_score:.4f}, 等级 {fluctuation_result.risk_level.value}")
        print(f"  解释: {fluctuation_result.explanation}")
        print(f"  开门5次 + 温度稳定: 评分 {stable_result.risk_score:.4f}, 等级 {stable_result.risk_level.value}")
        print(f"  解释: {stable_result.explanation}")
        print(f"  因温度波动，风险提升倍数约为: {fluctuation_result.risk_score / stable_result.risk_score:.1f}x")

    def test_no_door_open_with_fluctuation(self):
        """
        测试场景：无开门但温度波动
        验证没有开门操作时，温度波动不会提升操作风险
        """
        temp_upper = 8.0
        temp_lower = 2.0

        high_fluctuation_temps = [0.0, 10.0, 1.0, 9.0, 2.0, 8.0]

        task = DeliveryTask(
            order_id="NO_DOOR001",
            cargo_type="生鲜肉类",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=temp_upper,
            temp_lower=temp_lower,
            recent_temperatures=high_fluctuation_temps,
            door_open_count=0,
            refrigerator_status=RefrigeratorStatus.NORMAL,
            cargo_value=50000.0,
            is_expiring_soon=False,
        )

        result = self.operation_calculator.calculate(task)

        assert result.risk_score == 0.0 or result.risk_score < 0.1, \
            "没有开门操作时，操作风险应该为0或极低"
        
        assert "无开门记录" in result.explanation, \
            "没有开门操作的解释应该包含'无开门记录'"

        print("\n【无开门但温度波动测试结果】")
        print(f"  无开门操作 + 温度波动大: 评分 {result.risk_score:.4f}")
        print(f"  解释: {result.explanation}")


class TestCombinedScenarios:
    """
    综合场景测试
    """

    def test_vaccine_with_continuous_overtemp(self):
        """
        极端场景：疫苗 + 连续超温
        验证极高敏感度货物 + 连续超温的风险评估
        """
        temp_upper = 8.0
        temp_lower = 2.0
        overtemp = 15.0
        normal_temp = 5.0

        temps = [normal_temp] + [overtemp] * 6 + [normal_temp]

        task = DeliveryTask(
            order_id="CRITICAL001",
            cargo_type="疫苗",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=80.0,
            temp_upper=temp_upper,
            temp_lower=temp_lower,
            recent_temperatures=temps,
            door_open_count=3,
            refrigerator_status=RefrigeratorStatus.WARNING,
            cargo_value=500000.0,
            is_expiring_soon=True,
        )

        calculator = ComprehensiveRiskCalculator()
        result = calculator.calculate(task)

        print("\n【极端场景：疫苗 + 连续超温测试结果】")
        print(f"  综合风险评分: {result.overall_risk_score:.4f}")
        print(f"  综合风险等级: {result.overall_risk_level.value}")
        print(f"  风险解释: {result.risk_explanation}")
        print(f"  建议数量: {len(result.suggestions)}")
        for i, s in enumerate(result.suggestions[:5]):
            print(f"    - {s}")
        if len(result.suggestions) > 5:
            print(f"    ... 还有 {len(result.suggestions) - 5} 条建议")
