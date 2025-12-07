#!/usr/bin/env python3
"""
测试新的通用维度评分系统
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.models import UserContext, Dish, DecisionMode
from src.models.context import DimensionPreference, UserTaboos
from src.models.dish import DishTaste, DishNutrition, DishSafety, DishUserState, DishConvenience
from src.decision.scoring.universal_scorer import HappyModeScorer, CommonModeScorer, ExploreModeScorer
from src.decision.scoring.dimension_scorer import DimensionScorer
from src.models import FlavorPreference, HealthGoal, SceneType, MealType


def create_test_dish(name: str, spicy: int = 2, salty: int = 2, sweet: int = 1, 
                    oil_level: int = 3, protein_level: int = 3, 
                    taste_score: float = 3.5, risk_level: int = 2,
                    in_usual_list: bool = False) -> Dish:
    """创建测试菜品"""
    return Dish(
        id=f"test_{name.lower()}",
        name=name,
        taste=DishTaste(
            sour=1, sweet=sweet, bitter=1, spicy=spicy, salty=salty,
            style_tags=[]
        ),
        nutrition=DishNutrition(
            oil_level=oil_level,
            protein_level=protein_level,
            heaviness='normal'
        ),
        safety=DishSafety(
            taste_base_score=taste_score,
            risk_level=risk_level
        ),
        user_state=DishUserState(
            in_usual_list=in_usual_list
        ),
        convenience=DishConvenience()
    )


def create_test_context(mode: str = "happy", 
                       dimensions: dict = None,
                       taboos_dict: dict = None) -> UserContext:
    """创建测试用户上下文"""
    taboos = UserTaboos()
    if taboos_dict:
        for key, value in taboos_dict.items():
            setattr(taboos, key, value)
    
    context = UserContext(
        meal_type=MealType.LUNCH,
        place=SceneType.DINE_IN,
        fullness_level='normal',
        mode=getattr(DecisionMode, mode.upper()),
        health_goal=HealthGoal.MAINTAIN,
        taboos=taboos
    )
    
    # 设置维度偏好
    if dimensions:
        context.dimensions = {}
        for dim_name, (is_hard, value) in dimensions.items():
            context.dimensions[dim_name] = DimensionPreference(is_hard=is_hard, value=value)
    
    return context


def test_universal_dimension_scorer():
    """测试通用维度评分器"""
    print("=== 测试通用维度评分器 ===")
    
    scorer = DimensionScorer("test")
    
    # 创建测试菜品
    dishes = [
        create_test_dish("清蒸鱼", spicy=0, salty=2, oil_level=2, protein_level=4),
        create_test_dish("麻辣香锅", spicy=4, salty=3, oil_level=4, protein_level=3),
        create_test_dish("糖醋里脊", spicy=0, salty=2, sweet=4, oil_level=3, protein_level=4),
    ]
    
    # 测试不同维度偏好
    test_cases = [
        {
            "name": "爱吃辣 + 高蛋白",
            "dimensions": {
                "spicy": (False, 2.5),  # 很喜欢辣
                "protein": (False, 2.0),  # 高蛋白
            }
        },
        {
            "name": "不吃辣 + 清淡",
            "dimensions": {
                "spicy": (False, -2.5),  # 不喜欢辣
                "oil": (False, -2.0),  # 不油腻
            }
        },
        {
            "name": "甜食爱好者",
            "dimensions": {
                "sweet": (False, 2.0),  # 偏甜
            }
        }
    ]
    
    for case in test_cases:
        print(f"\n{case['name']}:")
        context = create_test_context(dimensions=case['dimensions'])
        
        for dish in dishes:
            score = scorer.score(dish, context)
            print(f"  {dish.name}: {score:.1f}")


def test_hard_constraints():
    """测试硬性约束"""
    print("\n=== 测试硬性约束 ===")
    
    scorer = DimensionScorer("test")
    
    # 创建测试菜品
    dishes = [
        create_test_dish("白菜", spicy=0, oil_level=1),
        create_test_dish("微辣菜", spicy=1, oil_level=2),
        create_test_dish("中辣菜", spicy=3, oil_level=3),
        create_test_dish("超辣菜", spicy=5, oil_level=4),
    ]
    
    # 测试硬性约束
    test_cases = [
        {
            "name": "一点辣都不行",
            "dimensions": {
                "spicy": (True, 0),  # 硬性约束：不能有辣
            }
        },
        {
            "name": "最多微辣",
            "dimensions": {
                "spicy": (True, 1),  # 硬性约束：最多微辣
            }
        }
    ]
    
    for case in test_cases:
        print(f"\n{case['name']}:")
        context = create_test_context(dimensions=case['dimensions'])
        
        for dish in dishes:
            score = scorer.score(dish, context)
            if score == float('-inf'):
                print(f"  {dish.name}: 被硬性约束过滤")
            else:
                print(f"  {dish.name}: {score:.1f}")


def test_universal_mode_scorers():
    """测试通用模式评分器"""
    print("\n=== 测试通用模式评分器 ===")
    
    # 创建测试菜品
    dishes = [
        create_test_dish("家常菜1", spicy=1, salty=2, taste_score=4.0, in_usual_list=True),
        create_test_dish("新菜品1", spicy=3, salty=3, taste_score=3.5, in_usual_list=False),
        create_test_dish("甜品", spicy=0, sweet=4, taste_score=4.2, in_usual_list=False),
    ]
    
    # 测试不同模式
    modes_and_scorers = [
        ("common", CommonModeScorer()),
        ("happy", HappyModeScorer()),
        ("explore", ExploreModeScorer()),
    ]
    
    # 创建有维度偏好的上下文
    context = create_test_context(dimensions={
        "spicy": (False, 1.0),  # 稍微偏辣一点
        "sweet": (False, -1.0),  # 不太喜欢甜
    })
    
    for mode_name, scorer in modes_and_scorers:
        print(f"\n{mode_name.upper()}模式:")
        context.mode = getattr(DecisionMode, mode_name.upper())
        
        for dish in dishes:
            score = scorer.score(dish, context)
            if score == float('-inf'):
                print(f"  {dish.name}: 被过滤")
            else:
                print(f"  {dish.name}: {score:.1f}")


def test_weighted_scoring():
    """测试加权评分"""
    print("\n=== 测试加权评分机制 ===")
    
    scorer = DimensionScorer("test")
    
    dish = create_test_dish("测试菜", spicy=3, sweet=2, oil_level=2, protein_level=4)
    
    # 测试不同偏好强度的权重效果
    test_cases = [
        {
            "name": "弱偏好",
            "dimensions": {
                "spicy": (False, 0.5),   # 弱偏好
                "sweet": (False, -0.5),  # 弱偏好
            }
        },
        {
            "name": "中等偏好",
            "dimensions": {
                "spicy": (False, 1.5),   # 中等偏好
                "sweet": (False, -1.5),  # 中等偏好
            }
        },
        {
            "name": "强偏好",
            "dimensions": {
                "spicy": (False, 3.0),   # 强偏好
                "sweet": (False, -3.0),  # 强偏好
            }
        }
    ]
    
    for case in test_cases:
        print(f"\n{case['name']}:")
        context = create_test_context(dimensions=case['dimensions'])
        
        score = scorer.score(dish, context)
        print(f"  综合得分: {score:.1f}")
        
        # 计算权重信息
        total_weight = 0.0
        for dim_name, (is_hard, value) in case['dimensions'].items():
            if not is_hard:
                weight = 1.0 + abs(value)
                total_weight += weight
                print(f"  {dim_name}维度权重: {weight:.1f}")
        print(f"  总权重: {total_weight:.1f}")


if __name__ == "__main__":
    test_universal_dimension_scorer()
    test_hard_constraints()
    test_universal_mode_scorers()
    test_weighted_scoring()
    
    print("\n=== 通用维度评分系统测试完成 ===")