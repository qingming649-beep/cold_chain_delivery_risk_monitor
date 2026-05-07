from models.delivery_task import DeliveryTask, RefrigeratorStatus
from risk_monitor import ColdChainRiskMonitor
from risk_calculator import (
    TemperatureRiskCalculator,
    OperationRiskCalculator,
)
from config.cargo_sensitivity import get_cargo_sensitivity_config


def print_comparison(title: str, task1: DeliveryTask, task2: DeliveryTask, 
                      calculator):
    print("=" * 80)
    print(f"【{title}】")
    print("=" * 80)
    print()

    result1 = calculator.calculate(task1)
    result2 = calculator.calculate(task2)

    print(f"  {task1.order_id} ({task1.cargo_type}):")
    print(f"    风险评分: {result1.risk_score:.4f}")
    print(f"    风险等级: {result1.risk_level.value}")
    print(f"    解释: {result1.explanation}")
    print()

    print(f"  {task2.order_id} ({task2.cargo_type}):")
    print(f"    风险评分: {result2.risk_score:.4f}")
    print(f"    风险等级: {result2.risk_level.value}")
    print(f"    解释: {result2.explanation}")
    print()

    score_diff = result1.risk_score - result2.risk_score
    if score_diff > 0:
        ratio = score_diff / result2.risk_score * 100
        print(f"  {task1.order_id} 比 {task2.order_id} 风险高出 {ratio:.1f}%")
    elif score_diff < 0:
        ratio = (-score_diff) / result1.risk_score * 100
        print(f"  {task2.order_id} 比 {task1.order_id} 风险高出 {ratio:.1f}%")
    print()


def demo_sensitivity_comparison():
    """演示1：货物敏感度对比（同样超温，不同货物类型）
    """
    print("\n" + "=" * 80)
    print("演示1：货物敏感度对比")
    print("=" * 80)
    print("场景：相同的超温数据，不同的货物类型")
    print("- 疫苗（极高敏感度）vs 普通蔬菜（低敏感度）")
    print("- 同样的超温数据：50%超温，包含连续超温段")
    print()

    base_temps = [5.0, 4.5, 12.0, 11.5, 13.0, 3.0, 4.0, 10.0, 11.0, 2.0]
    temp_upper = 8.0
    temp_lower = 2.0

    vaccine_task = DeliveryTask(
        order_id="VAC-001",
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
        order_id="VEG-001",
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

    temp_calculator = TemperatureRiskCalculator()
    print_comparison(
        "货物敏感度对比：疫苗 vs 普通蔬菜",
        vaccine_task, veg_task, temp_calculator
    )


def demo_continuous_vs_scattered():
    """演示2：连续超温 vs 零散超温
    """
    print("\n" + "=" * 80)
    print("演示2：连续超温 vs 零散超温")
    print("=" * 80)
    print("场景：相同的超温比例，不同的分布方式")
    print("- 连续超温：连续5个超温采样点")
    print("- 零散超温：超温与正常交叉分布")
    print()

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
        order_id="CONT-001",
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
        order_id="SCAT-001",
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

    temp_calculator = TemperatureRiskCalculator()
    print_comparison(
        "连续超温 vs 零散超温（相同超温比例50%）",
        continuous_task, scattered_task, temp_calculator
    )


def demo_door_with_fluctuation():
    """演示3：开门次数与温度波动关联
    """
    print("\n" + "=" * 80)
    print("演示3：开门次数与温度波动关联")
    print("=" * 80)
    print("场景：相同开门次数相同，但温度波动不同")
    print("- 开门5次 + 温度波动大：开门导致温度失控")
    print("- 开门5次 + 温度稳定：开门操作规范，温度控制良好")
    print()

    temp_upper = 8.0
    temp_lower = 2.0

    high_fluctuation_temps = [0.0, 10.0, 1.0, 9.0, 2.0, 8.0, 3.0, 7.0]
    stable_temps = [5.0, 5.2, 4.8, 5.1, 4.9, 5.0, 5.1, 4.8]

    fluctuation_task = DeliveryTask(
        order_id="FLUC-001",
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
        order_id="STAB-001",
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

    op_calculator = OperationRiskCalculator()
    print_comparison(
        "开门5次 + 温度波动大 vs 开门5次 + 温度稳定",
        fluctuation_task, stable_task, op_calculator
    )


def demo_full_report():
    """演示4：完整报告
    """
    print("\n" + "=" * 80)
    print("演示4：完整风险监控报告")
    print("=" * 80)
    print()

    tasks = [
        DeliveryTask(
            order_id="ORD-001",
            cargo_type="普通蔬菜",
            origin="北京",
            destination="天津",
            estimated_duration=120.0,
            current_duration=60.0,
            temp_upper=10.0,
            temp_lower=0.0,
            recent_temperatures=[5.0, 4.5, 6.0, 3.5, 5.5, 4.0],
            door_open_count=1,
            refrigerator_status=RefrigeratorStatus.NORMAL,
            cargo_value=5000.0,
            is_expiring_soon=False,
        ),
        DeliveryTask(
            order_id="ORD-002",
            cargo_type="疫苗",
            origin="上海",
            destination="杭州",
            estimated_duration=90.0,
            current_duration=95.0,
            temp_upper=8.0,
            temp_lower=2.0,
            recent_temperatures=[10.0, 12.0, 11.0, 9.0, 13.0, 11.5],
            door_open_count=6,
            refrigerator_status=RefrigeratorStatus.WARNING,
            cargo_value=200000.0,
            is_expiring_soon=True,
        ),
        DeliveryTask(
            order_id="ORD-003",
            cargo_type="高档海鲜",
            origin="青岛",
            destination="济南",
            estimated_duration=150.0,
            current_duration=250.0,
            temp_upper=0.0,
            temp_lower=-5.0,
            recent_temperatures=[5.0, 8.0, 10.0, 6.0, 7.0, 9.0],
            door_open_count=8,
            refrigerator_status=RefrigeratorStatus.FAULT,
            cargo_value=120000.0,
            is_expiring_soon=True,
        ),
    ]

    monitor = ColdChainRiskMonitor()
    monitor.print_report(tasks)


def main():
    print("=" * 80)
    print("冷链配送风险监控工具 - 新功能演示")
    print("=" * 80)
    print()
    print("主要改进功能：")
    print("1. 货物敏感度分级：不同货物类型有不同温度敏感度")
    print("   - 疫苗/生物制品：极高敏感度")
    print("   - 高档海鲜/冰淇淋：高敏感度")
    print("   - 生鲜肉类/乳制品：中高敏感度")
    print("   - 普通蔬菜/水果：低敏感度")
    print()
    print("2. 连续超温检测：连续超温比零散超温风险更高")
    print("   - 连续超温惩罚系数：1.5倍起")
    print("   - 零散超温惩罚系数：0.5倍")
    print()
    print("3. 开门与温度波动关联：")
    print("   - 开门后温度波动大：风险评分提升1.5-2.5倍")
    print("   - 开门后温度稳定：风险评分不变")
    print()
    print("4. 命令行工具：支持JSON文件输入")
    print("   - python main.py --input sample_data.json")
    print("=" * 80)
    print()

    demo_sensitivity_comparison()
    demo_continuous_vs_scattered()
    demo_door_with_fluctuation()
    demo_full_report()

    print("\n" + "=" * 80)
    print("演示结束")
    print("=" * 80)
    print()


if __name__ == "__main__":
    main()
