from dataclasses import dataclass, field
from typing import List
from enum import Enum


class RiskLevel(Enum):
    LOW = "低风险"
    MEDIUM = "中风险"
    HIGH = "高风险"
    CRITICAL = "极高风险"


class RefrigeratorStatus(Enum):
    NORMAL = "正常"
    WARNING = "预警"
    FAULT = "故障"


@dataclass
class DeliveryTask:
    order_id: str
    cargo_type: str
    origin: str
    destination: str
    estimated_duration: float
    current_duration: float
    temp_upper: float
    temp_lower: float
    recent_temperatures: List[float] = field(default_factory=list)
    door_open_count: int = 0
    refrigerator_status: RefrigeratorStatus = RefrigeratorStatus.NORMAL
    cargo_value: float = 0.0
    is_expiring_soon: bool = False

    def __post_init__(self):
        if self.current_duration < 0:
            raise ValueError("当前运输时长不能为负数")
        if self.estimated_duration <= 0:
            raise ValueError("预计运输时长必须大于0")
        if self.temp_upper <= self.temp_lower:
            raise ValueError("温度上限必须大于温度下限")
        if self.door_open_count < 0:
            raise ValueError("开门次数不能为负数")
        if self.cargo_value < 0:
            raise ValueError("货物价值不能为负数")
