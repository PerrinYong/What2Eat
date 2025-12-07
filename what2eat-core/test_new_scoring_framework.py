"""
Test the new scoring framework architecture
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
from src.decision.scoring.factory import ScorerFactory, ScorerRegistry
from src.decision.engine import DecisionEngine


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


def test_scoring_framework():
    """测试新的评分框架"""
    print("🏗️ 测试新的评分框架架构")
    print("=" * 50)
    
    # 1. 测试评分器注册系统
    print("📋 已注册的评分器:")
    scorer_info = ScorerFactory.get_scorer_info()
    for name, description in scorer_info.items():
        print(f"  • {name}: {description}")
    
    # 2. 测试评分器工厂
    print(f"\n🏭 测试评分器工厂:")
    modes_to_test = [
        (DecisionMode.HAPPY, "快乐模式"),
        (DecisionMode.HEALTH, "健康模式"),
        (DecisionMode.COMMON, "常吃模式"),
        (DecisionMode.CONVENIENT, "方便模式"),
        (DecisionMode.EXPLORE, "探索模式")
    ]
    
    dish = create_test_dish()
    
    for mode, mode_name in modes_to_test:
        print(f"\n--- 测试 {mode_name} ---")
        try:
            # 创建评分器
            scorer = ScorerFactory.create_scorer(mode)
            print(f"✅ 成功创建评分器: {scorer.__class__.__name__}")
            
            # 创建上下文
            context = UserContext(
                meal_type=MealType.LUNCH,
                place=SceneType.COOK,
                mode=mode,
                health_goal=HealthGoal.CUT_FAT,
                taboos=UserTaboos()
            )
            
            # 测试评分
            score = scorer.score(dish, context)
            print(f"📊 评分结果: {score:.1f}")
            
            # 如果是增强评分器，测试详细信息
            from src.decision.scoring import EnhancedScorer
            if isinstance(scorer, EnhancedScorer):
                details = scorer.score_with_details(dish, context)
                if details and details.get('details'):
                    print(f"📋 包含详细推荐信息")
                else:
                    print(f"❌ 未获取到详细信息")
            
        except Exception as e:
            print(f"❌ 创建失败: {e}")


def test_decision_engine_integration():
    """测试决策引擎集成"""
    print(f"\n🎯 测试决策引擎集成")
    print("=" * 50)
    
    dish = create_test_dish()
    engine = DecisionEngine()
    
    # 测试健康模式
    context = UserContext(
        meal_type=MealType.LUNCH,
        place=SceneType.COOK,
        mode=DecisionMode.HEALTH,
        health_goal=HealthGoal.CUT_FAT,
        taboos=UserTaboos()
    )
    
    result = engine.decide([dish], context)
    
    if result:
        print(f"✅ 决策成功")
        print(f"📝 推荐菜品: {result.recommended_dish.name}")
        print(f"🎯 决策模式: {result.decision_mode}")
        
        if result.health_recommendations:
            print(f"💊 健康推荐: 包含详细健康建议")
            hr = result.health_recommendations
            print(f"   评分: {hr['score']:.1f}")
            print(f"   配量建议: {hr['advice']['portion_text'][:50]}...")
        else:
            print(f"❌ 缺少健康推荐信息")
    else:
        print(f"❌ 决策失败")


if __name__ == "__main__":
    test_scoring_framework()
    test_decision_engine_integration()