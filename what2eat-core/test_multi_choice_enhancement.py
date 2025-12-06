"""
测试多选增强功能

验证多选题现在支持 option.set_values 和快乐模式多选口味
"""

import os
import sys

# 添加项目目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from src.interaction.chatbot import ChatBot
from src.utils import set_debug_mode

# 启用详细调试
set_debug_mode(True)


def test_happy_mode_multi_flavor():
    """测试快乐模式的多选口味功能"""
    print("=== 测试快乐模式多选口味功能 ===")
    
    chatbot = ChatBot()
    
    # 开始对话
    state = chatbot.start_conversation()
    print(f"Q: {state['question']}")
    print(f"选项: {[opt['label'] for opt in state['options']]}")
    
    # 选择午餐
    state = chatbot.process_user_response(["lunch"])
    print(f"Q: {state['question']}")
    
    # 选择外卖
    state = chatbot.process_user_response(["takeaway"])
    print(f"Q: {state['question']}")
    
    # 选择正常饭量
    state = chatbot.process_user_response(["normal"])
    print(f"Q: {state['question']}")
    
    # 选择不吃辣（多选）
    state = chatbot.process_user_response(["no_spicy"])
    print(f"Q: {state['question']}")
    
    # 选择正常油腻程度
    state = chatbot.process_user_response(["normal"])
    print(f"Q: {state['question']}")
    
    # 选择无食材禁忌
    state = chatbot.process_user_response(["none"])
    print(f"Q: {state['question']}")
    
    # 选择快乐模式
    state = chatbot.process_user_response(["happy"])
    print(f"\\n🎯 进入快乐模式多选口味题:")
    print(f"Q: {state['question']}")
    print(f"选项:")
    for i, opt in enumerate(state['options'], 1):
        print(f"  {i}. {opt['label']}")
    
    # 测试多选：选择"辣的" + "多肉" + "咸香"
    print(f"\\n👤 用户选择: 想吃点辣的 + 多点肉 + 咸香一点")
    state = chatbot.process_user_response(["want_spicy", "want_meaty", "want_salty"])
    
    # 应该直接到结果
    print(f"\\n✅ 多选处理完成")
    print(f"状态: {state.get('status')}")
    if state.get('status') == 'result':
        print(f"推荐菜品: {state.get('recommended_dish', {}).get('name', 'None')}")
        print(f"推荐理由: {state.get('reasoning', 'None')}")
        
        # 检查收集到的上下文
        context = chatbot.get_current_context()
        print(f"\\n📊 收集的上下文信息:")
        print(f"  meal_type: {context.get('meal_type')}")
        print(f"  place: {context.get('place')}")
        print(f"  mode: {context.get('mode')}")
        
        # 检查维度信息
        dimensions = context.get('dimensions', {})
        if dimensions:
            print(f"  dimensions:")
            for dim_name, dim_data in dimensions.items():
                if isinstance(dim_data, dict):
                    print(f"    {dim_name}: is_hard={dim_data.get('is_hard')}, value={dim_data.get('value')}")
        else:
            print(f"  dimensions: 无")


def test_multi_choice_with_set_values():
    """测试多选题直接使用 option.set_values 的功能"""
    print("\\n\\n=== 测试多选 option.set_values 功能 ===")
    
    # 创建一个简单的多选节点配置
    test_config = {
        "start_node": "test_multi",
        "end_node": "test_multi", 
        "nodes": [
            {
                "id": "test_multi",
                "question": "测试多选 set_values（可多选）",
                "question_type": "multi_choice",
                "options": [
                    {
                        "label": "选项A - 设置单个值",
                        "value": "opt_a",
                        "set_values": {
                            "test_field_a": "value_a"
                        }
                    },
                    {
                        "label": "选项B - 设置多个值",
                        "value": "opt_b", 
                        "set_values": {
                            "test_field_b": "value_b",
                            "nested.field": "nested_value"
                        }
                    },
                    {
                        "label": "选项C - 列表追加",
                        "value": "opt_c",
                        "set_values": {
                            "test_list": {"__op__": "append", "value": "item_c"}
                        }
                    }
                ],
                "on_submit": {
                    "default_set_if_none_selected": {
                        "default_field": "default_value"
                    },
                    "next": "test_multi"
                }
            }
        ]
    }
    
    chatbot = ChatBot(dialogue_config=test_config)
    state = chatbot.start_conversation()
    
    print(f"Q: {state['question']}")
    for i, opt in enumerate(state['options'], 1):
        print(f"  {i}. {opt['label']}")
    
    # 选择多个选项
    print(f"\\n👤 用户选择: opt_a + opt_b + opt_c")
    chatbot.state_machine.process_user_input(["opt_a", "opt_b", "opt_c"])
    
    context = chatbot.state_machine.get_context()
    print(f"\\n📊 最终上下文:")
    print(f"  test_field_a: {context.get('test_field_a')}")
    print(f"  test_field_b: {context.get('test_field_b')}")
    print(f"  nested.field: {context.get('nested', {}).get('field')}")
    print(f"  test_list: {context.get('test_list')}")


if __name__ == "__main__":
    test_happy_mode_multi_flavor()
    test_multi_choice_with_set_values()