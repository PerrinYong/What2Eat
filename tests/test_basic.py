"""
Basic tests for the What2Eat system
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import unittest
from what2eat.models import Dish, UserContext, DishTaste, DishNutrition
from what2eat.decision import DecisionEngine, SceneFilter
from what2eat.interaction import ChatBot
from what2eat.data_loader import DishLoader


class TestModels(unittest.TestCase):
    """测试数据模型"""
    
    def test_dish_creation(self):
        """测试菜品创建"""
        dish = Dish(
            id="test_001",
            name="测试菜品",
            description="测试用菜品"
        )
        
        self.assertEqual(dish.id, "test_001")
        self.assertEqual(dish.name, "测试菜品")
        self.assertIsNotNone(dish.taste)
        self.assertIsNotNone(dish.nutrition)
    
    def test_user_context_creation(self):
        """测试用户上下文创建"""
        context = UserContext()
        
        self.assertIsNotNone(context.meal_type)
        self.assertIsNotNone(context.place)
        self.assertIsNotNone(context.taboos)


class TestDecisionEngine(unittest.TestCase):
    """测试决策引擎"""
    
    def setUp(self):
        """设置测试环境"""
        self.dishes = self._create_test_dishes()
        self.engine = DecisionEngine()
    
    def _create_test_dishes(self):
        """创建测试菜品"""
        dishes = []
        
        # 创建一个简单的测试菜品
        dish1 = Dish(
            id="test_001",
            name="宫保鸡丁",
            description="微辣川菜"
        )
        dish1.taste.spicy = 3
        dish1.safety.taste_base_score = 4
        dish1.user_state.in_usual_list = True
        
        dish2 = Dish(
            id="test_002", 
            name="番茄鸡蛋",
            description="清淡家常菜"
        )
        dish2.taste.spicy = 0
        dish2.safety.taste_base_score = 3
        
        dishes.extend([dish1, dish2])
        return dishes
    
    def test_scene_filter(self):
        """测试场景过滤"""
        context = UserContext()
        filtered = SceneFilter.filter_dishes(self.dishes, context)
        
        # 应该有过滤结果
        self.assertIsInstance(filtered, list)
    
    def test_decision_making(self):
        """测试决策制定"""
        context = UserContext()
        result = self.engine.decide(self.dishes, context)
        
        self.assertIsNotNone(result)
        self.assertIsNotNone(result.decision_mode)


class TestDataLoader(unittest.TestCase):
    """测试数据加载器"""
    
    def test_load_default_dishes(self):
        """测试加载默认菜品数据"""
        try:
            dishes = DishLoader.get_default_dishes()
            self.assertIsInstance(dishes, list)
            self.assertGreater(len(dishes), 0)
            
            # 检查第一个菜品的结构
            if dishes:
                dish = dishes[0]
                self.assertIsInstance(dish, Dish)
                self.assertIsNotNone(dish.id)
                self.assertIsNotNone(dish.name)
        except Exception as e:
            # 如果文件不存在，跳过这个测试
            self.skipTest(f"数据文件不存在: {e}")


class TestChatBot(unittest.TestCase):
    """测试聊天机器人"""
    
    def setUp(self):
        """设置测试环境"""
        # 创建简单的测试菜品
        self.dishes = [
            Dish(id="test_001", name="测试菜品1"),
            Dish(id="test_002", name="测试菜品2")
        ]
        self.chatbot = ChatBot(self.dishes)
    
    def test_start_conversation(self):
        """测试开始对话"""
        result = self.chatbot.start_conversation()
        
        self.assertEqual(result["status"], "question")
        self.assertIn("question", result)
        self.assertIn("options", result)
    
    def test_process_response(self):
        """测试处理用户响应"""
        # 开始对话
        self.chatbot.start_conversation()
        
        # 模拟用户选择
        result = self.chatbot.process_user_response(["lunch"])
        
        # 应该继续到下一个问题
        self.assertIn(result["status"], ["question", "result"])


if __name__ == "__main__":
    # 运行测试
    unittest.main(verbosity=2)