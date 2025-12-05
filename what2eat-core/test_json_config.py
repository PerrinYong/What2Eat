#!/usr/bin/env python3
"""
测试JSON配置的状态机功能
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from utils import LogUtil
from interaction.state_machine import DialogueStateMachine
from interaction.chatbot import ChatBot
import json

def test_json_configuration():
    """测试JSON配置文件加载和基本功能"""
    print("=== JSON配置状态机测试 ===\n")
    
    # 加载JSON配置文件
    config_path = os.path.join(os.path.dirname(__file__), 'configs', 'dialogue_flow_v1.json')
    
    try:
        # 测试1: 直接加载JSON配置文件
        print("1. 测试JSON配置文件加载...")
        state_machine = DialogueStateMachine.load_from_json_file(config_path)
        print(f"✅ 成功加载配置文件: {config_path}")
        print(f"   - 起始节点: {state_machine.current_node}")
        print(f"   - 总节点数: {len(state_machine.nodes)}")
        
        # 测试2: 获取初始问题
        print("\n2. 测试获取初始问题...")
        current_node = state_machine.get_current_node()
        if current_node:
            current_question = current_node.question
            print(f"✅ 初始问题: {current_question}")
        else:
            print("❌ 未获取到当前节点")
        
        # 测试3: 获取选项
        print("\n3. 测试获取初始选项...")
        if current_node:
            options = current_node.options
            print(f"✅ 选项数量: {len(options)}")
            for i, option in enumerate(options, 1):
                print(f"   {i}. {option.label} (value: {option.value})")
        else:
            print("❌ 未获取到选项")
        
        # 测试4: 模拟用户选择
        print("\n4. 测试用户选择处理...")
        if current_node and current_node.options:
            test_choice = current_node.options[0].value  # 选择第一个选项
            result_node = state_machine.process_user_input([test_choice])
            print(f"✅ 处理选择 '{test_choice}': {result_node.id if result_node else None}")
            print(f"   - 当前节点: {state_machine.current_node}")
            print(f"   - 上下文: {state_machine.context}")
        else:
            print("❌ 无可选择选项")
        
        # 测试5: 测试ChatBot JSON配置集成...
        print("\n5. 测试ChatBot JSON配置集成...")
        # 创建菜品数据提供者
        from data_loader import DishLoader
        from models.dish import Dish
        
        def test_dish_provider(user_context):
            """测试菜品提供者"""
            return [
                Dish(id="test_dish_1", name="测试菜品1", category="中餐"),
                Dish(id="test_dish_2", name="测试菜品2", category="西餐")
            ]
        
        # 使用配置对象而不是文件路径
        with open(config_path, 'r', encoding='utf-8') as f:
            config_dict = json.load(f)
        chatbot = ChatBot(dish_provider=test_dish_provider, dialogue_config=config_dict)
        initial_response = chatbot.start_conversation()
        print(f"✅ ChatBot启动: {initial_response}")
        
        print("\n=== 测试完成 ===")
        
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()

def print_config_structure():
    """打印JSON配置文件的结构"""
    config_path = os.path.join(os.path.dirname(__file__), 'configs', 'dialogue_flow_v1.json')
    
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        print("=== JSON配置结构分析 ===\n")
        print(f"版本: {config.get('version')}")
        print(f"起始节点: {config.get('start_node')}")
        print(f"结束节点: {config.get('end_node')}")
        print(f"总节点数: {len(config.get('nodes', []))}")
        
        print("\n节点列表:")
        for node in config.get('nodes', []):
            print(f"  - {node['id']}: {node['question_type']} ({len(node.get('options', []))} 选项)")
        
    except Exception as e:
        print(f"❌ 配置分析失败: {str(e)}")

if __name__ == "__main__":
    # 设置日志级别
    os.environ['WHAT2EAT_DEBUG'] = 'true'
    
    print_config_structure()
    print("\n" + "="*50 + "\n")
    test_json_configuration()