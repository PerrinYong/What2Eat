"""
测试命令行界面的快乐模式多选功能

模拟用户输入，直接到达快乐模式的多选环节进行测试
"""

import os
import sys

# 添加项目目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from src.interaction.chatbot import ChatBot


def test_cli_multi_choice():
    """模拟命令行多选测试"""
    print("=== 测试命令行快乐模式多选功能 ===\n")
    
    chatbot = ChatBot()
    
    # 快速跳转到快乐模式
    state = chatbot.start_conversation()
    responses = [["lunch"], ["takeaway"], ["normal"], ["no_too_spicy"], ["normal"], ["none"], ["happy"]]
    
    for resp in responses:
        state = chatbot.process_user_response(resp)
    
    # 现在应该在快乐模式的第一题：口味偏好单选
    print(f"🤖 {state['question']}")
    print()
    for i, option in enumerate(state['options'], 1):
        print(f"  {i}. {option['label']}")
    print()
    
    # 模拟用户选择"重口一点"
    print("👤 用户输入: 1  (重口一点，咸香辣都可以)")
    state = chatbot.process_user_response(["heavy"])
    print()
    
    # 现在应该是多选题
    print(f"🤖 {state['question']}")
    print()
    for i, option in enumerate(state['options'], 1):
        print(f"  {i}. {option['label']}")
    print()
    print("💡 提示: 可以选择多个选项，用逗号分隔（如: 1,3,5），或直接按Enter跳过")
    print("          如果只选一个，直接输入数字即可（如: 2）")
    print()
    
    # 测试多种输入方式
    test_inputs = [
        ("1", "单选：想吃点辣的"),
        ("1,4", "多选：想吃点辣的 + 咸香一点"),
        ("1,4,5", "多选：想吃点辣的 + 咸香一点 + 多点肉"),
        ("", "跳过：没有特别要求")
    ]
    
    for user_input, description in test_inputs:
        print(f"📝 测试输入: '{user_input}' ({description})")
        
        # 重新回到多选题状态
        chatbot_test = ChatBot()
        test_state = chatbot_test.start_conversation()
        for resp in responses:
            test_state = chatbot_test.process_user_response(resp)
        test_state = chatbot_test.process_user_response(["heavy"])  # 选择重口
        
        # 模拟命令行解析逻辑
        try:
            if not user_input.strip():
                # 空输入，跳过
                selected_values = []
                print(f"   解析结果: 跳过 (selected_values={selected_values})")
            else:
                # 解析逗号分隔的数字
                indices = [int(x.strip()) for x in user_input.split(',')]
                selected_values = []
                options = test_state['options']
                
                for idx in indices:
                    if 1 <= idx <= len(options):
                        selected_values.append(options[idx - 1]['value'])
                    else:
                        raise ValueError(f"选项 {idx} 不存在")
                
                print(f"   解析结果: {selected_values}")
            
            # 发送到聊天机器人
            result_state = chatbot_test.process_user_response(selected_values)
            
            if result_state.get('status') == 'result':
                print(f"   ✅ 成功推荐: {result_state.get('recommended_dish', {}).get('name', 'None')}")
                
                # 检查设置的维度
                context = chatbot_test.get_current_context()
                dimensions = context.get('dimensions', {})
                if dimensions:
                    print(f"   📊 维度设置: {[(k, v.get('value')) for k, v in dimensions.items() if isinstance(v, dict)]}")
            else:
                print(f"   ❌ 状态异常: {result_state.get('status')}")
                
        except Exception as e:
            print(f"   ❌ 解析失败: {e}")
        
        print()


if __name__ == "__main__":
    test_cli_multi_choice()