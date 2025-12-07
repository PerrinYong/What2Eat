"""
Test script for the new health recommendation system
"""

import sys
import os

# 添加项目根目录到路径
project_root = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, project_root)

from src.models import (
    Dish, UserContext, DecisionMode, HealthGoal, 
    DishTaste, DishNutrition, DishConvenience, DishSafety, DishUserState,
    MealType, SceneType, UserTaboos
)
from src.decision.health_scorer import score_health


def create_test_dish():
    """创建一个测试菜品"""
    return Dish(
        id="test_001",
        name="蒸蛋羹",
        description="嫩滑蒸蛋羹，营养丰富",
        cuisine="家常菜",
        category="蛋类",
        suitable_meals=[MealType.BREAKFAST, MealType.LUNCH, MealType.DINNER],
        suitable_scenes=[SceneType.DINE_IN, SceneType.TAKEAWAY, SceneType.COOK],
        taste=DishTaste(
            sour=0, sweet=1, bitter=0, spicy=0, salty=2,
            style_tags=["清淡", "嫩滑"]
        ),
        nutrition=DishNutrition(
            calorie_level=2,  # 低热量
            protein_level=4,  # 高蛋白
            carb_level=1,     # 低碳水
            fat_level=2,      # 低脂肪
            sugar_level=1,    # 低糖
            oil_level=1,      # 低油
            processed_level=1, # 低加工度
            satiety_level=3   # 中等饱腹感
        ),
        convenience=DishConvenience(
            serving_speed=4,
            eating_convenience=5,
            good_for_takeaway=True,
            cook_difficulty=2
        ),
        safety=DishSafety(
            taste_base_score=4,
            risk_level=1
        ),
        user_state=DishUserState(
            in_usual_list=True,
            shown_this_session=False
        )
    )


def create_test_context(health_goal: HealthGoal):
    """创建测试用户上下文"""
    return UserContext(
        meal_type=MealType.LUNCH,
        place=SceneType.COOK,
        mode=DecisionMode.HEALTH,
        health_goal=health_goal,
        taboos=UserTaboos()
    )


def test_health_recommendations():
    """测试健康推荐功能"""
    print("🧪 测试健康推荐系统")
    print("=" * 50)
    
    dish = create_test_dish()
    
    # 测试不同健康目标
    goals = [
        (HealthGoal.CUT_FAT, "减脂"),
        (HealthGoal.MAINTAIN, "维持"),
        (HealthGoal.GAIN, "增重")
    ]
    
    for goal, goal_name in goals:
        print(f"\n📊 测试 {goal_name} 模式:")
        print("-" * 30)
        
        context = create_test_context(goal)
        recommendation = score_health(context, dish)
        
        if recommendation:
            print(f"✅ 评分: {recommendation.score:.1f}/100")
            print(f"🎯 目标: {recommendation.reason.goal}")
            print("📋 原则:")
            for principle in recommendation.reason.principles:
                print(f"   • {principle}")
            print("🔍 菜品分析:")
            for analysis in recommendation.reason.dish_analysis:
                print(f"   • {analysis}")
            print("🍽️ 配量建议:")
            print(f"   {recommendation.advice.portion_text}")
            print("💪 运动建议:")
            print(f"   有氧: {recommendation.advice.cardio_minutes} 分钟")
            print(f"   力量: {recommendation.advice.strength_minutes} 分钟")
            print(f"   {recommendation.advice.exercise_text}")
        else:
            print("❌ 无法生成推荐")


if __name__ == "__main__":
    test_health_recommendations()