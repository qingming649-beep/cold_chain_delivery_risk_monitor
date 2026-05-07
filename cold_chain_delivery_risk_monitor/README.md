# 冷链配送风险监控工具

一套基于多维度风险评估的冷链配送风险监控系统，支持货物敏感度分级、连续超温检测、开门与温度波动联动评估等核心业务逻辑。

## 功能特性

- **多维度风险评估**：温度风险、操作风险、设备风险、时效风险、货物风险
- **货物敏感度分级**：不同货物类型有不同的温度敏感度参数
- **连续超温检测**：识别连续超温段，连续超温风险高于零散超温
- **开门与温度波动联动**：开门次数结合温度波动幅度评估操作风险
- **命令行工具**：支持JSON文件输入，输出格式化风险报告

## 项目结构

```
cold_chain_delivery_risk_monitor/
├── cli/                    # 命令行模块
│   ├── __init__.py
│   └── cli.py              # CLI解析逻辑
├── config/                 # 配置模块
│   ├── __init__.py
│   └── cargo_sensitivity.py # 货物敏感度配置
├── models/                 # 数据模型模块
│   ├── __init__.py
│   └── delivery_task.py    # 配送任务数据类
├── risk_calculator/        # 风险计算器模块
│   ├── __init__.py
│   ├── base_risk_calculator.py    # 抽象基类
│   ├── temperature_risk.py        # 温度风险计算器
│   ├── operation_risk.py          # 操作风险计算器
│   ├── equipment_risk.py          # 设备风险计算器
│   ├── duration_risk.py           # 时效风险计算器
│   ├── cargo_risk.py              # 货物风险计算器
│   └── comprehensive_risk_calculator.py  # 综合风险计算器
├── risk_monitor/           # 主程序模块
│   ├── __init__.py
│   ├── main.py             # ColdChainRiskMonitor主类
│   └── risk_summarizer.py  # 风险汇总器
├── tests/                  # 测试用例
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_delivery_task.py
│   ├── test_risk_calculators.py
│   ├── test_risk_summarizer.py
│   └── test_comparison_scenarios.py  # 对比场景测试
├── main.py                 # 主命令行入口
├── example_usage.py        # 功能演示示例
└── sample_data.json        # 示例数据文件
```

## JSON 输入格式

支持三种JSON格式：

### 格式1：数组格式（推荐）

```json
[
  {
    "order_id": "ORD001",
    "cargo_type": "疫苗",
    "origin": "北京",
    "destination": "天津",
    "estimated_duration": 120.0,
    "current_duration": 60.0,
    "temp_upper": 8.0,
    "temp_lower": 2.0,
    "recent_temperatures": [5.0, 4.5, 6.0, 3.5, 5.5, 4.0],
    "door_open_count": 2,
    "refrigerator_status": "正常",
    "cargo_value": 200000.0,
    "is_expiring_soon": false
  }
]
```

### 格式2：包含tasks键的对象

```json
{
  "tasks": [
    {
      "order_id": "ORD001",
      "cargo_type": "生鲜肉类",
      ...
    }
  ]
}
```

### 格式3：单个任务对象

```json
{
  "order_id": "ORD001",
  "cargo_type": "高档海鲜",
  ...
}
```

### 字段说明

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| order_id | string | 是 | 订单号，唯一标识 |
| cargo_type | string | 是 | 货物类型，用于敏感度判断 |
| origin | string | 否 | 起点城市 |
| destination | string | 否 | 终点城市 |
| estimated_duration | float | 是 | 预计运输时长（分钟） |
| current_duration | float | 是 | 当前运输时长（分钟） |
| temp_upper | float | 是 | 温度上限（°C） |
| temp_lower | float | 是 | 温度下限（°C） |
| recent_temperatures | array | 否 | 最近温度记录列表（浮点数组） |
| door_open_count | int | 否 | 开门次数，默认0 |
| refrigerator_status | string | 否 | 冷机状态：正常/预警/故障 |
| cargo_value | float | 否 | 货物价值（元），默认0.0 |
| is_expiring_soon | bool | 否 | 是否临期，默认false |

## 货物敏感度配置

不同货物类型有不同的温度敏感度参数，配置在 `config/cargo_sensitivity.py` 中。

### 敏感度等级划分

| 敏感度等级 | 货物类型 | 超温持续时间因子 | 连续超温惩罚因子 | 温度波动容忍因子 |
|-----------|---------|-----------------|-----------------|-----------------|
| 极高 | 疫苗、生物制品、血液制品 | 2.5~3.0 | 2.5~3.0 | 0.3~0.4 |
| 高 | 高档海鲜、冰淇淋 | 2.0~2.2 | 2.0 | 0.5~0.6 |
| 中高 | 生鲜肉类、乳制品、海鲜 | 1.5~1.8 | 1.7~1.8 | 0.7~0.8 |
| 中 | 速冻食品 | 1.3 | 1.5 | 0.9 |
| 中低 | 新鲜水果/蔬菜 | 0.7~0.8 | 1.2 | 1.2~1.3 |
| 低 | 普通水果/蔬菜 | 0.5~0.6 | 1.0 | 1.4~1.5 |

