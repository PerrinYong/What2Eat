"""
Dialogue State Machine

Based on the conversation flow design from the documentation.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Any, Callable, Union
from enum import Enum
from pathlib import Path
import json
from src.utils import debug, info, error


class QuestionType(Enum):
    """问题类型"""
    SINGLE_CHOICE = "single_choice"
    MULTI_CHOICE = "multi_choice"
    ACTION = "action"


@dataclass
class DialogueOption:
    """对话选项"""
    label: str  # 显示文本
    value: str  # 选项值
    set_values: Dict[str, Any] = None  # 设置的上下文值
    next_node: str = None  # 下一个节点
    
    def __post_init__(self):
        if self.set_values is None:
            self.set_values = {}


@dataclass
class DialogueNode:
    """对话节点"""
    id: str
    question: str
    question_type: QuestionType
    options: List[DialogueOption] = None
    on_submit: Dict[str, Any] = None  # 多选题的提交处理
    next_node: str = None  # 默认下一个节点
    action_handler: Callable = None  # 动作处理器
    
    def __post_init__(self):
        if self.options is None:
            self.options = []


class DialogueStateMachine:
    """对话状态机"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.nodes: Dict[str, DialogueNode] = {}
        self.current_node: str = ""
        self.start_node: str = ""
        self.end_node: str = ""
        self.context: Dict[str, Any] = {}
        
        if config:
            # 使用外部 JSON 配置初始化
            info("使用 JSON 配置初始化对话状态机")
            self._load_from_dict_instance(config)
        else:
            # 使用硬编码默认流程（兼容旧逻辑）
            info("使用内置默认流程初始化对话状态机")
            self._setup_default_flow()
    
    def _setup_default_flow(self):
        """设置默认的对话流程"""
        # 创建所有对话节点
        self._create_meal_type_node()
        self._create_place_node()
        self._create_fullness_node()
        self._create_spicy_taboo_node()
        self._create_greasy_taboo_node()
        self._create_ingredient_taboo_node()
        self._create_mode_node()
        self._create_flavor_preference_node()
        self._create_health_goal_node()
        self._create_time_pressure_node()
        self._create_explore_risk_node()
        self._create_run_scoring_node()
        
        self.start_node = "ask_meal_type"
        self.end_node = "run_scoring"
    
    @classmethod
    def load_from_json_file(cls, path: Union[str, Path]):
        """从 JSON 文件加载对话配置"""
        path = Path(path)
        debug(f"从文件加载对话配置: {path}")
        with path.open("r", encoding="utf-8") as f:
            config = json.load(f)
        return cls.load_from_dict(config)
    
    @classmethod
    def load_from_dict(cls, config: Dict[str, Any]):
        """
        从 dict 加载对话配置
        期望结构：
        {
            "start_node": "...",
            "end_node": "...",
            "nodes": [ { 节点配置 }, ... ]
        }
        """
        debug(f"加载对话配置: keys={list(config.keys())}")
        
        instance = cls()
        instance.nodes.clear()
        instance.context = {}
        
        instance.start_node = config.get("start_node", "")
        instance.end_node = config.get("end_node", "")
        
        for node_cfg in config.get("nodes", []):
            node_id = node_cfg["id"]
            question = node_cfg.get("question", "")
            qtype_str = node_cfg.get("question_type", "single_choice")
            
            try:
                question_type = QuestionType(qtype_str)
            except ValueError:
                error(f"未知的 question_type: {qtype_str}，默认使用 single_choice")
                question_type = QuestionType.SINGLE_CHOICE
            
            # 构建 options
            options: List[DialogueOption] = []
            for opt_cfg in node_cfg.get("options", []):
                option = DialogueOption(
                    label=opt_cfg["label"],
                    value=opt_cfg["value"],
                    set_values=opt_cfg.get("set_values") or {},
                    next_node=opt_cfg.get("next_node")
                )
                options.append(option)
            
            node = DialogueNode(
                id=node_id,
                question=question,
                question_type=question_type,
                options=options,
                on_submit=node_cfg.get("on_submit"),
                next_node=node_cfg.get("next_node"),
                # action_handler 在 ChatBot 里按 id 绑定，这里保持 None
                action_handler=None
            )
            
            instance.nodes[node_id] = node
            debug(f"创建节点: {node_id}, 类型: {question_type.value}, options={len(options)}")
        
        # 初始化 current_node
        instance.current_node = instance.start_node
        info(f"对话配置加载完成: start_node={instance.start_node}, end_node={instance.end_node}, 节点总数={len(instance.nodes)}")
        
        return instance
    
    def _load_from_dict_instance(self, config: Dict[str, Any]):
        """
        实例方法版本：从 dict 加载对话配置
        期望结构：
        {
            "start_node": "...",
            "end_node": "...",
            "nodes": [ { 节点配置 }, ... ]
        }
        """
        debug(f"加载对话配置: keys={list(config.keys())}")
        
        self.nodes.clear()
        self.context = {}
        
        self.start_node = config.get("start_node", "")
        self.end_node = config.get("end_node", "")
        
        for node_cfg in config.get("nodes", []):
            node_id = node_cfg["id"]
            question = node_cfg.get("question", "")
            qtype_str = node_cfg.get("question_type", "single_choice")
            
            try:
                question_type = QuestionType(qtype_str)
            except ValueError:
                error(f"未知的 question_type: {qtype_str}，默认使用 single_choice")
                question_type = QuestionType.SINGLE_CHOICE
            
            # 构建 options
            options: List[DialogueOption] = []
            for opt_cfg in node_cfg.get("options", []):
                option = DialogueOption(
                    label=opt_cfg["label"],
                    value=opt_cfg["value"],
                    set_values=opt_cfg.get("set_values") or {},
                    next_node=opt_cfg.get("next_node")
                )
                options.append(option)
            
            node = DialogueNode(
                id=node_id,
                question=question,
                question_type=question_type,
                options=options,
                on_submit=node_cfg.get("on_submit"),
                next_node=node_cfg.get("next_node"),
                # action_handler 在 ChatBot 里按 id 绑定，这里保持 None
                action_handler=None
            )
            
            self.nodes[node_id] = node
            debug(f"创建节点: {node_id}, 类型: {question_type.value}, options={len(options)}")
        
        # 初始化 current_node
        self.current_node = self.start_node
        info(f"对话配置加载完成: start_node={self.start_node}, end_node={self.end_node}, 节点总数={len(self.nodes)}")
    
    def _create_meal_type_node(self):
        """创建餐别选择节点"""
        options = [
            DialogueOption("🥐 早餐", "breakfast", {"meal_type": "breakfast"}, "ask_place"),
            DialogueOption("🍱 午餐", "lunch", {"meal_type": "lunch"}, "ask_place"),
            DialogueOption("🍲 晚餐", "dinner", {"meal_type": "dinner"}, "ask_place"),
            DialogueOption("🌙 宵夜", "late_night", {"meal_type": "late_night"}, "ask_place")
        ]
        
        self.nodes["ask_meal_type"] = DialogueNode(
            id="ask_meal_type",
            question="咱们现在是在决定哪一顿呢？",
            question_type=QuestionType.SINGLE_CHOICE,
            options=options
        )
    
    def _create_place_node(self):
        """创建用餐场所选择节点"""
        options = [
            DialogueOption("🏠 出去吃（堂食）", "dine_in", {"place": "dine_in"}, "ask_fullness"),
            DialogueOption("🚚 点外卖", "takeaway", {"place": "takeaway"}, "ask_fullness"), 
            DialogueOption("🍳 在家/公司自己做", "cook", {"place": "cook"}, "ask_fullness")
        ]
        
        self.nodes["ask_place"] = DialogueNode(
            id="ask_place",
            question="你打算怎么解决这一顿？",
            question_type=QuestionType.SINGLE_CHOICE,
            options=options
        )
    
    def _create_fullness_node(self):
        """创建饭量选择节点"""
        options = [
            DialogueOption("🥗 垫一垫肚子就好（清淡一点）", "light", {"fullness_level": "light"}, "ask_spicy_taboo"),
            DialogueOption("🍱 正常吃饱", "normal", {"fullness_level": "normal"}, "ask_spicy_taboo"),
            DialogueOption("🍚 今天想吃饱一点/扎实一点", "heavy", {"fullness_level": "heavy"}, "ask_spicy_taboo")
        ]
        
        self.nodes["ask_fullness"] = DialogueNode(
            id="ask_fullness", 
            question="这顿你想吃到什么程度？",
            question_type=QuestionType.SINGLE_CHOICE,
            options=options
        )
    
    def _create_spicy_taboo_node(self):
        """创建辣度禁忌节点"""
        options = [
            DialogueOption("🚫 不吃辣", "no_spicy"),
            DialogueOption("🌶️ 可以微辣，但别太辣", "no_too_spicy"),
            DialogueOption("✅ 辣无所谓", "no_limit")
        ]
        
        self.nodes["ask_spicy_taboo"] = DialogueNode(
            id="ask_spicy_taboo",
            question="关于「辣」，你有什么雷区吗？",
            question_type=QuestionType.MULTI_CHOICE,
            options=options,
            on_submit={
                "set_from_selection": [
                    {"value": "no_spicy", "set": {"taboos.no_spicy": True, "taboos.no_too_spicy": False}},
                    {"value": "no_too_spicy", "set": {"taboos.no_spicy": False, "taboos.no_too_spicy": True}},
                    {"value": "no_limit", "set": {"taboos.no_spicy": False, "taboos.no_too_spicy": False}}
                ],
                "default_set_if_none_selected": {
                    "taboos.no_spicy": False,
                    "taboos.no_too_spicy": False
                },
                "next": "ask_greasy_taboo"
            }
        )
    
    def _create_greasy_taboo_node(self):
        """创建油腻禁忌节点"""
        options = [
            DialogueOption("🧈 尽量别太油", "less_greasy", {"taboos.no_too_greasy": True}, "ask_ingredient_taboo"),
            DialogueOption("✅ 正常就行", "normal", {"taboos.no_too_greasy": False}, "ask_ingredient_taboo"),
            DialogueOption("✅ 无所谓", "no_limit", {"taboos.no_too_greasy": False}, "ask_ingredient_taboo")
        ]
        
        self.nodes["ask_greasy_taboo"] = DialogueNode(
            id="ask_greasy_taboo",
            question="今天「油腻程度」有什么要求吗？",
            question_type=QuestionType.SINGLE_CHOICE,
            options=options
        )
    
    def _create_ingredient_taboo_node(self):
        """创建食材禁忌节点"""
        options = [
            DialogueOption("🐄 牛肉", "no_beef"),
            DialogueOption("🐑 羊肉", "no_lamb"),
            DialogueOption("🐟 海鲜", "no_seafood"),
            DialogueOption("🥬 香菜", "no_coriander"),
            DialogueOption("🫘 动物内脏", "no_offal"),
            DialogueOption("✅ 目前没有", "none")
        ]
        
        self.nodes["ask_ingredient_taboo"] = DialogueNode(
            id="ask_ingredient_taboo",
            question="有没有「完全不吃」的东西？（可多选，没有就跳过）",
            question_type=QuestionType.MULTI_CHOICE,
            options=options,
            on_submit={
                "set_from_selection": [
                    {"value": "no_beef", "set": {"taboos.no_beef": True}},
                    {"value": "no_lamb", "set": {"taboos.no_lamb": True}},
                    {"value": "no_seafood", "set": {"taboos.no_seafood": True}},
                    {"value": "no_coriander", "set": {"taboos.no_coriander": True}},
                    {"value": "no_offal", "set": {"taboos.no_offal": True}},
                    {"value": "none", "set": {
                        "taboos.no_beef": False,
                        "taboos.no_lamb": False,
                        "taboos.no_seafood": False,
                        "taboos.no_coriander": False,
                        "taboos.no_offal": False
                    }}
                ],
                "default_set_if_none_selected": {
                    "taboos.no_beef": False,
                    "taboos.no_lamb": False, 
                    "taboos.no_seafood": False,
                    "taboos.no_coriander": False,
                    "taboos.no_offal": False
                },
                "next": "ask_mode"
            }
        )
    
    def _create_mode_node(self):
        """创建模式选择节点"""
        options = [
            DialogueOption("🔄 从你常吃的里面帮你随机（常吃模式）", "common", {"mode": "common"}, "run_scoring"),
            DialogueOption("😋 好吃优先，先吃爽再说（快乐模式）", "happy", {"mode": "happy"}, "ask_flavor_preference"),
            DialogueOption("🥗 健康一点，照顾身材（健康模式）", "health", {"mode": "health"}, "ask_health_goal"),
            DialogueOption("⚡ 快点解决就行（方便模式）", "convenient", {"mode": "convenient"}, "ask_time_pressure_optional"),
            DialogueOption("🎲 随便探索一下，试点新东西（探索模式）", "explore", {"mode": "explore"}, "ask_explore_risk_preference")
        ]
        
        self.nodes["ask_mode"] = DialogueNode(
            id="ask_mode",
            question="那我今天大概怎么帮你选？",
            question_type=QuestionType.SINGLE_CHOICE,
            options=options
        )
    
    def _create_flavor_preference_node(self):
        """创建口味偏好节点"""
        options = [
            DialogueOption("🌶️ 重口一点，咸香辣都可以", "heavy", {"flavor_preference": "heavy"}, "run_scoring"),
            DialogueOption("🥗 清淡一点，负担小一点", "light", {"flavor_preference": "light"}, "run_scoring"),
            DialogueOption("✅ 没要求，看你怎么搭", "none", {"flavor_preference": "none"}, "run_scoring")
        ]
        
        self.nodes["ask_flavor_preference"] = DialogueNode(
            id="ask_flavor_preference",
            question="今天想吃的整体口味偏哪一边？", 
            question_type=QuestionType.SINGLE_CHOICE,
            options=options
        )
    
    def _create_health_goal_node(self):
        """创建健康目标节点"""
        options = [
            DialogueOption("📉 想减脂一点，控制体重", "cut_fat", {"health_goal": "cut_fat"}, "run_scoring"),
            DialogueOption("⚖️ 保持现在这样就挺好", "maintain", {"health_goal": "maintain"}, "run_scoring"),
            DialogueOption("📈 想多长点肉肉 / 增肌一点", "gain", {"health_goal": "gain"}, "run_scoring")
        ]
        
        self.nodes["ask_health_goal"] = DialogueNode(
            id="ask_health_goal",
            question="那在「身材管理」这块，你最近更倾向哪种？",
            question_type=QuestionType.SINGLE_CHOICE,
            options=options
        )
    
    def _create_time_pressure_node(self):
        """创建时间压力节点"""
        options = [
            DialogueOption("⏰ 很赶时间，想越快越好", "very_hurry", {"time_pressure": "very_hurry"}, "run_scoring"),
            DialogueOption("✅ 还好，不太赶", "normal", {"time_pressure": "normal"}, "run_scoring")
        ]
        
        self.nodes["ask_time_pressure_optional"] = DialogueNode(
            id="ask_time_pressure_optional",
            question="这顿时间紧不紧？",
            question_type=QuestionType.SINGLE_CHOICE,
            options=options
        )
    
    def _create_explore_risk_node(self):
        """创建探索风险偏好节点"""
        options = [
            DialogueOption("🛡️ 多来点「稳的」，少踩雷（安全一点）", "safe", {"explore_risk_preference": "safe"}, "run_scoring"),
            DialogueOption("⚖️ 稍微新一点，安全和新鲜一半一半（折中）", "balanced", {"explore_risk_preference": "balanced"}, "run_scoring"),
            DialogueOption("🎯 尽量试没吃过的，就想冒险（敢尝新）", "adventurous", {"explore_risk_preference": "adventurous"}, "run_scoring")
        ]
        
        self.nodes["ask_explore_risk_preference"] = DialogueNode(
            id="ask_explore_risk_preference",
            question="探索一下可以～那你今天想：",
            question_type=QuestionType.SINGLE_CHOICE,
            options=options
        )
    
    def _create_run_scoring_node(self):
        """创建执行评分节点"""
        self.nodes["run_scoring"] = DialogueNode(
            id="run_scoring",
            question="正在为您推荐合适的菜品...",
            question_type=QuestionType.ACTION,
            action_handler=self._handle_scoring_action
        )
    
    def _handle_scoring_action(self):
        """处理评分动作"""
        # 这个会在ChatBot中被重写
        pass
    
    def start_conversation(self) -> DialogueNode:
        """开始对话"""
        self.current_node = self.start_node
        self.context = {}
        return self.get_current_node()
    
    def get_current_node(self) -> Optional[DialogueNode]:
        """获取当前节点"""
        return self.nodes.get(self.current_node)
    
    def process_user_input(self, selected_values: List[str]) -> Optional[DialogueNode]:
        """
        处理用户输入
        
        Args:
            selected_values: 用户选择的值列表
            
        Returns:
            下一个对话节点，如果结束则返回None
        """
        debug(f"状态机处理用户输入: {selected_values}")
        
        current = self.get_current_node()
        if not current:
            debug("当前节点为None")
            return None
        
        debug(f"当前节点: {current.id}, 类型: {current.question_type.value}")
        
        if current.question_type == QuestionType.SINGLE_CHOICE:
            debug("处理单选类型节点")
            return self._process_single_choice(current, selected_values)
        elif current.question_type == QuestionType.MULTI_CHOICE:
            debug("处理多选类型节点")
            return self._process_multi_choice(current, selected_values)
        elif current.question_type == QuestionType.ACTION:
            debug("处理动作类型节点")
            result = self._process_action(current)
            # 动作节点执行完成后设置为结束状态
            self.current_node = self.end_node
            debug(f"动作处理完成，设置current_node为end_node: {self.end_node}")
            return result
        
        debug("未知的问题类型")
        return None
    
    def _process_single_choice(self, node: DialogueNode, selected_values: List[str]) -> Optional[DialogueNode]:
        """处理单选"""
        if not selected_values:
            debug("用户没有选择任何选项")
            return node  # 没选择就返回当前节点
        
        selected_value = selected_values[0]
        debug(f"用户选择了单选项: {selected_value}")
        
        # 查找匹配的选项
        for option in node.options:
            if option.value == selected_value:
                debug(f"找到匹配的选项: {option.label}")
                
                # 设置上下文值
                for key, value in option.set_values.items():
                    debug(f"设置上下文: {key} = {value}")
                    self._set_context_value(key, value)
                
                # 移动到下一个节点
                debug(f"从节点 {self.current_node} 移动到 {option.next_node}")
                self.current_node = option.next_node
                next_node = self.get_current_node()
                debug(f"下一个节点: {next_node.id if next_node else 'None'}")
                return next_node
        
        debug(f"找不到匹配的选项 {selected_value}")
        return node  # 找不到匹配选项时返回当前节点
    
    def _process_multi_choice(self, node: DialogueNode, selected_values: List[str]) -> Optional[DialogueNode]:
        """处理多选"""
        debug(f"处理多选节点: {node.id}, 选择值: {selected_values}")
        
        # 1) 先应用每个被选中 option 的 set_values
        if selected_values:
            selected_set = set(selected_values)
            for opt in node.options:
                if opt.value in selected_set and opt.set_values:
                    debug(f"多选项 {opt.value} 应用 set_values: {opt.set_values}")
                    for key, value in opt.set_values.items():
                        self._set_context_value(key, value)
        
        # 2) 再应用 on_submit 配置（用于复杂规则 / 默认值）
        if not node.on_submit:
            debug("多选节点没有on_submit配置")
            return None
        
        # 处理选择的值
        for selection_rule in node.on_submit.get("set_from_selection", []):
            if selection_rule["value"] in selected_values:
                debug(f"应用选择规则: {selection_rule['value']}")
                for key, value in selection_rule["set"].items():
                    debug(f"设置上下文: {key} = {value}")
                    self._set_context_value(key, value)
        
        # 如果没有选择任何值，使用默认值
        if not selected_values:
            defaults = node.on_submit.get("default_set_if_none_selected", {})
            debug(f"使用默认值: {defaults}")
            for key, value in defaults.items():
                debug(f"设置默认上下文: {key} = {value}")
                self._set_context_value(key, value)
        
        # 移动到下一个节点
        next_node_id = node.on_submit.get("next")
        if next_node_id:
            debug(f"从多选节点 {self.current_node} 移动到 {next_node_id}")
            self.current_node = next_node_id
            next_node = self.get_current_node()
            debug(f"多选处理后下一个节点: {next_node.id if next_node else 'None'}")
            return next_node
        
        debug("多选节点没有配置next节点")
        return None
    
    def _process_action(self, node: DialogueNode) -> Optional[DialogueNode]:
        """处理动作"""
        debug(f"处理动作节点: {node.id}")
        
        if node.action_handler:
            debug("执行动作处理器")
            node.action_handler()
            debug("动作处理器执行完成")
        else:
            debug("没有动作处理器")
        
        # 动作节点通常是结束节点
        debug("动作节点处理完成，返回None表示结束")
        return None
    
    def _set_context_value(self, key: str, value: Any):
        """设置上下文值，支持嵌套key（如 taboos.no_spicy）和列表追加操作"""
        if '.' in key:
            parts = key.split('.')
            current = self.context
            
            # 创建嵌套结构
            for part in parts[:-1]:
                if part not in current:
                    current[part] = {}
                current = current[part]
            
            leaf_key = parts[-1]
        else:
            current = self.context
            leaf_key = key
        
        # 支持列表追加操作：{"__op__": "append", "value": xxx}
        if isinstance(value, dict) and value.get("__op__") == "append":
            v = value.get("value")
            lst = current.get(leaf_key)
            if not isinstance(lst, list):
                lst = []
            lst.append(v)
            current[leaf_key] = lst
            debug(f"列表追加操作: {key} += {v}, 结果: {lst}")
        else:
            # 直接赋值
            current[leaf_key] = value
    
    def is_finished(self) -> bool:
        """检查对话是否结束"""
        finished = self.current_node == self.end_node or self.current_node is None or self.current_node == ""
        debug(f"检查对话是否结束: current_node={self.current_node}, end_node={self.end_node}, finished={finished}")
        return finished
    
    def get_context(self) -> Dict[str, Any]:
        """获取收集到的上下文"""
        return self.context.copy()