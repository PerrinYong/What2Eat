"""
Dimension-Based Scoring System

Generic framework for scoring dishes based on dimensional preferences.
This provides a unified approach to handle user preferences across different dimensions.
"""

from typing import Dict, Tuple
from src.decision.scoring import BaseScorer, clamp
from src.decision.dimensions import DIMENSIONS, DimensionDef
from src.decision.utils import get_nested_attr
from src.models import Dish, UserContext
from src.models.context import DimensionPreference
from src.utils import debug


class DimensionScorer(BaseScorer):
    """
    通用维度评分器 - 基于维度偏好进行评分
    
    实现决策机制 v2 的通用评分算法：
    1. 硬性维度过滤（Hard Constraints）
    2. 软性维度评分（Soft Dimension Scoring）
    3. 基于偏好强度的加权平均
    """

    def __init__(self, mode_name: str = "dimension"):
        self.mode_name = mode_name

    def score(self, dish: Dish, context: UserContext) -> float:
        """基于维度偏好计算综合评分"""
        if not context.dimensions:
            debug(f"{self.mode_name}模式: 没有维度偏好配置，返回中性分数")
            return 50.0  # 中性分数
        
        # 步骤1: 硬性维度过滤
        if not self._check_hard_constraints(dish, context):
            debug(f"{self.mode_name}模式: 违反硬性约束，直接排除")
            return float('-inf')
        
        # 步骤2: 软性维度评分
        soft_prefs = {
            name: pref 
            for name, pref in context.dimensions.items() 
            if not pref.is_hard
        }
        
        if not soft_prefs:
            debug(f"{self.mode_name}模式: 没有软性维度偏好，返回中性分数")
            return 50.0
        
        # 步骤3: 加权平均计算
        return self._calculate_weighted_score(dish, soft_prefs)
    
    def _check_hard_constraints(self, dish: Dish, context: UserContext) -> bool:
        """检查硬性维度约束"""
        for dim_name, pref in context.dimensions.items():
            if not pref.is_hard:
                continue
                
            if dim_name not in DIMENSIONS:
                debug(f"未知硬性维度: {dim_name}，跳过")
                continue
            
            dim_def = DIMENSIONS[dim_name]
            dish_value = get_nested_attr(dish, dim_def.dish_field, None)
            
            if dish_value is None:
                debug(f"菜品缺少硬性维度字段: {dim_def.dish_field}")
                continue
            
            # 硬性约束判断
            if not self._hard_constraint_check(dim_def, pref, dish_value):
                debug(f"硬性约束失败: {dim_name}={dish_value}, 要求={pref.value}")
                return False
        
        return True
    
    def _calculate_weighted_score(self, dish: Dish, soft_prefs: Dict[str, DimensionPreference]) -> float:
        """计算加权平均分数"""
        total_weighted_score = 0.0
        total_weight = 0.0
        
        for dim_name, pref in soft_prefs.items():
            if dim_name not in DIMENSIONS:
                debug(f"未知维度: {dim_name}，跳过")
                continue
                
            dim_def = DIMENSIONS[dim_name]
            dim_score = self._score_single_dimension(dim_def, pref, dish)
            
            if dim_score is not None:
                # 计算权重：w_i = 1 + |strength_i|
                weight = 1.0 + abs(pref.value)
                
                total_weighted_score += weight * dim_score
                total_weight += weight
                
                debug(f"维度 {dim_name}: {dim_score:.1f} (偏好值: {pref.value}, 权重: {weight:.1f})")
        
        if total_weight == 0.0:
            debug(f"{self.mode_name}模式: 没有有效的维度评分")
            return 50.0
        
        # 加权平均
        final_score = total_weighted_score / total_weight
        debug(f"{self.mode_name}模式最终评分: {final_score:.1f} (总权重: {total_weight:.1f})")
        
        return clamp(final_score, 0.0, 100.0)
    
    def _hard_constraint_check(self, dim_def: DimensionDef, pref: DimensionPreference, dish_value: float) -> bool:
        """硬性约束检查"""
        if pref.value <= 0:
            return True  # 没有硬约束
        
        v_min, v_max = dim_def.value_range
        mid = (v_min + v_max) / 2.0
        
        if dim_def.score_type == "monotonic":
            if dim_def.direction == 1:  # 越大越好
                return dish_value >= mid
            else:  # 越小越好
                return dish_value <= mid
        elif dim_def.score_type == "target_match":
            # 特殊处理，例如辣度的硬性约束
            if dim_def.name == "spicy":
                if pref.value == 0:
                    return dish_value == 0  # 一点辣都不行
                elif pref.value == 1:
                    return dish_value <= 1  # 最多微辣
                else:
                    return True  # 其他值不作为硬约束
            else:
                # 其他target_match维度暂不设硬约束
                return True
        
        return True

    def _score_single_dimension(self, dim_def: DimensionDef, 
                               pref: DimensionPreference, dish: Dish) -> float:
        """计算单个维度的评分"""
        # 获取菜品在该维度上的值
        dish_value = get_nested_attr(dish, dim_def.dish_field, None)
        if dish_value is None:
            debug(f"菜品缺少维度字段: {dim_def.dish_field}")
            return None
        
        # 归一化菜品值到 0-1
        v_min, v_max = dim_def.value_range
        if v_max <= v_min:
            debug(f"维度 {dim_def.name} 的范围配置错误: {dim_def.value_range}")
            return None
            
        normalized_dish_value = (dish_value - v_min) / (v_max - v_min)
        normalized_dish_value = max(0.0, min(1.0, normalized_dish_value))
        
        # 根据评分类型计算分数
        if dim_def.score_type == "target_match":
            return self._score_target_match(normalized_dish_value, pref.value, v_min, v_max)
        elif dim_def.score_type == "monotonic":
            return self._score_monotonic(normalized_dish_value, pref.value, dim_def.direction)
        else:
            debug(f"未知的评分类型: {dim_def.score_type}")
            return None

    def _score_target_match(self, normalized_dish_value: float, 
                           user_pref_value: float, v_min: float, v_max: float) -> float:
        """目标匹配型评分 - 越接近理想值越好（新版算法）"""
        p = user_pref_value  # [-3, 3]
        
        # 步骤1: 将偏好值映射为目标值
        norm_p = (p + 3.0) / 6.0  # 映射到 [0, 1]
        norm_p = max(0.0, min(1.0, norm_p))
        target_value = norm_p  # 目标值（归一化后的）
        
        # 步骤2: 计算归一化距离
        distance = abs(normalized_dish_value - target_value)
        
        # 步骤3: 计算接近度
        closeness = 1.0 - distance
        
        # 步骤4: 根据偏好强度调整敏感度
        sharpness = 1.0 + 0.5 * abs(p)
        score = 100.0 * (closeness ** sharpness)
        
        return max(0.0, min(100.0, score))

    def _score_monotonic(self, normalized_dish_value: float, 
                        user_pref_strength: float, direction: int) -> float:
        """单调型评分 - 根据方向和强度评分（新版算法）"""
        p = user_pref_strength  # [-3, 3]
        
        # 步骤1: 归一化菜品值 n ∈ [0,1] (已完成)
        n = normalized_dish_value
        
        # 步骤2: 根据维度定义的方向调整
        if direction == -1:  # 越小越好
            n = 1.0 - n
        
        # 步骤3: 用户偏好方向修正
        if p < 0:  # 用户偏向低值
            n = 1.0 - n
        
        # 步骤4: 计算得分
        score = 100.0 * n
        
        return max(0.0, min(100.0, score))