#!/usr/bin/env python3
"""
动态数据加载演示

展示重构后的动态菜品数据获取功能
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from typing import List
from utils import LogUtil
from interaction.chatbot import ChatBot
from models.context import UserContext
from models.dish import Dish
from data_loader import DishLoader
import json


def create_custom_dish_provider():
    """创建自定义菜品提供者，模拟从服务器获取数据"""
    def dish_provider(user_context: UserContext) -> List[Dish]:
        print(f"🌐 模拟从服务器获取菜品数据...")
        print(f"   - 用户模式: {user_context.mode.value}")
        print(f"   - 餐次: {user_context.meal_type.value}")
        print(f"   - 场景: {user_context.place.value}")
        
        # 模拟网络延迟
        import time
        time.sleep(0.5)
        
        # 根据用户上下文返回过滤后的菜品
        # 这里可以调用真实的API
        all_dishes = DishLoader.get_default_dishes()
        
        # 简单的服务端过滤逻辑示例
        filtered_dishes = []
        for dish in all_dishes[:10]:  # 模拟只返回前10道菜
            # 可以基于用户上下文进行更复杂的过滤
            filtered_dishes.append(dish)
        
        print(f"✅ 从服务器获取到 {len(filtered_dishes)} 道菜品")
        return filtered_dishes
    
    return dish_provider


def demo_dynamic_loading():
    """演示动态数据加载"""
    print("=== 动态菜品数据加载演示 ===\n")
    
    # 设置调试模式
    os.environ['WHAT2EAT_DEBUG'] = 'true'
    
    print("1. 创建自定义菜品提供者...")
    custom_provider = create_custom_dish_provider()
    
    print("2. 初始化ChatBot（无预加载数据）...")
    chatbot = ChatBot(dish_provider=custom_provider)
    
    print("3. 开始对话流程...")
    response = chatbot.start_conversation()
    print(f"🤖: {response['question']}")
    
    # 模拟快速完成对话流程
    print("\n4. 模拟用户快速选择...")
    
    # 选择午餐
    response = chatbot.process_user_response(['lunch'])
    print(f"🤖: {response['question']}")
    
    # 选择外卖
    response = chatbot.process_user_response(['takeaway'])
    print(f"🤖: {response['question']}")
    
    # 选择正常饱腹度
    response = chatbot.process_user_response(['normal'])
    print(f"🤖: {response['question']}")
    
    # 辣无所谓
    response = chatbot.process_user_response(['no_limit'])
    print(f"🤖: {response['question']}")
    
    # 油腻程度正常
    response = chatbot.process_user_response(['normal'])
    print(f"🤖: {response['question']}")
    
    # 没有食材禁忌
    response = chatbot.process_user_response(['none'])
    print(f"🤖: {response['question']}")
    
    # 选择快乐模式
    print("\n5. 选择快乐模式，此时将触发菜品数据获取...")
    response = chatbot.process_user_response(['happy'])
    
    # 选择重口味
    if response['status'] == 'question':
        print(f"🤖: {response['question']}")
        response = chatbot.process_user_response(['heavy'])
    
    print("\n6. 查看推荐结果...")
    if response['status'] == 'result':
        print(f"✅ 推荐菜品: {response['recommended_dish']['name']}")
        print(f"📝 推荐理由: {response['reasoning']}")
        if response['alternative_dishes']:
            print(f"🔄 备选菜品: {', '.join([d['name'] for d in response['alternative_dishes']])}")
    
    print("\n7. 测试重新推荐功能...")
    new_response = chatbot.regenerate_recommendations()
    if new_response['status'] == 'result':
        print(f"🔄 新推荐: {new_response['recommended_dish']['name']}")
    
    print("\n✨ 动态数据加载演示完成！")
    print("📊 关键改进:")
    print("   • 菜品数据在决策时才从服务器获取")
    print("   • 支持自定义数据提供者")
    print("   • 可以基于用户上下文进行服务端过滤")
    print("   • 减少了不必要的数据加载")


if __name__ == "__main__":
    demo_dynamic_loading()