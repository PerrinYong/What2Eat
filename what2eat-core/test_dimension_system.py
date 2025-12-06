"""
测试新的维度决策系统

验证基于维度的决策引擎是否能正常工作
"""

import sys
import json
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.models import UserContext, Dish
from src.models.context import DimensionPreference
from src.decision.engine import DecisionEngine
from src.interaction.chatbot import ChatBot
from src.data_loader import DishLoader


def test_dimension_system():
    """测试维度系统"""
    print("=== 测试维度决策系统 ===")
    
    # 1. 创建测试用的用户上下文（包含维度偏好）
    context = UserContext()
    context.mode = context.mode.HAPPY  # 快乐模式
    
    # 设置一些维度偏好
    context.dimensions["spicy"] = DimensionPreference(is_hard=True, value=0)  # 硬性要求：不吃辣
    context.dimensions["oil"] = DimensionPreference(is_hard=False, value=-2)  # 偏好清淡
    context.dimensions["protein"] = DimensionPreference(is_hard=False, value=1)  # 希望蛋白质丰富一些
    
    print(f"测试上下文 - 模式: {context.mode.value}")
    print(f"维度偏好: {[(name, f'硬性={pref.is_hard}, 值={pref.value}') for name, pref in context.dimensions.items()]}")
    
    # 2. 加载菜品数据
    try:
        dishes_file = project_root / "data" / "dishes.json"
        dishes = DishLoader.load_dishes_from_json(str(dishes_file))
        print(f"加载了 {len(dishes)} 道菜品")
    except Exception as e:
        print(f"加载菜品数据失败: {e}")
        # 创建一些测试菜品
        dishes = create_test_dishes()
        print(f"使用测试菜品 {len(dishes)} 道")
    
    # 3. 创建决策引擎并进行决策
    engine = DecisionEngine()
    
    try:
        result = engine.decide(dishes, context)
        
        if result.recommended_dish:
            print(f"\n推荐菜品: {result.recommended_dish.name}")
            print(f"推荐理由: {result.reasoning}")
            print(f"备选菜品: {[dish.name for dish in result.alternative_dishes]}")
            
            # 显示推荐菜品的相关维度属性
            dish = result.recommended_dish
            print(f"\n推荐菜品属性:")
            print(f"  辣度: {getattr(dish.taste, 'spicy', 'N/A')}")
            print(f"  油腻程度: {getattr(dish.nutrition, 'oil_level', 'N/A')}")
            print(f"  蛋白质: {getattr(dish.nutrition, 'protein_level', 'N/A')}")
        else:
            print(f"\n未找到合适的菜品: {result.reasoning}")
            
    except Exception as e:
        print(f"决策过程出错: {e}")
        import traceback
        traceback.print_exc()


def test_chatbot_with_dimensions():
    """测试聊天机器人的维度支持"""
    print("\n=== 测试聊天机器人维度支持 ===")
    
    # 使用新的维度配置文件
    config_file = project_root / "configs" / "dialogue_flow_dimension_v1.json"
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            dialogue_config = json.load(f)
        
        chatbot = ChatBot(dialogue_config=dialogue_config)
        print("聊天机器人创建成功，使用维度配置")
        
        # 模拟一些用户响应，测试维度设置
        print("\n开始对话:")
        state = chatbot.start_conversation()
        print(f"问题: {state['question']}")
        
        # 选择午餐
        state = chatbot.process_user_response(["lunch"])
        print(f"问题: {state['question']}")
        
        # 选择外卖
        state = chatbot.process_user_response(["takeaway"])
        print(f"问题: {state['question']}")
        
        # 选择快乐模式
        state = chatbot.process_user_response(["happy"])
        print(f"问题: {state['question']}")
        
        # 选择不吃辣（硬性要求）
        state = chatbot.process_user_response(["spicy_hard_no"])
        print(f"问题: {state['question']}")
        
        # 选择清淡
        state = chatbot.process_user_response(["oil_light"])
        print(f"问题: {state['question']}")
        
        # 选择高蛋白
        state = chatbot.process_user_response(["protein_high"])
        print(f"问题: {state['question']}")
        
        # 选择无口味偏好，触发推荐
        result = chatbot.process_user_response(["taste_neutral"])
        
        if result.get('status') == 'result':
            print(f"\n最终推荐: {result.get('recommended_dish', {}).get('name', '无')}")
            print(f"推荐理由: {result.get('reasoning', '无')}")
            
            # 检查上下文是否正确设置了维度
            context = chatbot.get_current_context()
            if 'dimensions' in context:
                print(f"\n收集的维度偏好:")
                for name, pref in context['dimensions'].items():
                    print(f"  {name}: 硬性={pref.get('is_hard', False)}, 值={pref.get('value', 0)}")
            else:
                print("\n未找到维度偏好数据")
        else:
            print(f"\n结果状态: {result.get('status', 'unknown')}")
            
    except Exception as e:
        print(f"聊天机器人测试失败: {e}")
        import traceback
        traceback.print_exc()


def create_test_dishes():
    """创建一些测试菜品"""
    from src.models.dish import DishTaste, DishNutrition
    
    dishes = []
    
    # 宫保鸡丁 - 微辣，中等油腻，高蛋白
    dish1 = Dish(
        id="001",
        name="宫保鸡丁",
        description="经典川菜，鸡肉丁配花生米"
    )
    dish1.taste.spicy = 2  # 微辣
    dish1.nutrition.oil_level = 3  # 中等油腻
    dish1.nutrition.protein_level = 4  # 高蛋白
    dishes.append(dish1)
    
    # 白灼菜心 - 不辣，清淡，低蛋白
    dish2 = Dish(
        id="002",
        name="白灼菜心",
        description="清淡的绿叶蔬菜"
    )
    dish2.taste.spicy = 0  # 不辣
    dish2.nutrition.oil_level = 1  # 很清淡
    dish2.nutrition.protein_level = 1  # 低蛋白
    dishes.append(dish2)
    
    # 麻婆豆腐 - 很辣，较油腻，中等蛋白
    dish3 = Dish(
        id="003",
        name="麻婆豆腐",
        description="四川名菜，麻辣豆腐"
    )
    dish3.taste.spicy = 4  # 很辣
    dish3.nutrition.oil_level = 4  # 较油腻
    dish3.nutrition.protein_level = 3  # 中等蛋白（豆腐）
    dishes.append(dish3)
    
    # 蒸蛋羹 - 不辣，清淡，中等蛋白
    dish4 = Dish(
        id="004", 
        name="蒸蛋羹",
        description="嫩滑的蒸蛋"
    )
    dish4.taste.spicy = 0  # 不辣
    dish4.nutrition.oil_level = 1  # 清淡
    dish4.nutrition.protein_level = 3  # 中等蛋白（鸡蛋）
    dishes.append(dish4)
    
    return dishes


if __name__ == "__main__":
    # 测试维度系统
    test_dimension_system()
    
    # 测试聊天机器人
    test_chatbot_with_dimensions()