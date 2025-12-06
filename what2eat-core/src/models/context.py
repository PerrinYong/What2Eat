"""
User Context Data Model

Based on the user context structure from V1-功能-字段与评分模型设计-1.md
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any
from src.models.dish import MealType, SceneType


class FlavorPreference(Enum):
    """口味偏好"""
    HEAVY = "heavy"  # 重口
    LIGHT = "light"  # 清淡
    NONE = "none"    # 无特别要求


class FullnessLevel(Enum):
    """饱腹程度"""
    LIGHT = "light"   # 垫肚子
    NORMAL = "normal" # 正常
    HEAVY = "heavy"   # 吃饱一点


class DecisionMode(Enum):
    """决策模式"""
    COMMON = "common"        # 常吃模式
    HAPPY = "happy"          # 快乐模式
    HEALTH = "health"        # 健康模式
    CONVENIENT = "convenient" # 方便模式
    EXPLORE = "explore"      # 探索模式


class HealthGoal(Enum):
    """健康目标"""
    CUT_FAT = "cut_fat"   # 减脂
    MAINTAIN = "maintain" # 维持
    GAIN = "gain"         # 增重


class TimePressure(Enum):
    """时间压力"""
    VERY_HURRY = "very_hurry"  # 很赶时间
    NORMAL = "normal"          # 还好，不太赶


class ExploreRiskPreference(Enum):
    """探索风险偏好"""
    SAFE = "safe"              # 安全一点
    BALANCED = "balanced"      # 折中
    ADVENTUROUS = "adventurous" # 敢尝新


@dataclass
class DimensionPreference:
    """
    用户在某个维度上的偏好：
    - is_hard: 是否硬性约束
    - value: 如果是硬性，一般 0/1；如果是软性，[-3,3] 或其它约定
    """
    is_hard: bool = False
    value: float = 0.0


@dataclass
class UserTaboos:
    """用户禁忌"""
    no_spicy: bool = False       # 不吃辣
    no_too_spicy: bool = False   # 别太辣
    no_too_greasy: bool = False  # 别太油腻
    no_too_salty: bool = False   # 别太咸
    no_coriander: bool = False   # 不吃香菜
    no_beef: bool = False        # 不吃牛肉
    no_lamb: bool = False        # 不吃羊肉
    no_seafood: bool = False     # 不吃海鲜
    no_offal: bool = False       # 不吃内脏


@dataclass
class UserContext:
    """用户决策上下文"""
    meal_type: MealType = MealType.LUNCH  # 餐别
    place: SceneType = SceneType.TAKEAWAY  # 用餐场所
    fullness_level: FullnessLevel = FullnessLevel.NORMAL  # 饱腹程度
    flavor_preference: FlavorPreference = FlavorPreference.NONE  # 口味偏好
    taboos: UserTaboos = None  # 禁忌
    mode: DecisionMode = DecisionMode.HAPPY  # 决策模式
    health_goal: HealthGoal = HealthGoal.MAINTAIN  # 健康目标（仅健康模式用）
    time_pressure: TimePressure = TimePressure.NORMAL  # 时间压力（可选）
    explore_risk_preference: ExploreRiskPreference = ExploreRiskPreference.BALANCED  # 探索风险偏好
    
    # ✅ 新增：维度偏好表
    dimensions: Dict[str, DimensionPreference] = field(default_factory=dict)
    
    # 扩展字段（如果需要）
    extra: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if self.taboos is None:
            self.taboos = UserTaboos()
    
    def to_dict(self):
        """转换为字典格式"""
        def enum_to_str(value):
            if isinstance(value, Enum):
                return value.value
            return value
        
        result = {}
        # 原有字段序列化
        result["meal_type"] = self.meal_type.value
        result["place"] = self.place.value
        result["fullness_level"] = self.fullness_level.value
        result["flavor_preference"] = self.flavor_preference.value
        result["mode"] = self.mode.value
        result["health_goal"] = self.health_goal.value
        result["time_pressure"] = self.time_pressure.value
        result["explore_risk_preference"] = self.explore_risk_preference.value
        result["taboos"] = {
            k: getattr(self.taboos, k)
            for k in self.taboos.__dataclass_fields__.keys()
        }
        # 维度偏好
        result["dimensions"] = {
            name: {
                "is_hard": pref.is_hard,
                "value": pref.value,
            }
            for name, pref in self.dimensions.items()
        }
        # extra 直接摊平或者作为子字典都行，这里简单放进去
        result["extra"] = self.extra
        return result
    
    @classmethod
    def from_dict(cls, data: dict):
        """从字典创建UserContext对象"""
        taboos_data = data.get('taboos', {})
        taboos = UserTaboos(**taboos_data)

        # ✅ 解析维度偏好
        dimensions_data = data.get("dimensions", {}) or {}
        dimensions: Dict[str, DimensionPreference] = {}
        for name, v in dimensions_data.items():
            if isinstance(v, dict):
                dimensions[name] = DimensionPreference(
                    is_hard=v.get("is_hard", v.get("hard", False)),
                    value=v.get("value", 0.0)
                )

        extra = data.get("extra", {}) or {}
        
        return cls(
            meal_type=MealType(data.get('meal_type', 'lunch')),
            place=SceneType(data.get('place', 'takeaway')),
            fullness_level=FullnessLevel(data.get('fullness_level', 'normal')),
            flavor_preference=FlavorPreference(data.get('flavor_preference', 'none')),
            taboos=taboos,
            mode=DecisionMode(data.get('mode', 'happy')),
            health_goal=HealthGoal(data.get('health_goal', 'maintain')),
            time_pressure=TimePressure(data.get('time_pressure', 'normal')),
            explore_risk_preference=ExploreRiskPreference(data.get('explore_risk_preference', 'balanced')),
            dimensions=dimensions,
            extra=extra,
        )