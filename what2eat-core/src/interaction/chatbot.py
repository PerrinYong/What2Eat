"""
ChatBot Interface

Main chatbot class that integrates state machine with decision engine.
"""

from typing import List, Optional, Dict, Any
from src.models import UserContext, DecisionResult, Dish
from src.decision import DecisionEngine
from src.interaction.state_machine import DialogueStateMachine, DialogueNode


class ChatBot:
    """聊天机器人主类"""
    
    def __init__(self, dishes: List[Dish]):
        """
        初始化ChatBot
        
        Args:
            dishes: 可选菜品列表
        """
        self.dishes = dishes
        self.decision_engine = DecisionEngine()
        self.state_machine = DialogueStateMachine()
        self.current_result: Optional[DecisionResult] = None
        
        # 重写状态机的评分处理器
        self.state_machine._handle_scoring_action = self._handle_scoring_action
    
    def start_conversation(self) -> Dict[str, Any]:
        """
        开始对话
        
        Returns:
            当前对话状态的字典表示
        """
        node = self.state_machine.start_conversation()
        return self._node_to_dict(node)
    
    def process_user_response(self, selected_values: List[str]) -> Dict[str, Any]:
        """
        处理用户响应
        
        Args:
            selected_values: 用户选择的选项值列表
            
        Returns:
            对话状态或决策结果
        """
        next_node = self.state_machine.process_user_input(selected_values)
        
        if self.state_machine.is_finished():
            # 对话结束，返回决策结果
            return self._result_to_dict()
        elif next_node:
            # 继续对话
            return self._node_to_dict(next_node)
        else:
            # 出错或结束
            return {"status": "error", "message": "对话流程出错"}
    
    def _handle_scoring_action(self):
        """处理评分动作"""
        # 将收集的上下文转换为UserContext对象
        context_data = self.state_machine.get_context()
        
        try:
            user_context = self._context_data_to_user_context(context_data)
            self.current_result = self.decision_engine.decide(self.dishes, user_context)
        except Exception as e:
            print(f"决策过程出错: {e}")
            # 创建一个默认的错误结果
            self.current_result = DecisionResult(
                recommended_dish=None,
                alternative_dishes=[],
                decision_mode="error",
                reasoning=f"处理过程中出现错误: {str(e)}"
            )
    
    def _context_data_to_user_context(self, context_data: Dict[str, Any]) -> UserContext:
        """将上下文数据转换为UserContext对象"""
        # 处理默认值
        processed_data = {
            'meal_type': context_data.get('meal_type', 'lunch'),
            'place': context_data.get('place', 'takeaway'),
            'fullness_level': context_data.get('fullness_level', 'normal'),
            'flavor_preference': context_data.get('flavor_preference', 'none'),
            'mode': context_data.get('mode', 'happy'),
            'health_goal': context_data.get('health_goal', 'maintain'),
            'time_pressure': context_data.get('time_pressure', 'normal'),
            'explore_risk_preference': context_data.get('explore_risk_preference', 'balanced'),
            'taboos': context_data.get('taboos', {})
        }
        
        return UserContext.from_dict(processed_data)
    
    def _node_to_dict(self, node: DialogueNode) -> Dict[str, Any]:
        """将对话节点转换为字典"""
        if not node:
            return {"status": "error", "message": "无效的对话节点"}
        
        return {
            "status": "question",
            "node_id": node.id,
            "question": node.question,
            "question_type": node.question_type.value,
            "options": [
                {
                    "label": opt.label,
                    "value": opt.value
                } for opt in node.options
            ]
        }
    
    def _result_to_dict(self) -> Dict[str, Any]:
        """将决策结果转换为字典"""
        if not self.current_result:
            return {"status": "error", "message": "没有生成决策结果"}
        
        result = {
            "status": "result",
            "decision_mode": self.current_result.decision_mode,
            "reasoning": self.current_result.reasoning
        }
        
        if self.current_result.recommended_dish:
            result["recommended_dish"] = {
                "id": self.current_result.recommended_dish.id,
                "name": self.current_result.recommended_dish.name,
                "description": self.current_result.recommended_dish.description,
                "cuisine": self.current_result.recommended_dish.cuisine,
                "category": self.current_result.recommended_dish.category
            }
        else:
            result["recommended_dish"] = None
        
        result["alternative_dishes"] = []
        for dish in self.current_result.alternative_dishes:
            result["alternative_dishes"].append({
                "id": dish.id,
                "name": dish.name,
                "description": dish.description,
                "cuisine": dish.cuisine,
                "category": dish.category
            })
        
        return result
    
    def regenerate_recommendations(self) -> Dict[str, Any]:
        """重新生成推荐（换一批）"""
        if not self.state_machine.is_finished():
            return {"status": "error", "message": "对话还未完成"}
        
        # 清除本轮已显示状态
        for dish in self.dishes:
            dish.user_state.shown_this_session = False
        
        # 重新执行决策
        self._handle_scoring_action()
        return self._result_to_dict()
    
    def get_current_context(self) -> Dict[str, Any]:
        """获取当前收集的上下文信息"""
        return self.state_machine.get_context()