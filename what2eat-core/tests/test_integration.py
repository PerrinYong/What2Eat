"""
Integration tests for the complete What2Eat system

End-to-end tests covering the full workflow
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import json
import time
from src.models.decision import DecisionResult


@pytest.mark.integration
class TestEndToEndWorkflow:
    """端到端工作流测试"""
    
    @pytest.fixture
    def complete_mock_data(self):
        """完整的模拟数据"""
        from src.models import Dish, UserContext, DecisionMode
        from src.models.dish import DishTaste, DishNutrition, DishSafety
        
        dishes = []
        for i in range(5):
            dish = Dish(
                id=f"e2e_{i}",
                name=f"端到端测试菜品{i}",
                taste=DishTaste(sour=2, sweet=2, bitter=1, spicy=2, salty=2),
                nutrition=DishNutrition(calorie_level=3, protein_level=3),
                safety=DishSafety(taste_base_score=3.5, risk_level=2)
            )
            dishes.append(dish)
            
        context = UserContext(mode=DecisionMode.COMMON)
        
        return {"dishes": dishes, "context": context}
        
    def test_full_system_workflow(self, complete_mock_data):
        """测试完整系统工作流"""
        from src.decision import DecisionEngine
        from src.decision.scoring import ScorerFactory
        from src.models.decision import DecisionResult
        
        dishes = complete_mock_data["dishes"]
        context = complete_mock_data["context"]
        
        # 1. 创建决策引擎
        engine = DecisionEngine()
        
        # 2. 执行决策
        result = engine.decide(dishes, context)
        
        # 3. 验证结果
        assert isinstance(result, DecisionResult)
        assert result.decision_mode == context.mode.value
        
        # 4. 检查推荐结果
        if result.recommended_dish:
            assert result.recommended_dish in dishes
            
    def test_chatbot_to_decision_workflow(self, complete_mock_data):
        """测试从聊天机器人到决策的完整流程"""
        from src.interaction.chatbot import ChatBot
        from src.decision import DecisionEngine
        
        dishes = complete_mock_data["dishes"]
        
        # 模拟聊天机器人配置
        mock_config = {
            "start_node": "ask_meal_type",
            "end_node": "run_scoring",
            "nodes": [
                {
                    "id": "ask_meal_type",
                    "question": "现在是哪一顿？",
                    "options": [
                        {"label": "早餐", "value": "breakfast"},
                        {"label": "午餐", "value": "lunch"},
                        {"label": "晚餐", "value": "dinner"}
                    ],
                    "next_node": "ask_place"
                },
                {
                    "id": "ask_place",
                    "question": "怎么解决这一顿？",
                    "options": [
                        {"label": "堂食", "value": "dine_in"},
                        {"label": "外卖", "value": "takeaway"},
                        {"label": "自己做", "value": "cook"}
                    ],
                    "next_node": "ask_mode"
                },
                {
                    "id": "ask_mode",
                    "question": "想要什么样的推荐？",
                    "options": [
                        {"label": "常吃模式", "value": "common"},
                        {"label": "快乐模式", "value": "happy"},
                        {"label": "健康模式", "value": "health"}
                    ],
                    "next_node": "run_scoring"
                },
                {"id": "run_scoring", "question_type": "action"}
            ]
        }
        
        def mock_dish_provider(context):
            return dishes
        
        # 1. 初始化聊天机器人
        chatbot = ChatBot(dish_provider=mock_dish_provider, dialogue_config=mock_config)
        
        # 2. 开始对话
        result = chatbot.start_conversation()
        assert result is not None
        
        # 3. 模拟用户交互
        chatbot.process_user_response("午餐")
        chatbot.process_user_response("外卖")
        
        # 4. 最终决策
        final_result = chatbot.process_user_response("常吃模式")
        
        # 应该得到决策结果
        assert final_result is not None
            
    def test_health_mode_complete_workflow(self, complete_mock_data):
        """测试健康模式完整工作流"""
        from src.models import UserContext, DecisionMode, HealthGoal
        from src.decision.scoring.health_scorer import HealthScorer
        from src.decision import DecisionEngine
        
        dishes = complete_mock_data["dishes"]
        
        # 创建健康模式上下文
        health_context = UserContext(
            mode=DecisionMode.HEALTH,
            health_goal=HealthGoal.CUT_FAT
        )
        
        # 1. 健康评分器测试
        health_scorer = HealthScorer()
        for dish in dishes:
            score = health_scorer.score(dish, health_context)
            assert isinstance(score, (int, float))
            
            # 测试详细推荐
            details = health_scorer.score_with_details(dish, health_context)
            assert 'score' in details
            if details['score'] != float('-inf'):
                assert 'details' in details
                
        # 2. 完整决策流程
        engine = DecisionEngine()
        result = engine.decide(dishes, health_context)
        
        assert isinstance(result, DecisionResult) or hasattr(result, 'recommended_dish')
        
    def test_multi_mode_comparison(self, complete_mock_data):
        """测试多模式对比"""
        from src.models import UserContext, DecisionMode
        from src.decision import DecisionEngine
        
        dishes = complete_mock_data["dishes"]
        engine = DecisionEngine()
        
        modes = [
            DecisionMode.COMMON,
            DecisionMode.HAPPY,
            DecisionMode.CONVENIENT,
            DecisionMode.EXPLORE
        ]
        
        results = {}
        
        for mode in modes:
            context = UserContext(mode=mode)
            result = engine.decide(dishes, context)
            results[mode] = result
            
            assert result is not None
            
        # 不同模式应该能产生结果
        assert len(results) == len(modes)
        
    @pytest.mark.slow
    def test_performance_end_to_end(self):
        """测试端到端性能"""
        from src.models import Dish, UserContext, DecisionMode
        from src.decision import DecisionEngine
        
        # 创建大量菜品
        dishes = []
        for i in range(50):
            dish = Dish(id=f"perf_{i}", name=f"性能测试菜品{i}")
            dishes.append(dish)
            
        context = UserContext(mode=DecisionMode.COMMON)
        engine = DecisionEngine()
        
        # 测试多次决策的性能
        start_time = time.time()
        
        for _ in range(10):
            result = engine.decide(dishes, context)
            
        end_time = time.time()
        
        # 总共不应该超过5秒
        assert end_time - start_time < 5.0


@pytest.mark.integration
class TestSystemResilience:
    """系统弹性测试"""
    
    def test_empty_data_handling(self):
        """测试空数据处理"""
        from src.decision import DecisionEngine
        from src.models import UserContext
        
        engine = DecisionEngine()
        context = UserContext()
        
        # 空菜品列表
        result = engine.decide([], context)
        assert result is not None
        
    def test_invalid_context_handling(self):
        """测试无效上下文处理"""
        from src.decision import DecisionEngine
        from src.models import Dish, UserContext, DecisionMode
        
        engine = DecisionEngine()
        dishes = [Dish(id="test", name="测试")]
        
        # 测试各种边界情况
        try:
            # 健康模式但没有健康目标
            invalid_context = UserContext(mode=DecisionMode.HEALTH)
            result = engine.decide(dishes, invalid_context)
            # 应该有合理的默认处理
            
        except Exception as e:
            # 应该有优雅的错误处理
            assert isinstance(e, (ValueError, TypeError))
            
    def test_partial_data_resilience(self):
        """测试部分数据的弹性"""
        from src.models import Dish
        from src.decision import DecisionEngine
        from src.models import UserContext
        
        # 创建只有最少信息的菜品
        minimal_dish = Dish(id="minimal", name="最简菜品")
        
        engine = DecisionEngine()
        context = UserContext()
        
        # 应该能处理最简数据
        result = engine.decide([minimal_dish], context)
        assert result is not None
        
    def test_concurrent_decisions(self):
        """测试并发决策"""
        import threading
        from src.decision import DecisionEngine
        from src.models import Dish, UserContext
        
        dishes = [Dish(id=f"concurrent_{i}", name=f"并发测试{i}") for i in range(5)]
        results = []
        errors = []
        
        def make_decision(thread_id):
            try:
                engine = DecisionEngine()
                context = UserContext()
                result = engine.decide(dishes, context)
                results.append((thread_id, result))
            except Exception as e:
                errors.append((thread_id, e))
                
        # 创建多个线程同时进行决策
        threads = []
        for i in range(5):
            thread = threading.Thread(target=make_decision, args=(i,))
            threads.append(thread)
            thread.start()
            
        # 等待所有线程完成
        for thread in threads:
            thread.join()
            
        # 检查结果
        assert len(results) == 5
        assert len(errors) == 0  # 不应该有错误
        
    def test_memory_usage(self):
        """测试内存使用"""
        import gc
        from src.decision import DecisionEngine
        from src.models import Dish, UserContext
        
        # 创建大量决策以测试内存泄漏
        for iteration in range(10):
            dishes = [Dish(id=f"mem_{i}", name=f"内存测试{i}") for i in range(20)]
            engine = DecisionEngine()
            context = UserContext()
            
            result = engine.decide(dishes, context)
            
            # 清理引用
            del dishes, engine, result
            
        # 强制垃圾回收
        gc.collect()
        
        # 这个测试主要是确保没有明显的内存泄漏


@pytest.mark.integration
class TestRealWorldScenarios:
    """真实世界场景测试"""
    
    def test_typical_lunch_scenario(self):
        """测试典型午餐场景"""
        from src.models import Dish, UserContext, DecisionMode, MealType, SceneType
        from src.models.dish import DishTaste, DishNutrition
        from src.decision import DecisionEngine
        
        # 创建典型的午餐菜品
        dishes = [
            Dish(
                id="lunch_001", name="宫保鸡丁盖饭",
                taste=DishTaste(spicy=3, salty=3),
                nutrition=DishNutrition(calorie_level=3, protein_level=4),
                suitable_meals=[MealType.LUNCH, MealType.DINNER],
                suitable_scenes=[SceneType.TAKEAWAY, SceneType.DINE_IN]
            ),
            Dish(
                id="lunch_002", name="番茄鸡蛋面",
                taste=DishTaste(sour=2, sweet=2),
                nutrition=DishNutrition(calorie_level=2, protein_level=3),
                suitable_meals=[MealType.LUNCH],
                suitable_scenes=[SceneType.TAKEAWAY]
            )
        ]
        
        # 典型上班族午餐上下文
        context = UserContext(
            meal_type=MealType.LUNCH,
            place=SceneType.TAKEAWAY,
            fullness_level="normal",
            mode=DecisionMode.CONVENIENT
        )
        
        engine = DecisionEngine()
        result = engine.decide(dishes, context)
        
        assert result is not None
        if hasattr(result, 'recommended') and result.recommended:
            # 推荐的菜品应该适合午餐外卖
            dish = result.recommended
            assert MealType.LUNCH in dish.suitable_meals
            assert SceneType.TAKEAWAY in dish.suitable_scenes
            
    def test_health_conscious_dinner(self):
        """测试健康意识的晚餐"""
        from src.models import (
            Dish, UserContext, DecisionMode, HealthGoal, 
            MealType, SceneType
        )
        from src.models.dish import DishNutrition
        from src.decision import DecisionEngine
        
        # 创建健康和不健康的晚餐选项
        dishes = [
            Dish(
                id="healthy_dinner", name="清蒸鱼配蔬菜",
                nutrition=DishNutrition(
                    calorie_level=2, protein_level=5, fat_level=1,
                    processed_level=1
                ),
                suitable_meals=[MealType.DINNER]
            ),
            Dish(
                id="unhealthy_dinner", name="炸鸡配薯条",
                nutrition=DishNutrition(
                    calorie_level=5, protein_level=3, fat_level=5,
                    processed_level=5
                ),
                suitable_meals=[MealType.DINNER]
            )
        ]
        
        # 减脂健康模式
        context = UserContext(
            meal_type=MealType.DINNER,
            place=SceneType.DINE_IN,
            mode=DecisionMode.HEALTH,
            health_goal=HealthGoal.CUT_FAT
        )
        
        engine = DecisionEngine()
        result = engine.decide(dishes, context)
        
        assert result is not None
        # 在健康模式下，应该优先推荐健康菜品
        
    def test_weekend_indulgence_scenario(self):
        """测试周末放纵场景"""
        from src.models import (
            Dish, UserContext, DecisionMode, 
            MealType, SceneType
        )
        from src.models.dish import DishSafety, DishTaste
        from src.decision import DecisionEngine
        
        # 创建各种美食选项
        dishes = [
            Dish(
                id="indulgent_001", name="麻辣火锅",
                taste=DishTaste(spicy=5, salty=4),
                safety=DishSafety(taste_base_score=4.8),
                suitable_meals=[MealType.DINNER],
                suitable_scenes=[SceneType.DINE_IN]
            ),
            Dish(
                id="indulgent_002", name="烧烤拼盘", 
                taste=DishTaste(spicy=3, salty=4),
                safety=DishSafety(taste_base_score=4.5),
                suitable_meals=[MealType.DINNER],
                suitable_scenes=[SceneType.DINE_IN]
            )
        ]
        
        # 快乐模式，想吃点好的
        context = UserContext(
            meal_type=MealType.DINNER,
            place=SceneType.DINE_IN,
            fullness_level="more",  # 想吃饱一点
            mode=DecisionMode.HAPPY
        )
        
        engine = DecisionEngine()
        result = engine.decide(dishes, context)
        
        assert result is not None
        # 快乐模式应该优先推荐美味的食物
        
    def test_time_constrained_scenario(self):
        """测试时间紧迫场景"""
        from src.models import (
            Dish, UserContext, DecisionMode,
            MealType, SceneType
        )
        from src.models.dish import DishConvenience, CookTimeLevel
        from src.decision import DecisionEngine
        
        # 创建不同便利性的菜品
        dishes = [
            Dish(
                id="quick_001", name="三明治",
                convenience=DishConvenience(
                    good_for_takeaway=True,
                    cook_time_level=CookTimeLevel.LESS_THAN_10
                ),
                suitable_meals=[MealType.LUNCH],
                suitable_scenes=[SceneType.TAKEAWAY, SceneType.COOK]
            ),
            Dish(
                id="slow_001", name="红烧肉",
                convenience=DishConvenience(
                    good_for_takeaway=True,
                    cook_time_level=CookTimeLevel.MORE_THAN_20
                ),
                suitable_meals=[MealType.LUNCH, MealType.DINNER],
                suitable_scenes=[SceneType.DINE_IN, SceneType.TAKEAWAY]
            )
        ]
        
        # 方便模式，要求快速解决
        context = UserContext(
            meal_type=MealType.LUNCH,
            place=SceneType.TAKEAWAY,
            mode=DecisionMode.CONVENIENT
        )
        
        engine = DecisionEngine()
        result = engine.decide(dishes, context)
        
        assert result is not None
        # 方便模式应该优先推荐快速便利的食物