### 敏感度参数说明

- **超温持续时间因子**：超温持续时间对风险的影响倍数。因子越大，风险越高
- **连续超温惩罚因子**：连续超温的额外惩罚倍数
- **温度波动容忍因子**：对温度波动的容忍程度。因子越小，容忍度越低，风险越高

### 查看敏感度配置

```bash
python main.py --sensitivity
```

## 连续超温判断逻辑

### 判断规则

系统会识别连续超温段，并对连续超温进行额外惩罚。

**连续超温定义**：≥3个连续的超温采样点

**超温定义**：温度 > 温度上限 或 温度 < 温度下限

### 风险计算

- **零散超温**：惩罚系数 = 0.5 × 超温比例
- **连续超温**：惩罚系数 = 1.5 × 连续超温比例

**测试验证结果**：同样50%超温比例时：
- 连续超温：风险评分 1.0000（极高风险）
- 零散超温：风险评分 0.3450（中风险）
- 连续超温比零散超温风险高出 **189.9%**

## 开门与温度波动联动逻辑

### 联动规则

开门次数需要与温度波动关联评估：

| 温度波动比例 | 风险提升倍数 | 条件 |
|-------------|-------------|------|
| > 60% | 2.5倍 | 开门次数 > 0 且 波动幅度 > 温度范围 × 0.6 |
| > 40% | 2.0倍 | 开门次数 > 0 且 波动幅度 > 温度范围 × 0.4 |
| > 30% | 1.5倍 | 开门次数 > 0 且 波动幅度 > 温度范围 × 0.3 |

**温度波动比例** = (最高温度 - 最低温度) / (温度上限 - 温度下限)

### 测试验证结果

同样开门5次时：
- 开门+温度波动大：风险评分 0.8750（极高风险）
- 开门+温度稳定：风险评分 0.4200（高风险）
- 波动大比稳定风险高出 **108.3%**

## 风险评估维度

### 1. 温度风险（权重35%）

评估因素：
- 超温持续时间占比
- 连续超温段检测
- 温度波动幅度
- 最大超温偏差
- 货物敏感度调整

### 2. 操作风险（权重15%）

评估因素：
- 开门次数频率（每小时开门次数）
- 开门后温度波动联动
- 温度波动幅度

### 3. 设备风险（权重25%）

评估因素：
- 冷机运行状态：正常/预警/故障

风险等级映射：
- 正常 → 0.0
- 预警 → 0.5
- 故障 → 1.0

### 4. 时效风险（权重15%）

评估因素：
- 运输超时比例

超时风险分级：
- 超时 < 10% → 低风险
- 超时 10%~20% → 中低风险
- 超时 20%~30% → 中风险
- 超时 30%~50% → 高风险
- 超时 > 50% → 极高风险

### 5. 货物风险（权重10%）

评估因素：
- 货物价值等级
- 临期状态

价值风险分级：
- > 10万元 → 高价值（0.8）
- 5~10万元 → 较高价值（0.5）
- 1~5万元 → 中等价值（0.3）
- < 1万元 → 低价值（0.1）

## 风险等级定义

| 风险等级 | 评分范围 | 含义 |
|---------|---------|------|
| 低风险 | 0.0 ~ 0.2 | 风险可控，正常操作 |
| 中风险 | 0.2 ~ 0.4 | 需要关注，建议检查 |
| 高风险 | 0.4 ~ 0.7 | 需要干预，建议整改 |
| 极高风险 | 0.7 ~ 1.0 | 紧急情况，立即处理 |

## 运行命令

### 查看敏感度配置

```bash
python main.py --sensitivity
```

### 生成风险报告（文本格式）

```bash
python main.py --input sample_data.json
```

### 生成风险报告（JSON格式）

```bash
python main.py --input sample_data.json --format json
```

### 保存报告到文件

```bash
python main.py --input sample_data.json --output report.txt
python main.py --input sample_data.json --format json --output report.json
```

### 运行测试

```bash
python -m pytest tests/ -v
```

### 运行功能演示

```bash
python example_usage.py
```

## 验证结果

### 测试结果（共45个测试用例）

