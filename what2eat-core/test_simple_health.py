"""
Simplified test for health recommendations in chatbot
"""

import sys
import os
import json

# 添加项目根目录到路径
project_root = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, project_root)

from src.models import (
    Dish, UserContext, DecisionMode, HealthGoal, 
    DishTaste, DishNutrition, DishConvenience, DishSafety, DishUserState,
    MealType, SceneType, UserTaboos
)
from src.decision.engine import DecisionEngine
from src.interaction.chatbot import ChatBot


def create_test_dish():
    """创建一道测试菜品"""
    return Dish(
        id="test_dish",
        name="西红柿鸡蛋",
        description="经典家常菜，营养丰富",
        cuisine="家常菜",
        category="蛋类",
        suitable_meals=[MealType.LUNCH, MealType.DINNER],
        suitable_scenes=[SceneType.COOK, SceneType.TAKEAWAY],
        taste=DishTaste(sour=1, sweet=2, bitter=0, spicy=0, salty=2),
        nutrition=DishNutrition(
            calorie_level=3,  # 中等热量
            protein_level=4,  # 高蛋白
            carb_level=2,     # 适中碳水
            fat_level=2,      # 低脂肪
            sugar_level=2,    # 低糖
            oil_level=2,      # 低油
            processed_level=1, # 低加工度
            satiety_level=4   # 高饱腹感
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


def test_direct_health_recommendations():
    """直接测试健康推荐功能"""
    print("🧪 直接测试健康推荐功能")
    print("=" * 50)
    
    dish = create_test_dish()
    engine = DecisionEngine()
    
    # 测试减脂模式
    context = UserContext(
        meal_type=MealType.LUNCH,
        place=SceneType.COOK,
        mode=DecisionMode.HEALTH,
        health_goal=HealthGoal.CUT_FAT,
        taboos=UserTaboos()
    )
    
    result = engine.decide([dish], context)
    
    if result and result.health_recommendations:
        print("✅ 成功生成健康推荐!")
        print(f"📝 推荐菜品: {result.recommended_dish.name}")
        print(f"💯 决策模式: {result.decision_mode}")
        
        hr = result.health_recommendations
        print(f"\n🎯 健康目标: {hr['reason']['goal']}")
        print("\n📋 健康原则:")
        for i, principle in enumerate(hr['reason']['principles'], 1):
            print(f"   {i}. {principle}")
            
        print("\n🔍 菜品分析:")
        for i, analysis in enumerate(hr['reason']['dish_analysis'], 1):
            print(f"   {i}. {analysis}")
            
        print(f"\n🍽️ 配量建议:")
        print(f"   {hr['advice']['portion_text']}")
        
        print(f"\n💪 运动建议:")
        print(f"   有氧运动: {hr['advice']['cardio_minutes']} 分钟")
        print(f"   力量训练: {hr['advice']['strength_minutes']} 分钟")
        print(f"   详细说明: {hr['advice']['exercise_text']}")
        
        # 显示完整JSON结构
        print("\n📊 完整数据结构 (JSON):")
        print(json.dumps(hr, ensure_ascii=False, indent=2))
        
    else:
        print("❌ 未能生成健康推荐")
        if result:
            print(f"决策结果: {result.to_dict()}")


def test_multiple_health_goals():
    """测试多种健康目标的推荐"""
    print("\n🎯 测试不同健康目标的推荐差异")
    print("=" * 50)
    
    dish = create_test_dish()
    engine = DecisionEngine()
    
    goals = [
        (HealthGoal.CUT_FAT, "减脂"),
        (HealthGoal.MAINTAIN, "维持"),
        (HealthGoal.GAIN, "增重")
    ]
    
    for goal, name in goals:
        print(f"\n--- {name}模式 ---")
        
        context = UserContext(
            meal_type=MealType.LUNCH,
            place=SceneType.COOK,
            mode=DecisionMode.HEALTH,
            health_goal=goal,
            taboos=UserTaboos()
        )
        
        result = engine.decide([dish], context)
        
        if result and result.health_recommendations:
            hr = result.health_recommendations
            print(f"💯 评分: {hr['score']:.1f}/100")
            print(f"🍽️ 配量: {hr['advice']['portion_text'][:50]}...")
            print(f"💪 运动: 有氧{hr['advice']['cardio_minutes']}分钟 + 力量{hr['advice']['strength_minutes']}分钟")
        else:
            print("❌ 无推荐")


if __name__ == "__main__":
    test_direct_health_recommendations()
    test_multiple_health_goals()