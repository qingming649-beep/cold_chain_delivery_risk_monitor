from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class CargoSensitivityConfig:
    sensitivity_level: str
    overtemp_duration_factor: float
    continuous_overtemp_penalty: float
    fluctuation_tolerance_factor: float
    single_overtemp_tolerance_minutes: float
    max_allowed_continuous_overtemp_minutes: float
    description: str


DEFAULT_SENSITIVITY_CONFIG = CargoSensitivityConfig(
    sensitivity_level="中等",
    overtemp_duration_factor=1.0,
    continuous_overtemp_penalty=1.5,
    fluctuation_tolerance_factor=1.0,
    single_overtemp_tolerance_minutes=5.0,
    max_allowed_continuous_overtemp_minutes=15.0,
    description="普通货物的默认敏感度配置",
)


CARGO_SENSITIVITY_CONFIGS: Dict[str, CargoSensitivityConfig] = {
    "疫苗": CargoSensitivityConfig(
        sensitivity_level="极高",
        overtemp_duration_factor=3.0,
        continuous_overtemp_penalty=3.0,
        fluctuation_tolerance_factor=0.3,
        single_overtemp_tolerance_minutes=2.0,
        max_allowed_continuous_overtemp_minutes=5.0,
        description="疫苗对温度变化极其敏感，任何超温都可能导致失效",
    ),
    "生物制品": CargoSensitivityConfig(
        sensitivity_level="极高",
        overtemp_duration_factor=2.5,
        continuous_overtemp_penalty=2.5,
        fluctuation_tolerance_factor=0.4,
        single_overtemp_tolerance_minutes=2.0,
        max_allowed_continuous_overtemp_minutes=8.0,
        description="生物制品如血清、抗体等对温度敏感",
    ),
    "血液制品": CargoSensitivityConfig(
        sensitivity_level="极高",
        overtemp_duration_factor=2.8,
        continuous_overtemp_penalty=2.8,
        fluctuation_tolerance_factor=0.35,
        single_overtemp_tolerance_minutes=2.0,
        max_allowed_continuous_overtemp_minutes=6.0,
        description="血液制品如红细胞、血小板等对温度极其敏感",
    ),
    "高档海鲜": CargoSensitivityConfig(
        sensitivity_level="高",
        overtemp_duration_factor=2.0,
        continuous_overtemp_penalty=2.0,
        fluctuation_tolerance_factor=0.6,
        single_overtemp_tolerance_minutes=3.0,
        max_allowed_continuous_overtemp_minutes=10.0,
        description="高档海鲜如三文鱼、龙虾等对温度敏感，品质易受影响",
    ),
    "冰淇淋": CargoSensitivityConfig(
        sensitivity_level="高",
        overtemp_duration_factor=2.2,
        continuous_overtemp_penalty=2.0,
        fluctuation_tolerance_factor=0.5,
        single_overtemp_tolerance_minutes=3.0,
        max_allowed_continuous_overtemp_minutes=8.0,
        description="冰淇淋融化后再冷冻会严重影响品质和口感",
    ),
    "生鲜肉类": CargoSensitivityConfig(
        sensitivity_level="中高",
        overtemp_duration_factor=1.5,
        continuous_overtemp_penalty=1.8,
        fluctuation_tolerance_factor=0.8,
        single_overtemp_tolerance_minutes=5.0,
        max_allowed_continuous_overtemp_minutes=15.0,
        description="生鲜肉类对温度敏感，超温会加速细菌繁殖",
    ),
    "乳制品": CargoSensitivityConfig(
        sensitivity_level="中高",
        overtemp_duration_factor=1.6,
        continuous_overtemp_penalty=1.7,
        fluctuation_tolerance_factor=0.75,
        single_overtemp_tolerance_minutes=5.0,
        max_allowed_continuous_overtemp_minutes=12.0,
        description="乳制品如牛奶、酸奶等对温度敏感，超温会缩短保质期",
    ),
    "海鲜": CargoSensitivityConfig(
        sensitivity_level="中高",
        overtemp_duration_factor=1.8,
        continuous_overtemp_penalty=1.8,
        fluctuation_tolerance_factor=0.7,
        single_overtemp_tolerance_minutes=4.0,
        max_allowed_continuous_overtemp_minutes=12.0,
        description="普通海鲜对温度敏感，品质易受影响",
    ),
    "速冻食品": CargoSensitivityConfig(
        sensitivity_level="中",
        overtemp_duration_factor=1.3,
        continuous_overtemp_penalty=1.5,
        fluctuation_tolerance_factor=0.9,
        single_overtemp_tolerance_minutes=8.0,
        max_allowed_continuous_overtemp_minutes=20.0,
        description="速冻食品有一定的温度波动容忍度，但长时间超温会影响品质",
    ),
    "新鲜水果": CargoSensitivityConfig(
        sensitivity_level="中低",
        overtemp_duration_factor=0.8,
        continuous_overtemp_penalty=1.2,
        fluctuation_tolerance_factor=1.2,
        single_overtemp_tolerance_minutes=15.0,
        max_allowed_continuous_overtemp_minutes=30.0,
        description="新鲜水果对短暂温度波动有较高容忍度，主要关注持续超温",
    ),
    "新鲜蔬菜": CargoSensitivityConfig(
        sensitivity_level="中低",
        overtemp_duration_factor=0.7,
        continuous_overtemp_penalty=1.2,
        fluctuation_tolerance_factor=1.3,
        single_overtemp_tolerance_minutes=15.0,
        max_allowed_continuous_overtemp_minutes=30.0,
        description="新鲜蔬菜对短暂温度波动有较高容忍度，主要关注持续超温",
    ),
    "普通蔬菜": CargoSensitivityConfig(
        sensitivity_level="低",
        overtemp_duration_factor=0.5,
        continuous_overtemp_penalty=1.0,
        fluctuation_tolerance_factor=1.5,
        single_overtemp_tolerance_minutes=20.0,
        max_allowed_continuous_overtemp_minutes=45.0,
        description="普通蔬菜对温度波动容忍度较高，短暂超温影响较小",
    ),
    "普通水果": CargoSensitivityConfig(
        sensitivity_level="低",
        overtemp_duration_factor=0.6,
        continuous_overtemp_penalty=1.0,
        fluctuation_tolerance_factor=1.4,
        single_overtemp_tolerance_minutes=20.0,
        max_allowed_continuous_overtemp_minutes=40.0,
        description="普通水果对温度波动容忍度较高",
    ),
}


def get_cargo_sensitivity_config(cargo_type: str) -> CargoSensitivityConfig:
    for key in CARGO_SENSITIVITY_CONFIGS:
        if key in cargo_type or cargo_type in key:
            return CARGO_SENSITIVITY_CONFIGS[key]
    
    return DEFAULT_SENSITIVITY_CONFIG


def get_all_sensitivity_levels() -> Dict[str, str]:
    return {
        cargo_type: config.sensitivity_level
        for cargo_type, config in CARGO_SENSITIVITY_CONFIGS.items()
    }
