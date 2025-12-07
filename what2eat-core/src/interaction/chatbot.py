"""
ChatBot Interface

Main chatbot class that integrates state machine with decision engine.
"""

import json
from pathlib import Path
from typing import List, Optional, Dict, Any, Callable
from src.models import UserContext, DecisionResult, Dish
from src.decision import DecisionEngine
from src.interaction.state_machine import DialogueStateMachine, DialogueNode, QuestionType
from src.utils import debug, info, error


class ChatBot:
    """聊天机器人主类"""
    
    def __init__(self, 
                 dish_provider: Optional[Callable[[UserContext], List[Dish]]] = None,
                 decision_engine: Optional[DecisionEngine] = None,
                 dialogue_config: Optional[Dict[str, Any]] = None):
        """
        初始化ChatBot
        
        Args:
            dish_provider: 菜品数据提供者（可选），接收UserContext返回List[Dish]，不传则使用默认加载器
            decision_engine: 决策引擎（可选），不传则创建默认实例
            dialogue_config: 对话流程配置（可选），不传则使用默认维度配置文件
        """
        info("初始化ChatBot")
        
        self.dish_provider = dish_provider
        self.decision_engine = decision_engine if decision_engine else DecisionEngine()
        
        # 如果没有提供配置，使用默认的维度配置文件
        if dialogue_config is None:
            dialogue_config = self._load_default_config()
        
        self.state_machine = DialogueStateMachine(config=dialogue_config)
        self.current_result: Optional[DecisionResult] = None
        
        debug("决策引擎和状态机初始化完成")
        debug(f"状态机包含的节点: {list(self.state_machine.nodes.keys())}")
        
        # 重写状态机中run_scoring节点的动作处理器
        if "run_scoring" in self.state_machine.nodes:
            self.state_machine.nodes["run_scoring"].action_handler = self._handle_scoring_action
            debug("状态机评分处理器绑定完成")
        else:
            error("找不到run_scoring节点")
            error(f"可用节点列表: {list(self.state_machine.nodes.keys())}")
    
    def _load_default_config(self) -> Dict[str, Any]:
        """加载默认的对话配置文件"""
        try:
            # 尝试加载维度版配置文件
            config_path = Path(__file__).parent.parent.parent / "configs" / "dialogue_flow_dimension_v1.json"
            info(f"加载默认配置文件: {config_path}")
            
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            debug("成功加载维度配置文件")
            return config
            
        except Exception as e:
            error(f"加载默认配置文件失败: {e}")
            info("回退到硬编码默认流程")
            return None  # 回退到硬编码流程
    
    def start_conversation(self) -> Dict[str, Any]:
        """
        开始对话
        
        Returns:
            当前对话状态的字典表示
        """
        info("开始新的对话会话")
        node = self.state_machine.start_conversation()
        debug(f"初始对话状态: {node.question_type.value if node else 'unknown'}")
        return self._node_to_dict(node)
    
    def process_user_response(self, selected_values: List[str]) -> Dict[str, Any]:
        """
        处理用户响应
        
        Args:
            selected_values: 用户选择的选项值列表
            
        Returns:
            对话状态或决策结果
        """
        debug(f"处理用户响应: {selected_values}")
        
        next_node = self.state_machine.process_user_input(selected_values)
        debug(f"状态机转换到: {next_node.question_type.value if next_node and hasattr(next_node, 'question_type') else 'unknown'}")
        
        # 如果返回的是ACTION节点，立即执行它
        if next_node and next_node.question_type == QuestionType.ACTION:
            debug(f"检测到ACTION节点: {next_node.id}，立即执行")
            if next_node.action_handler:
                debug("执行ACTION节点的处理器")
                next_node.action_handler()
                debug("ACTION节点处理器执行完成")
            else:
                error("ACTION节点没有绑定处理器")
            
            # 执行完ACTION后，将状态设置为结束
            self.state_machine.current_node = self.state_machine.end_node
            debug("ACTION执行完成，设置对话为结束状态")
        
        if self.state_machine.is_finished():
            # 对话结束，返回决策结果
            info("对话流程完成，返回决策结果")
            return self._result_to_dict()
        elif next_node:
            # 继续对话
            debug("继续对话流程")
            return self._node_to_dict(next_node)
        else:
            # 出错或结束
            error("对话流程出错")
            return {"status": "error", "message": "对话流程出错"}
    
    def _handle_scoring_action(self):
        """处理评分动作"""
        debug("开始处理评分动作")
        
        # 将收集的上下文转换为UserContext对象
        context_data = self.state_machine.get_context()
        debug(f"获取状态机上下文: {context_data}")
        
        try:
            user_context = self._context_data_to_user_context(context_data)
            debug(f"转换为UserContext: mode={user_context.mode.value}")
            
            # 动态获取菜品数据
            dishes = self._get_dishes(user_context)
            debug(f"获取到菜品数量: {len(dishes)}")
            
            self.current_result = self.decision_engine.decide(dishes, user_context)
            info(f"决策完成: {self.current_result.recommended_dish.name if self.current_result.recommended_dish else 'None'}")
            
        except Exception as e:
            error(f"决策过程出错: {e}")
            # 创建一个默认的错误结果
            self.current_result = DecisionResult(
                recommended_dish=None,
                alternative_dishes=[],
                decision_mode="error",
                reasoning=f"处理过程中出现错误: {str(e)}"
            )
    
    def _context_data_to_user_context(self, context_data: Dict[str, Any]) -> UserContext:
        """将上下文数据转换为UserContext对象"""
        debug(f"转换上下文数据: {context_data}")
        
        # 保留所有字段，包括 dimensions
        processed_data = dict(context_data)

        # 补默认值
        processed_data.setdefault('meal_type', 'lunch')
        processed_data.setdefault('place', 'takeaway')
        processed_data.setdefault('fullness_level', 'normal')
        processed_data.setdefault('flavor_preference', 'none')
        processed_data.setdefault('mode', 'happy')
        processed_data.setdefault('health_goal', 'maintain')
        processed_data.setdefault('time_pressure', 'normal')
        processed_data.setdefault('explore_risk_preference', 'balanced')
        processed_data.setdefault('taboos', context_data.get('taboos', {}))
        processed_data.setdefault('dimensions', context_data.get('dimensions', {}))
        processed_data.setdefault('extra', context_data.get('extra', {}))
        
        debug(f"处理后的数据: {processed_data}")
        
        user_context = UserContext.from_dict(processed_data)
        debug(f"创建UserContext成功, 模式: {user_context.mode.value}, dimensions: {list(user_context.dimensions.keys())}")
        
        return user_context
    
    def _get_dishes(self, user_context: UserContext) -> List[Dish]:
        """获取菜品数据"""
        debug("开始获取菜品数据")
        
        if self.dish_provider:
            debug("使用自定义菜品提供者")
            dishes = self.dish_provider(user_context)
        else:
            debug("使用默认菜品加载器")
            # 导入DishLoader并使用默认数据
            from src.data_loader import DishLoader
            dishes = DishLoader.get_default_dishes()
        
        info(f"获取菜品数据完成: {len(dishes)} 道菜品")
        return dishes
    
    def _node_to_dict(self, node: DialogueNode) -> Dict[str, Any]:
        """将对话节点转换为字典"""
        if not node:
            error("收到无效的对话节点")
            return {"status": "error", "message": "无效的对话节点"}
        
        debug(f"转换对话节点: {node.id}, 类型: {node.question_type.value}")
        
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
        debug(f"_result_to_dict被调用, current_result是否为None: {self.current_result is None}")
        
        if not self.current_result:
            error("current_result为None，动作处理器可能没有被正确执行")
            return {"status": "error", "message": "没有生成决策结果"}
        
        debug(f"准备返回决策结果，推荐菜品: {self.current_result.recommended_dish.name if self.current_result.recommended_dish else 'None'}")
        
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
        
        # 如果是健康模式，添加详细的健康推荐信息
        if (self.current_result.decision_mode == "health" and 
            self.current_result.health_recommendations):
            result["health_recommendations"] = self.current_result.health_recommendations
            debug("添加健康推荐信息到返回结果")
        
        return result
    
    def regenerate_recommendations(self) -> Dict[str, Any]:
        """重新生成推荐（换一批）"""
        if not self.state_machine.is_finished():
            return {"status": "error", "message": "对话还未完成"}
        
        # 重新获取菜品数据并清除显示状态
        context_data = self.state_machine.get_context()
        user_context = self._context_data_to_user_context(context_data)
        dishes = self._get_dishes(user_context)
        
        # 清除本轮已显示状态
        for dish in dishes:
            dish.user_state.shown_this_session = False
        
        # 重新执行决策
        self._handle_scoring_action()
        return self._result_to_dict()
    
    def get_current_context(self) -> Dict[str, Any]:
        """获取当前收集的上下文信息"""
        return self.state_machine.get_context()