```
================================================= test session starts =================================================
platform win32 -- Python 3.13.7, pytest-9.0.3
collected 45 items

tests/test_comparison_scenarios.py::TestCargoSensitivityComparison::test_same_overtemp_different_cargo_types PASSED
tests/test_comparison_scenarios.py::TestContinuousVsScatteredOvertemp::test_continuous_vs_scattered_same_overtemp_ratio PASSED
tests/test_comparison_scenarios.py::TestContinuousVsScatteredOvertemp::test_long_continuous_vs_short_continuous PASSED
tests/test_comparison_scenarios.py::TestDoorOpenWithTemperatureFluctuation::test_door_open_with_fluctuation_vs_stable PASSED
tests/test_comparison_scenarios.py::TestDoorOpenWithTemperatureFluctuation::test_no_door_open_with_fluctuation PASSED
tests/test_comparison_scenarios.py::TestCombinedScenarios::test_vaccine_with_continuous_overtemp PASSED
tests/test_delivery_task.py::TestDeliveryTask::test_valid_task_creation PASSED
tests/test_delivery_task.py::TestDeliveryTask::test_default_values PASSED
tests/test_delivery_task.py::TestDeliveryTask::test_negative_current_duration_raises_error PASSED
tests/test_delivery_task.py::TestDeliveryTask::test_zero_estimated_duration_raises_error PASSED
tests/test_delivery_task.py::TestDeliveryTask::test_invalid_temp_range_raises_error PASSED
tests/test_delivery_task.py::TestDeliveryTask::test_negative_door_open_count_raises_error PASSED
tests/test_delivery_task.py::TestDeliveryTask::test_negative_cargo_value_raises_error PASSED
tests/test_delivery_task.py::TestRiskLevel::test_risk_level_values PASSED
tests/test_delivery_task.py::TestRefrigeratorStatus::test_refrigerator_status_values PASSED
tests/test_risk_calculators.py::TestTemperatureRiskCalculator::test_name_and_weight PASSED
tests/test_risk_calculators.py::TestTemperatureRiskCalculator::test_no_temperature_records PASSED
tests/test_risk_calculators.py::TestTemperatureRiskCalculator::test_normal_temperature PASSED
tests/test_risk_calculators.py::TestTemperatureRiskCalculator::test_overtemperature PASSED
tests/test_risk_calculators.py::TestTemperatureRiskCalculator::test_temperature_fluctuation PASSED
tests/test_risk_calculators.py::TestOperationRiskCalculator::test_name_and_weight PASSED
tests/test_risk_calculators.py::TestOperationRiskCalculator::test_no_door_opens PASSED
tests/test_risk_calculators.py::TestOperationRiskCalculator::test_frequent_door_opens PASSED
tests/test_risk_calculators.py::TestEquipmentRiskCalculator::test_name_and_weight PASSED
tests/test_risk_calculators.py::TestEquipmentRiskCalculator::test_normal_status PASSED
tests/test_risk_calculators.py::TestEquipmentRiskCalculator::test_warning_status PASSED
tests/test_risk_calculators.py::TestEquipmentRiskCalculator::test_fault_status PASSED
tests/test_risk_calculators.py::TestDurationRiskCalculator::test_name_and_weight PASSED
tests/test_risk_calculators.py::TestDurationRiskCalculator::test_on_time PASSED
tests/test_risk_calculators.py::TestDurationRiskCalculator::test_slight_overtime PASSED
tests/test_risk_calculators.py::TestDurationRiskCalculator::test_severe_overtime PASSED
tests/test_risk_calculators.py::TestCargoRiskCalculator::test_name_and_weight PASSED
tests/test_risk_calculators.py::TestCargoRiskCalculator::test_low_value_not_expiring PASSED
tests/test_risk_calculators.py::TestCargoRiskCalculator::test_high_value PASSED
tests/test_risk_calculators.py::TestCargoRiskCalculator::test_expiring_soon PASSED
tests/test_risk_calculators.py::TestComprehensiveRiskCalculator::test_normal_task_low_risk PASSED
tests/test_risk_calculators.py::TestComprehensiveRiskCalculator::test_high_risk_task_with_critical_equipment PASSED
tests/test_risk_calculators.py::TestComprehensiveRiskCalculator::test_dimension_results_count PASSED
tests/test_risk_summarizer.py::TestRiskSummarizer::test_summarize_empty_results_raises_error PASSED
tests/test_risk_summarizer.py::TestRiskSummarizer::test_summarize_single_task PASSED
tests/test_risk_summarizer.py::TestRiskSummarizer::test_summarize_multiple_tasks_with_various_risks PASSED
tests/test_risk_summarizer.py::TestRiskSummarizer::test_risk_distribution PASSED
tests/test_risk_summarizer.py::TestColdChainRiskMonitor::test_assess_single_task PASSED
tests/test_risk_summarizer.py::TestColdChainRiskMonitor::test_assess_multiple_tasks PASSED
tests/test_risk_summarizer.py::TestColdChainRiskMonitor::test_generate_full_report PASSED

================================================= 45 passed in 0.10s =================================================
```

### 功能演示验证结果

**场景1：货物敏感度对比（疫苗 vs 普通蔬菜）**

