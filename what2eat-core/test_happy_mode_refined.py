"""
测试快乐模式的单选+多选结合设计

验证新的快乐模式流程：单选(整体口味强度) + 多选(具体味道倾向)
"""

import os
import sys

# 添加项目目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from src.interaction.chatbot import ChatBot


def test_happy_mode_refined_flow():
    """测试精简后的快乐模式流程"""
    print("=== 测试快乐模式精简版问卷 ===")
    
    chatbot = ChatBot()
    
    # 开始对话
    state = chatbot.start_conversation()
    print(f"Q0: {state['question']}")
    print(f"选项: {[opt['label'] for opt in state['options']]}")
    
    # 快速跳转到快乐模式
    responses = [["lunch"], ["takeaway"], ["normal"], ["no_spicy"], ["normal"], ["none"], ["happy"]]
    step_names = ["餐别", "地点", "饱腹感", "辣度禁忌", "油腻程度", "食材禁忌", "模式选择"]
    
    for i, resp in enumerate(responses):
        print(f"\n👤 选择: {step_names[i]} -> {resp[0]}")
        state = chatbot.process_user_response(resp)
        if state.get('status') == 'question':
            print(f"Q{i+1}: {state['question']}")
    
    # 现在应该是快乐模式的第一题：整体口味强度（单选）
    print(f"\n🎯 Q1 单选 - 整体口味强度:")
    print(f"问题: {state['question']}")
    print(f"节点ID: {state.get('node_id')}")
    print(f"选项:")
    for i, opt in enumerate(state['options'], 1):
        print(f"  {i}. {opt['label']}")
    
    # 测试选择"重口一点"
    print(f"\n👤 用户选择: 重口一点，咸香辣都可以")
    state = chatbot.process_user_response(["heavy"])
    
    # 现在应该是快乐模式的第二题：具体味道倾向（多选）
    print(f"\n🎯 Q2 多选 - 具体味道倾向:")
    print(f"问题: {state['question']}")
    print(f"节点ID: {state.get('node_id')}")
    print(f"选项:")
    for i, opt in enumerate(state['options'], 1):
        print(f"  {i}. {opt['label']}")
    
    # 测试多选：辣的 + 咸香 + 多点肉
    print(f"\n👤 用户多选: 想吃点辣的 + 咸香一点 + 多点肉")
    state = chatbot.process_user_response(["want_spicy", "want_salty", "want_meaty"])
    
    # 应该直接到结果
    print(f"\n✅ 快乐模式流程完成")
    print(f"状态: {state.get('status')}")
    if state.get('status') == 'result':
        print(f"推荐菜品: {state.get('recommended_dish', {}).get('name', 'None')}")
        print(f"推荐理由: {state.get('reasoning', 'None')}")
        
    # 检查收集到的上下文
    context = chatbot.get_current_context()
    print(f"\n📊 收集的上下文信息:")
    print(f"  模式: {context.get('mode')}")
    print(f"  整体口味偏好: {context.get('flavor_preference')}")
    
    # 检查维度信息
    dimensions = context.get('dimensions', {})
    if dimensions:
        print(f"  维度偏好:")
        for dim_name, dim_data in dimensions.items():
            if isinstance(dim_data, dict):
                print(f"    {dim_name}: is_hard={dim_data.get('is_hard')}, value={dim_data.get('value')}")
    else:
        print(f"  维度偏好: 无")


def test_different_flavor_combinations():
    """测试不同的口味组合"""
    print("\\n\\n=== 测试不同口味组合 ===")
    
    combinations = [
        {
            "name": "清淡+甜+清淡油度",
            "flavor": "light",
            "tastes": ["want_sweet", "want_light"]
        },
        {
            "name": "重口+辣+咸+多肉", 
            "flavor": "heavy",
            "tastes": ["want_spicy", "want_salty", "want_meaty"]
        },
        {
            "name": "无特殊要求",
            "flavor": "none", 
            "tastes": ["no_special"]
        }
    ]
    
    for combo in combinations:
        print(f"\\n--- {combo['name']} ---")
        
        chatbot = ChatBot()
        state = chatbot.start_conversation()
        
        # 快速跳转到快乐模式
        responses = [["lunch"], ["takeaway"], ["normal"], ["no_spicy"], ["normal"], ["none"], ["happy"]]
        for resp in responses:
            state = chatbot.process_user_response(resp)
        
        # 选择整体口味强度
        state = chatbot.process_user_response([combo["flavor"]])
        print(f"整体口味: {combo['flavor']}")
        
        # 选择具体味道
        state = chatbot.process_user_response(combo["tastes"])
        print(f"具体味道: {combo['tastes']}")
        
        # 检查结果
        if state.get('status') == 'result':
            print(f"推荐: {state.get('recommended_dish', {}).get('name', 'None')}")
            
            context = chatbot.get_current_context()
            dimensions = context.get('dimensions', {})
            if dimensions:
                dim_summary = {k: v.get('value') for k, v in dimensions.items() if isinstance(v, dict)}
                print(f"维度设置: {dim_summary}")


if __name__ == "__main__":
    test_happy_mode_refined_flow()
    test_different_flavor_combinations()