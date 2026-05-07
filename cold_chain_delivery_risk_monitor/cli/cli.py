import argparse
import json
import sys
from pathlib import Path
from typing import List, Dict, Any

project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from models.delivery_task import DeliveryTask, RefrigeratorStatus
from risk_monitor import ColdChainRiskMonitor
from risk_calculator import RiskAssessmentResult
from risk_monitor.risk_summarizer import RiskSummary


def parse_refrigerator_status(status_str: str) -> RefrigeratorStatus:
    status_map = {
        "正常": RefrigeratorStatus.NORMAL,
        "NORMAL": RefrigeratorStatus.NORMAL,
        "normal": RefrigeratorStatus.NORMAL,
        "预警": RefrigeratorStatus.WARNING,
        "WARNING": RefrigeratorStatus.WARNING,
        "warning": RefrigeratorStatus.WARNING,
        "故障": RefrigeratorStatus.FAULT,
        "FAULT": RefrigeratorStatus.FAULT,
        "fault": RefrigeratorStatus.FAULT,
    }
    return status_map.get(status_str, RefrigeratorStatus.NORMAL)


def parse_task_from_dict(task_dict: Dict[str, Any]) -> DeliveryTask:
    return DeliveryTask(
        order_id=task_dict.get("order_id", ""),
        cargo_type=task_dict.get("cargo_type", "普通货物"),
        origin=task_dict.get("origin", ""),
        destination=task_dict.get("destination", ""),
        estimated_duration=float(task_dict.get("estimated_duration", 60.0)),
        current_duration=float(task_dict.get("current_duration", 0.0)),
        temp_upper=float(task_dict.get("temp_upper", 10.0)),
        temp_lower=float(task_dict.get("temp_lower", 0.0)),
        recent_temperatures=task_dict.get("recent_temperatures", []),
        door_open_count=int(task_dict.get("door_open_count", 0)),
        refrigerator_status=parse_refrigerator_status(task_dict.get("refrigerator_status", "正常")),
        cargo_value=float(task_dict.get("cargo_value", 0.0)),
        is_expiring_soon=bool(task_dict.get("is_expiring_soon", False)),
    )


def load_tasks_from_json(file_path: str) -> List[DeliveryTask]:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")
    
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    if isinstance(data, list):
        return [parse_task_from_dict(item) for item in data]
    elif isinstance(data, dict):
        if "tasks" in data:
            return [parse_task_from_dict(item) for item in data["tasks"]]
        else:
            return [parse_task_from_dict(data)]
    else:
        raise ValueError(f"无法解析的JSON格式: {type(data)}")


def format_output(result: Dict[str, Any], output_format: str = "text") -> str:
    if output_format == "json":
        return json.dumps(result, ensure_ascii=False, indent=2)
    elif output_format == "text":
        lines = []
        summary = result.get("summary", {})
        individual_reports = result.get("individual_reports", [])
        highest_risk = result.get("highest_risk_order", {})

        lines.append("=" * 80)
        lines.append("冷链配送风险监控报告")
        lines.append("=" * 80)
        lines.append("")

        lines.append("【整体风险汇总】")
        lines.append(f"  配送任务总数: {summary.get('total_tasks', 0)} 个")
        lines.append(f"  整体风险评分: {summary.get('overall_risk_score', 0):.4f}")
        lines.append(f"  整体风险等级: {summary.get('overall_risk_level', '未知')}")
        lines.append(f"  货物总价值: {summary.get('total_cargo_value', 0):,.2f} 元")
        lines.append(f"  高风险货物价值: {summary.get('high_risk_cargo_value', 0):,.2f} 元")
        lines.append("")

        lines.append("  风险分布:")
        for level, count in summary.get("risk_distribution", {}).items():
            lines.append(f"    - {level}: {count} 个")
        lines.append("")

        lines.append("  主要风险类型:")
        for risk in summary.get("key_risks", []):
            lines.append(f"    - {risk}")
        lines.append("")

        if highest_risk:
            lines.append("【最高风险订单详情】")
            lines.append(f"  订单号: {highest_risk.get('order_id', '')}")
            lines.append(f"  货物类型: {highest_risk.get('cargo_type', '')}")
            lines.append(f"  货物价值: {highest_risk.get('cargo_value', 0):,.2f} 元")
            lines.append(f"  风险评分: {highest_risk.get('overall_risk_score', 0):.4f}")
            lines.append(f"  风险等级: {highest_risk.get('overall_risk_level', '未知')}")
            lines.append(f"  风险解释: {highest_risk.get('risk_explanation', '')}")
            lines.append("")

            lines.append("  建议处置动作:")
            for suggestion in highest_risk.get("suggestions", []):
                lines.append(f"    - {suggestion}")
            lines.append("")

        lines.append("【各任务风险详情】")
        for report in individual_reports:
            lines.append(f"\n  订单: {report.get('order_id', '')} | 等级: {report.get('overall_risk_level', '')} | 评分: {report.get('overall_risk_score', 0):.4f}")
            lines.append(f"    解释: {report.get('risk_explanation', '')}")

        lines.append("")
        lines.append("=" * 80)
        lines.append("报告结束")
        lines.append("=" * 80)

        return "\n".join(lines)
    else:
        return json.dumps(result, ensure_ascii=False, indent=2)