相同的超温数据（50%超温，包含连续超温段）：
- 疫苗（极高敏感度）：风险评分 **1.0000**，等级 **极高风险**
- 普通蔬菜（低敏感度）：风险评分 **0.5613**，等级 **高风险**
- 疫苗比普通蔬菜风险高出 **78.2%**

**场景2：连续超温 vs 零散超温**

相同的超温比例（50%），不同的分布方式：
- 连续超温（连续5个采样点）：风险评分 **1.0000**，等级 **极高风险**
- 零散超温（交叉分布）：风险评分 **0.3450**，等级 **中风险**
- 连续超温比零散超温风险高出 **189.9%**

**场景3：开门+温度波动 vs 开门+温度稳定**

相同开门次数（5次），不同温度波动：
- 开门+温度波动大：风险评分 **0.8750**，等级 **极高风险**
- 开门+温度稳定：风险评分 **0.4200**，等级 **高风险**
- 波动大比稳定风险高出 **108.3%**

### CLI命令验证结果

```bash
python main.py --input sample_data.json
```

输出示例：
```
================================================================================
冷链配送风险监控报告
================================================================================

【整体风险汇总】
  配送任务总数: 5 个
  整体风险评分: 0.6554
  整体风险等级: 极高风险
  货物总价值: 405,000.00 元
  高风险货物价值: 365,000.00 元

  风险分布:
    - 低风险: 2 个
    - 中风险: 0 个
    - 高风险: 0 个
    - 极高风险: 3 个

  主要风险类型:
    - 操作风险问题（影响 3 个任务，占比 100.0%）
    - 温度风险问题（影响 2 个任务，占比 66.7%）
    - 设备风险问题（影响 2 个任务，占比 66.7%）

【最高风险订单详情】
  订单号: ORD003
  货物类型: 高档海鲜
  货物价值: 120,000.00 元
  风险评分: 0.9650
  风险等级: 极高风险
  ...
```

## 输出报告说明

风险报告包含以下内容：

1. **整体风险汇总**：
   - 配送任务总数
   - 整体风险评分和等级
   - 货物总价值和高风险货物价值
   - 风险分布（各等级任务数量）
   - 主要风险类型（Top 3）

2. **最高风险订单详情**：
   - 订单号、货物类型、货物价值
   - 风险评分和等级
   - 风险解释（各维度详细说明）
   - 建议处置动作

3. **各任务风险详情**：
   - 每个订单的风险等级和评分
   - 风险解释摘要

## 代码使用示例

### 评估单个任务

```python
from models.delivery_task import DeliveryTask, RefrigeratorStatus
from risk_monitor import ColdChainRiskMonitor

task = DeliveryTask(
    order_id="ORD001",
    cargo_type="疫苗",
    origin="北京",
    destination="天津",
    estimated_duration=120.0,
    current_duration=60.0,
    temp_upper=8.0,
    temp_lower=2.0,
    recent_temperatures=[5.0, 4.5, 6.0, 3.5, 5.5, 4.0],
    door_open_count=2,
    refrigerator_status=RefrigeratorStatus.NORMAL,
    cargo_value=200000.0,
    is_expiring_soon=False,
)

monitor = ColdChainRiskMonitor()
result = monitor.assess_single_task(task)

print(f"风险等级: {result.overall_risk_level.value}")
print(f"风险评分: {result.overall_risk_score}")
print(f"建议: {result.suggestions}")
```

### 批量评估并生成报告

```python
from models.delivery_task import DeliveryTask
from risk_monitor import ColdChainRiskMonitor

tasks = [
    DeliveryTask(order_id="ORD001", ...),
    DeliveryTask(order_id="ORD002", ...),
    DeliveryTask(order_id="ORD003", ...),
]

monitor = ColdChainRiskMonitor()
monitor.print_report(tasks)

# 或获取结构化报告
report = monitor.generate_full_report(tasks)
print(report["summary"])
print(report["highest_risk_order"])
```

## 依赖环境

- Python 3.7+
- pytest（测试用，可选）

## 注意事项

1. **温度记录频率**：系统假设温度记录是按时间顺序排列的，连续超温检测依赖于记录的顺序
2. **货物类型匹配**：系统支持模糊匹配，"新冠疫苗"会匹配"疫苗"的敏感度配置
3. **冷机状态**：支持中文（正常/预警/故障）和英文（NORMAL/WARNING/FAULT）两种格式
4. **风险等级提升**：任一维度为极高风险，整体风险等级直接提升为极高风险

## 版本历史

- **v2.0**：新增货物敏感度分级、连续超温检测、开门与温度波动联动、命令行工具
- **v1.0**：基础版本，支持多维度风险评估

---

**验证状态**：所有45个测试用例通过，功能演示验证成功，CLI命令验证成功。
