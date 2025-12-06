"""
Generic Dimension Scorer

A universal scorer that handles all soft dimension preferences using unified algorithms.
This replaces mode-specific scoring with a generic framework.
"""

from typing import Dict, Tuple
from src.decision.scorers import BaseScorer
from src.decision.dimensions import DIMENSIONS, DimensionDef
from src.decision.utils import get_nested_attr, clamp
from src.models import Dish, UserContext
from src.models.context import DimensionPreference
from src.utils import debug


class GenericDimensionScorer(BaseScorer):
    """
    通用维度评分器:
    - 使用 context.dimensions 中的所有软性维度
    - 对每个维度使用同一套公式：
        - score_type == "target_match": 理想值匹配型
        - score_type == "monotonic": 单调型（越大越好/越小越好）
    - 最终输出 0-100 分数，50 为中性点
    """

    def __init__(self, mode: str = "generic"):
        # mode 可以用于内部根据模式做不同权重策略
        self.mode = mode

    def score(self, dish: Dish, context: UserContext) -> float:
        """
        计算菜品的总体维度得分
        
        Args:
            dish: 菜品对象
            context: 用户上下文
            
        Returns:
            0-100 的得分，50 为中性
        """
        debug(f"GenericDimensionScorer 开始为菜品 '{dish.name}' 评分")
        
        # 只看软性维度
        soft_prefs: Dict[str, DimensionPreference] = {
            name: pref
            for name, pref in context.dimensions.items()
            if not pref.is_hard
        }
        
        if not soft_prefs:
            # 如果没有任何软性维度，返回中性分数
            debug("没有软性维度偏好，返回中性分数 50")
            return 50.0

        total_weighted_score = 0.0
        total_weight = 0.0

        debug(f"处理 {len(soft_prefs)} 个软性维度")
        for name, pref in soft_prefs.items():
            dim_def = DIMENSIONS.get(name)
            if not dim_def:
                debug(f"未找到维度定义: {name}，跳过")
                continue
            
            dim_score, weight = self._score_one_dimension(dim_def, pref, dish, context)
            debug(f"维度 '{name}': 得分={dim_score:.2f}, 权重={weight:.2f}")
            
            total_weighted_score += dim_score * weight
            total_weight += weight
        
        if total_weight <= 0:
            debug("总权重为 0，返回中性分数 50")
            return 50.0
        
        final_score = total_weighted_score / total_weight
        final_score = clamp(final_score, 0.0, 100.0)
        
        debug(f"菜品 '{dish.name}' 最终维度得分: {final_score:.2f}")
        return final_score

    def _score_one_dimension(self, dim_def: DimensionDef,
                           pref: DimensionPreference,
                           dish: Dish, context: UserContext) -> Tuple[float, float]:
        """
        计算单个维度的得分和权重
        
        Args:
            dim_def: 维度定义
            pref: 用户偏好
            dish: 菜品对象
            context: 用户上下文
            
        Returns:
            (得分, 权重) 元组
        """
        # 从菜品中获取维度值
        dish_value = get_nested_attr(dish, dim_def.dish_field, None)
        if dish_value is None:
            debug(f"菜品缺少维度 '{dim_def.name}' 的数据")
            return 50.0, 0.0  # 无此维度数据，不参与计算

        # 计算偏好强度和权重
        strength = abs(pref.value)
        if strength < 0.1:
            # 偏好很弱，权重很小
            debug(f"维度 '{dim_def.name}' 偏好强度很弱 ({strength:.2f})，权重很小")
            return 50.0, 0.1

        # 根据维度类型计算得分
        if dim_def.score_type == "target_match":
            score = self._score_target_match(dim_def, pref, dish_value)
        else:  # monotonic
            score = self._score_monotonic(dim_def, pref, dish_value)

        # 权重根据偏好强度计算：strength 越大权重越大
        weight = 1.0 + strength  # 范围约为 1.0 - 4.0
        
        # 可以根据模式调整权重策略
        weight = self._adjust_weight_by_mode(dim_def, weight)

        return score, weight

    def _score_target_match(self, dim_def: DimensionDef,
                           pref: DimensionPreference,
                           dish_value: float) -> float:
        """
        目标匹配型评分：有理想值，越接近越好
        
        适用于：辣度、甜度、咸度等有"理想值"的维度
        """
        v_min, v_max = dim_def.value_range
        if v_max == v_min:
            return 50.0

        # 将偏好值 [-3,3] 映射到维度范围 [v_min, v_max] 作为理想值
        # pref.value = -3 对应 v_min，pref.value = 3 对应 v_max
        norm = (pref.value + 3.0) / 6.0  # [-3,3] → [0,1]
        norm = clamp(norm, 0.0, 1.0)
        target_value = v_min + norm * (v_max - v_min)

        # 计算距离：菜品值与理想值的接近程度
        distance_norm = abs(dish_value - target_value) / (v_max - v_min)
        distance_norm = clamp(distance_norm, 0.0, 1.0)
        
        # 接近度：距离越小，接近度越高
        closeness = 1.0 - distance_norm

        # 根据偏好强度调整敏感度：偏好越强，对偏离的惩罚越大
        sharpness = 1.0 + abs(pref.value) * 0.5  # 1.0 - 2.5
        score = (closeness ** sharpness) * 100.0

        debug(f"目标匹配评分: 菜品值={dish_value:.2f}, 理想值={target_value:.2f}, "
              f"接近度={closeness:.2f}, 敏感度={sharpness:.2f}, 得分={score:.2f}")
        
        return clamp(score, 0.0, 100.0)

    def _score_monotonic(self, dim_def: DimensionDef,
                        pref: DimensionPreference,
                        dish_value: float) -> float:
        """
        单调型评分：越大越好或越小越好
        
        适用于：油腻程度（越小越好）、蛋白质（越大越好）等
        """
        v_min, v_max = dim_def.value_range
        if v_max == v_min:
            return 50.0

        # 归一化到 [0,1]
        norm = (dish_value - v_min) / (v_max - v_min)
        norm = clamp(norm, 0.0, 1.0)

        # 根据维度定义的方向调整
        if dim_def.direction < 0:
            # 越小越好，翻转归一化值
            norm = 1.0 - norm

        # 根据用户偏好的符号调整方向
        if pref.value < 0:
            # 负偏好表示"偏向相反方向"
            norm = 1.0 - norm

        # 转换为 0-100 分数
        score = norm * 100.0

        debug(f"单调评分: 菜品值={dish_value:.2f}, 归一化={norm:.2f}, "
              f"方向={dim_def.direction}, 偏好={pref.value:.2f}, 得分={score:.2f}")
        
        return clamp(score, 0.0, 100.0)

    def _adjust_weight_by_mode(self, dim_def: DimensionDef, base_weight: float) -> float:
        """
        根据当前决策模式调整维度权重
        
        不同模式可能对某些维度更加重视
        """
        # 基础实现：保持原权重
        # 子类或模式包装器可以重写这个方法
        return base_weight