def run_cli():
    parser = argparse.ArgumentParser(
        description="冷链配送风险监控工具 - 分析配送任务风险并生成报告",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  python cli.py --input tasks.json
  python cli.py --input tasks.json --format json
  python cli.py --input tasks.json --output report.txt
  python cli.py --input tasks.json --format json --output report.json

输入JSON格式示例:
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
    "recent_temperatures": [5.0, 4.5, 6.0, 3.5],
    "door_open_count": 2,
    "refrigerator_status": "正常",
    "cargo_value": 200000.0,
    "is_expiring_soon": false
  }
]
        """
    )

    parser.add_argument(
        "--input", "-i",
        type=str,
        required=False,
        help="输入JSON文件路径，包含配送任务数据"
    )

    parser.add_argument(
        "--format", "-f",
        type=str,
        choices=["text", "json"],
        default="text",
        help="输出格式: text（默认）或 json"
    )

    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="输出文件路径（可选，默认输出到控制台）"
    )

    parser.add_argument(
        "--sensitivity", "-s",
        action="store_true",
        help="显示货物敏感度配置信息"
    )

    args = parser.parse_args()

    if args.sensitivity:
        from config.cargo_sensitivity import get_all_sensitivity_levels, CARGO_SENSITIVITY_CONFIGS
        print("【货物敏感度配置】")
        for cargo_type, config in CARGO_SENSITIVITY_CONFIGS.items():
            print(f"\n  {cargo_type}:")
            print(f"    敏感度等级: {config.sensitivity_level}")
            print(f"    超温持续时间因子: {config.overtemp_duration_factor}")
            print(f"    连续超温惩罚因子: {config.continuous_overtemp_penalty}")
            print(f"    温度波动容忍因子: {config.fluctuation_tolerance_factor}")
            print(f"    单次超温容忍时间: {config.single_overtemp_tolerance_minutes} 分钟")
            print(f"    最大允许连续超温时间: {config.max_allowed_continuous_overtemp_minutes} 分钟")
            print(f"    描述: {config.description}")
        return

    if not args.input:
        parser.print_help()
        print("\n错误: 请提供 --input 参数指定输入JSON文件路径，或使用 --sensitivity 查看敏感度配置")
        sys.exit(1)

    try:
        tasks = load_tasks_from_json(args.input)
    except FileNotFoundError as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"错误: JSON格式解析失败 - {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"错误: 加载数据时发生异常 - {e}", file=sys.stderr)
        sys.exit(1)

    if not tasks:
        print("警告: 未找到有效的配送任务数据", file=sys.stderr)
        sys.exit(0)

    monitor = ColdChainRiskMonitor()
    report = monitor.generate_full_report(tasks)

    output_content = format_output(report, args.format)

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output_content)
            print(f"报告已保存到: {args.output}")
        except Exception as e:
            print(f"错误: 写入输出文件时发生异常 - {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output_content)


if __name__ == "__main__":
    run_cli()
