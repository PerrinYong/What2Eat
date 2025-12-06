"""
测试使用JSON配置的状态机

验证ChatBot是否能正确加载和使用维度配置文件
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.interaction.chatbot import ChatBot


def test_json_config_chatbot():
    """测试使用JSON配置的聊天机器人"""
    print("=== 测试JSON配置聊天机器人 ===")
    
    try:
        # 直接创建ChatBot，应该自动加载维度配置文件
        chatbot = ChatBot()
        print("✅ ChatBot创建成功，自动加载了维度配置文件")
        
        # 检查状态机节点
        nodes = list(chatbot.state_machine.nodes.keys())
        print(f"状态机节点数量: {len(nodes)}")
        print(f"开始节点: {chatbot.state_machine.start_node}")
        print(f"结束节点: {chatbot.state_machine.end_node}")
        
        # 验证是否包含维度相关节点
        dimension_nodes = [node for node in nodes if 'preference' in node or 'spicy' in node or 'oil' in node]
        print(f"维度相关节点: {dimension_nodes}")
        
        # 模拟完整对话流程
        print("\n=== 模拟完整对话流程 ===")
        
        # 开始对话
        state = chatbot.start_conversation()
        print(f"Q: {state['question']}")
        print(f"选项: {[opt['label'] for opt in state['options']]}")
        
        # 选择午餐
        state = chatbot.process_user_response(["lunch"])
        if state.get('status') == 'question':
            print(f"\nQ: {state['question']}")
            print(f"选项: {[opt['label'] for opt in state['options']]}")
        
        # 选择外卖
        state = chatbot.process_user_response(["takeaway"])
        if state.get('status') == 'question':
            print(f"\nQ: {state['question']}")
            print(f"选项: {[opt['label'] for opt in state['options']]}")
        
        # 选择饭量
        state = chatbot.process_user_response(["normal"])
        if state.get('status') == 'question':
            print(f"\nQ: {state['question']}")
            print(f"选项: {[opt['label'] for opt in state['options']]}")
        
        # 选择辣度禁忌（多选）
        state = chatbot.process_user_response(["no_spicy"])
        if state.get('status') == 'question':
            print(f"\nQ: {state['question']}")
            print(f"选项: {[opt['label'] for opt in state['options']]}")
        
        # 选择油腻程度
        state = chatbot.process_user_response(["less_greasy"])
        if state.get('status') == 'question':
            print(f"\nQ: {state['question']}")
            print(f"选项: {[opt['label'] for opt in state['options']]}")
        
        # 选择食材禁忌
        state = chatbot.process_user_response(["none"])
        if state.get('status') == 'question':
            print(f"\nQ: {state['question']}")
            print(f"选项: {[opt['label'] for opt in state['options']]}")
        
        # 选择快乐模式
        state = chatbot.process_user_response(["happy"])
        if state.get('status') == 'question':
            print(f"\nQ: {state['question']}")
            print(f"选项: {[opt['label'] for opt in state['options']]}")
        
        # 选择口味偏好，触发推荐
        result = chatbot.process_user_response(["heavy"])
        
        if result and result.get('status') == 'result':
            print(f"\n✅ 成功获得推荐结果")
            print(f"推荐菜品: {result.get('recommended_dish', {}).get('name', '无')}")
            print(f"推荐理由: {result.get('reasoning', '无')}")
            
            # 检查上下文
            context = chatbot.get_current_context()
            print(f"\n收集的上下文信息:")
            for key, value in context.items():
                if isinstance(value, dict):
                    print(f"  {key}: {dict(value)}")
                else:
                    print(f"  {key}: {value}")
        else:
            print(f"\n❌ 未获得预期的推荐结果")
            print(f"实际结果: {result}")
            
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()


def test_dimension_flow():
    """测试维度对话流程"""
    print("\n=== 测试维度对话流程 ===")
    
    try:
        chatbot = ChatBot()
        
        # 模拟维度对话流程
        print("模拟维度配置流程...")
        
        # 开始 -> 午餐 -> 外卖 -> 饱腹程度 -> 辣度禁忌 -> 油腻程度 -> 食材禁忌 -> 健康模式 -> 健康目标
        steps = [
            (["lunch"], "选择午餐"),
            (["takeaway"], "选择外卖"),
            (["normal"], "选择正常饭量"),
            (["no_spicy"], "选择不吃辣"),
            (["less_greasy"], "选择少油"),
            (["none"], "无食材禁忌"),
            (["health"], "选择健康模式"),
            (["cut_fat"], "选择减脂目标")
        ]
        
        state = chatbot.start_conversation()
        
        for step_input, step_desc in steps:
            print(f"执行: {step_desc}")
            state = chatbot.process_user_response(step_input)
            
            if state is None:
                print("对话意外结束")
                break
                
            if state.get('status') == 'result':
                print("✅ 获得推荐结果，对话完成")
                break
            elif state.get('status') == 'question':
                continue
            else:
                print(f"未知状态: {state.get('status')}")
                break
        
        # 检查最终上下文
        context = chatbot.get_current_context()
        print(f"\n最终收集的上下文:")
        for key, value in context.items():
            print(f"  {key}: {value}")
            
    except Exception as e:
        print(f"❌ 维度流程测试失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_json_config_chatbot()
    test_dimension_flow()