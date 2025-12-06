"""
Dimension Definition Module

Defines the mapping between user preference dimensions and dish attributes,
along with the configuration for generic scoring algorithms.
"""

from dataclasses import dataclass
from typing import Dict, Tuple, Literal

ScoreType = Literal["target_match", "monotonic"]


@dataclass
class DimensionDef:
    """
    维度定义：
    - name: 维度名称（和 context.dimensions 的 key 对应）
    - dish_field: 从 Dish 上取数值的路径
    - value_range: 菜品维度的数值范围，用于归一化
    - score_type: 使用哪种通用计算方法：
        - "target_match": 有理想目标值，越接近越好
        - "monotonic"  : 越大越好或越小越好，看 direction
    - direction: 对应 monotonic, 1 表示越大越好，-1 表示越小越好
    """
    name: str
    dish_field: str
    value_range: Tuple[float, float]
    score_type: ScoreType
    direction: int = 1  # only for monotonic


# 维度定义表
DIMENSIONS: Dict[str, DimensionDef] = {
    
    # 辣度维度：0~5，使用 target_match
    "spicy": DimensionDef(
        name="spicy",
        dish_field="taste.spicy",
        value_range=(0.0, 5.0),
        score_type="target_match",
    ),

    # 甜度维度：0~5，使用 target_match
    "sweet": DimensionDef(
        name="sweet",
        dish_field="taste.sweet",
        value_range=(0.0, 5.0),
        score_type="target_match",
    ),

    # 酸味维度：0~5，使用 target_match
    "sour": DimensionDef(
        name="sour",
        dish_field="taste.sour",
        value_range=(0.0, 5.0),
        score_type="target_match",
    ),

    # 咸味维度：0~5，使用 target_match
    "salty": DimensionDef(
        name="salty",
        dish_field="taste.salty",
        value_range=(0.0, 5.0),
        score_type="target_match",
    ),

    # 油腻程度：越低越好，monotonic + direction=-1
    "oil": DimensionDef(
        name="oil",
        dish_field="nutrition.oil_level",
        value_range=(1.0, 5.0),
        score_type="monotonic",
        direction=-1,
    ),

    # 蛋白含量：越高越好
    "protein": DimensionDef(
        name="protein",
        dish_field="nutrition.protein_level",
        value_range=(1.0, 5.0),
        score_type="monotonic",
        direction=1,
    ),

    # 热量档位：这个可能因模式而异，此处作为示例
    "calorie": DimensionDef(
        name="calorie",
        dish_field="nutrition.calorie_level",
        value_range=(1.0, 5.0),
        score_type="target_match",  # 可能有人要低热量，有人要高热量
    ),

    # 糖分：通常越低越好（健康角度）
    "sugar": DimensionDef(
        name="sugar",
        dish_field="nutrition.sugar_level",
        value_range=(1.0, 5.0),
        score_type="monotonic",
        direction=-1,
    ),

    # 饱腹感：通常越高越好
    "satiety": DimensionDef(
        name="satiety",
        dish_field="nutrition.satiety_level",
        value_range=(1.0, 5.0),
        score_type="monotonic",
        direction=1,
    ),

    # 出餐速度：越快越好（数值越大表示越快）
    "serving_speed": DimensionDef(
        name="serving_speed",
        dish_field="convenience.serving_speed",
        value_range=(1.0, 5.0),
        score_type="monotonic",
        direction=1,
    ),

    # 食用方便度：越高越好
    "eating_convenience": DimensionDef(
        name="eating_convenience",
        dish_field="convenience.eating_convenience",
        value_range=(1.0, 5.0),
        score_type="monotonic",
        direction=1,
    ),

    # 烹饪难度：越低越好（数值越小表示越简单）
    "cook_difficulty": DimensionDef(
        name="cook_difficulty",
        dish_field="convenience.cook_difficulty",
        value_range=(1.0, 5.0),
        score_type="monotonic",
        direction=-1,
    ),

    # 风险等级：越低越好（安全性）
    "risk": DimensionDef(
        name="risk",
        dish_field="safety.risk_level",
        value_range=(1.0, 5.0),
        score_type="monotonic",
        direction=-1,
    ),

    # 主观好吃程度：越高越好
    "taste_score": DimensionDef(
        name="taste_score",
        dish_field="safety.taste_base_score",
        value_range=(1.0, 5.0),
        score_type="monotonic",
        direction=1,
    ),

}