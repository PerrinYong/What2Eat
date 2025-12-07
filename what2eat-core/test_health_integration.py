"""
Complete integration test for the health recommendation system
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


def create_sample_dishes():
    """创建一些示例菜品用于测试"""
    dishes = []
    
    # 高蛋白低热量菜品 - 适合减脂
    dishes.append(Dish(
        id="dish_001",
        name="清蒸鸡胸肉",
        description="低脂高蛋白的健康选择",
        cuisine="家常菜",
        category="肉类",
        suitable_meals=[MealType.LUNCH, MealType.DINNER],
        suitable_scenes=[SceneType.DINE_IN, SceneType.COOK],
        taste=DishTaste(sour=0, sweet=0, bitter=0, spicy=0, salty=2),
        nutrition=DishNutrition(
            calorie_level=2, protein_level=5, carb_level=1, fat_level=1,
            sugar_level=1, oil_level=1, processed_level=1, satiety_level=4
        ),
        convenience=DishConvenience(serving_speed=3, eating_convenience=4),
        safety=DishSafety(taste_base_score=3, risk_level=1)
    ))
    
    # 中等热量均衡菜品 - 适合维持
    dishes.append(Dish(
        id="dish_002", 
        name="蛋炒饭",
        description="经典家常炒饭，营养均衡",
        cuisine="中餐",
        category="炒饭",
        suitable_meals=[MealType.LUNCH, MealType.DINNER],
        suitable_scenes=[SceneType.DINE_IN, SceneType.TAKEAWAY, SceneType.COOK],
        taste=DishTaste(sour=0, sweet=0, bitter=0, spicy=1, salty=3),
        nutrition=DishNutrition(
            calorie_level=3, protein_level=3, carb_level=4, fat_level=3,
            sugar_level=2, oil_level=3, processed_level=2, satiety_level=4
        ),
        convenience=DishConvenience(serving_speed=4, eating_convenience=5),
        safety=DishSafety(taste_base_score=4, risk_level=1)
    ))
    
    # 高热量菜品 - 适合增重
    dishes.append(Dish(
        id="dish_003",
        name="红烧肉",
        description="肥瘦相间，香甜软糯",
        cuisine="中餐",
        category="肉类",
        suitable_meals=[MealType.LUNCH, MealType.DINNER],
        suitable_scenes=[SceneType.DINE_IN, SceneType.TAKEAWAY],
        taste=DishTaste(sour=0, sweet=3, bitter=0, spicy=0, salty=3),
        nutrition=DishNutrition(
            calorie_level=5, protein_level=4, carb_level=3, fat_level=5,
            sugar_level=4, oil_level=4, processed_level=2, satiety_level=5
        ),
        convenience=DishConvenience(serving_speed=3, eating_convenience=4),
        safety=DishSafety(taste_base_score=5, risk_level=2)
    ))
    
    return dishes


def test_health_integration():
    """测试健康推荐系统的完整集成"""
    print("🔬 健康推荐系统完整集成测试")
    print("=" * 60)
    
    # 创建测试数据
    dishes = create_sample_dishes()
    
    # 创建决策引擎
    engine = DecisionEngine()
    
    # 测试不同健康目标
    health_goals = [
        (HealthGoal.CUT_FAT, "减脂"),
        (HealthGoal.MAINTAIN, "维持"), 
        (HealthGoal.GAIN, "增重")
    ]
    
    for goal, goal_name in health_goals:
        print(f"\n🎯 测试 {goal_name} 目标:")
        print("-" * 40)
        
        # 创建用户上下文
        context = UserContext(
            meal_type=MealType.LUNCH,
            place=SceneType.COOK,
            mode=DecisionMode.HEALTH,
            health_goal=goal,
            taboos=UserTaboos()
        )
        
        # 执行决策
        result = engine.decide(dishes, context)
        
        if result and result.recommended_dish:
            print(f"✅ 推荐菜品: {result.recommended_dish.name}")
            print(f"📝 推荐理由: {result.reasoning}")
            
            if result.health_recommendations:
                hr = result.health_recommendations
                print(f"🎯 健康目标: {hr['reason']['goal']}")
                print("📋 健康原则:")
                for principle in hr['reason']['principles']:
                    print(f"   • {principle}")
                print("🔍 菜品分析:")
                for analysis in hr['reason']['dish_analysis']:
                    print(f"   • {analysis}")
                print(f"🍽️ 配量建议: {hr['advice']['portion_text']}")
                print(f"💪 运动建议: 有氧{hr['advice']['cardio_minutes']}分钟 + 力量{hr['advice']['strength_minutes']}分钟")
                print(f"   {hr['advice']['exercise_text']}")
        else:
            print("❌ 未能生成推荐")


def test_chatbot_health_flow():
    """测试聊天机器人的健康模式流程"""
    print("\n🤖 聊天机器人健康模式流程测试")
    print("=" * 60)
    
    def simple_dish_provider(context):
        return create_sample_dishes()
    
    # 创建聊天机器人
    chatbot = ChatBot(dish_provider=simple_dish_provider)
    
    # 模拟完整的健康模式对话流程
    responses = [
        ["lunch"],        # 午餐
        ["cook"],         # 在家做
        ["normal"],       # 正常饭量
        ["no"],           # 不忌讳辣
        ["no"],           # 不忌讳油腻
        [],               # 没有食材忌讳
        ["health"],       # 选择健康模式
        ["light"],        # 清淡口味
        ["cut_fat"],      # 减脂目标
        ["normal"]        # 时间不紧张
    ]
    
    # 开始对话
    current_state = chatbot.start_conversation()
    print(f"开始对话: {current_state.get('question', 'Unknown')}")
    
    # 模拟用户响应
    for i, response in enumerate(responses):
        if current_state.get('status') == 'question':
            print(f"\n步骤 {i+1}: 选择 {response}")
            current_state = chatbot.process_user_response(response)
            
            if current_state.get('status') == 'question':
                print(f"下一问题: {current_state.get('question', 'Unknown')}")
            elif current_state.get('status') == 'result':
                print("🎉 获得推荐结果!")
                break
        else:
            break
    
    # 显示最终结果
    if current_state.get('status') == 'result':
        print(f"\n✨ 推荐菜品: {current_state['recommended_dish']['name']}")
        
        if 'health_recommendations' in current_state:
            hr = current_state['health_recommendations']
            print(f"🎯 健康目标: {hr['reason']['goal']}")
            print(f"🍽️ 配量建议: {hr['advice']['portion_text']}")
            print(f"💪 运动建议: 有氧{hr['advice']['cardio_minutes']}分钟 + 力量{hr['advice']['strength_minutes']}分钟")
            
            # 输出完整的推荐信息为JSON格式，方便查看
            print("\n📊 完整健康推荐信息:")
            print(json.dumps(hr, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    test_health_integration()
    test_chatbot_health_flow()