#!/usr/bin/env python3
"""
测试新版快乐模式评分器
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.models import UserContext, Dish
from src.models.context import DimensionPreference
from src.models.dish import DishTaste, DishNutrition, DishSafety, DishUserState, DishConvenience
from src.decision.scoring.basic_scorers import HappyScorer
from src.models import FlavorPreference, HealthGoal, SceneType, MealType, Taboos


def create_test_dish(name: str, spicy: int = 2, salty: int = 2, sweet: int = 1, 
                    oil_level: int = 3, protein_level: int = 3, 
                    taste_score: float = 3.5, risk_level: int = 2) -> Dish:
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
        user_state=DishUserState(),
        convenience=DishConvenience()
    )


def create_test_context(mode: str = "happy", 
                       flavor_pref: str = "none",
                       dimensions: dict = None,
                       taboos_dict: dict = None) -> UserContext:
    """创建测试用户上下文"""
    taboos = Taboos()
    if taboos_dict:
        for key, value in taboos_dict.items():
            setattr(taboos, key, value)
    
    context = UserContext(
        meal_type=MealType.LUNCH,
        place=SceneType.DINE_IN,
        fullness_level='normal',
        mode=mode,
        flavor_preference=getattr(FlavorPreference, flavor_pref.upper()) if flavor_pref != "none" else None,
        health_goal=HealthGoal.MAINTAIN,
        taboos=taboos
    )
    
    # 设置维度偏好
    if dimensions:
        context.dimensions = {}
        for dim_name, (is_hard, value) in dimensions.items():
            context.dimensions[dim_name] = DimensionPreference(is_hard=is_hard, value=value)
    
    return context


def test_basic_happy_mode():
    """测试基础快乐模式（无维度偏好）"""
    print("=== 测试基础快乐模式 ===")
    
    scorer = HappyScorer()
    
    # 创建几道测试菜
    dishes = [
        create_test_dish("清蒸鱼", spicy=0, salty=2, oil_level=2, protein_level=4),
        create_test_dish("麻辣香锅", spicy=4, salty=3, oil_level=4, protein_level=3),
        create_test_dish("白米饭", spicy=0, salty=0, oil_level=1, protein_level=1),
    ]
    
    # 测试不同口味偏好
    preferences = ["none", "light", "heavy"]
    
    for pref in preferences:
        print(f"\n口味偏好: {pref}")
        context = create_test_context(flavor_pref=pref)
        
        for dish in dishes:
            score = scorer.score(dish, context)
            print(f"  {dish.name}: {score:.1f}")


def test_dimension_preferences():
    """测试维度偏好系统"""
    print("\n=== 测试维度偏好系统 ===")
    
    scorer = HappyScorer()
    
    # 创建测试菜品
    dishes = [
        create_test_dish("水煮鱼", spicy=5, salty=3, oil_level=4, protein_level=5),
        create_test_dish("蒸蛋", spicy=0, salty=1, sweet=2, oil_level=1, protein_level=3),
        create_test_dish("糖醋里脊", spicy=0, salty=2, sweet=4, oil_level=3, protein_level=4),
    ]
    
    # 测试不同维度偏好
    test_cases = [
        {
            "name": "爱吃辣的用户",
            "dimensions": {
                "spicy": (False, 3),  # 很喜欢辣
            }
        },
        {
            "name": "不吃辣的用户", 
            "dimensions": {
                "spicy": (False, -2),  # 不喜欢辣
            }
        },
        {
            "name": "想吃甜的用户",
            "dimensions": {
                "sweet": (False, 1.5),  # 偏甜
            }
        },
        {
            "name": "要高蛋白的用户",
            "dimensions": {
                "protein": (False, 2),  # 高蛋白
            }
        },
        {
            "name": "要清淡的用户",
            "dimensions": {
                "oil": (False, -2),  # 不油腻
            }
        }
    ]
    
    for test_case in test_cases:
        print(f"\n{test_case['name']}:")
        context = create_test_context(dimensions=test_case['dimensions'])
        
        for dish in dishes:
            score = scorer.score(dish, context)
            print(f"  {dish.name}: {score:.1f}")


def test_taboo_filtering():
    """测试禁忌过滤"""
    print("\n=== 测试禁忌过滤 ===")
    
    scorer = HappyScorer()
    
    # 创建测试菜品
    dishes = [
        create_test_dish("白菜", spicy=0, oil_level=1),
        create_test_dish("微辣菜", spicy=1, oil_level=2),
        create_test_dish("中辣菜", spicy=3, oil_level=3),
        create_test_dish("超辣菜", spicy=5, oil_level=4),
        create_test_dish("超油菜", spicy=2, oil_level=5),
    ]
    
    # 测试不同禁忌
    taboo_cases = [
        {
            "name": "不吃辣",
            "taboos": {"no_spicy": True}
        },
        {
            "name": "不要太辣",
            "taboos": {"no_too_spicy": True}
        },
        {
            "name": "不要太油",
            "taboos": {"no_too_greasy": True}
        }
    ]
    
    for case in taboo_cases:
        print(f"\n{case['name']}:")
        context = create_test_context(taboos_dict=case['taboos'])
        
        for dish in dishes:
            score = scorer.score(dish, context)
            if score == float('-inf'):
                print(f"  {dish.name}: 被禁忌过滤")
            else:
                print(f"  {dish.name}: {score:.1f}")


def test_comprehensive_scenario():
    """测试综合场景"""
    print("\n=== 测试综合场景 ===")
    
    scorer = HappyScorer()
    
    # 综合偏好：重口味 + 爱吃辣 + 高蛋白
    context = create_test_context(
        flavor_pref="heavy",
        dimensions={
            "spicy": (False, 2),      # 偏辣
            "protein": (False, 1),    # 稍微多点蛋白
            "oil": (False, 0),        # 油腻无所谓
        }
    )
    
    dishes = [
        create_test_dish("辣椒炒肉", spicy=3, salty=3, protein_level=4, oil_level=3),
        create_test_dish("白粥咸菜", spicy=0, salty=2, protein_level=1, oil_level=1),
        create_test_dish("糖醋排骨", spicy=0, sweet=4, protein_level=4, oil_level=3),
        create_test_dish("麻婆豆腐", spicy=4, salty=3, protein_level=3, oil_level=3),
    ]
    
    print("重口味 + 偏辣 + 稍高蛋白用户的评分:")
    results = []
    for dish in dishes:
        score = scorer.score(dish, context)
        results.append((dish.name, score))
        print(f"  {dish.name}: {score:.1f}")
    
    # 排序显示
    results.sort(key=lambda x: x[1], reverse=True)
    print(f"\n推荐排序:")
    for i, (name, score) in enumerate(results, 1):
        print(f"  {i}. {name}: {score:.1f}")


if __name__ == "__main__":
    test_basic_happy_mode()
    test_dimension_preferences()
    test_taboo_filtering()
    test_comprehensive_scenario()
    
    print("\n=== 快乐模式测试完成 ===")