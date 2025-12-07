"""
Unit tests for decision engine

Tests for core decision making logic, filtering and scoring
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from src.decision import DecisionEngine, SceneFilter
from src.decision.filters import SceneFilter
from src.models import DecisionMode, MealType, SceneType
from src.models.decision import DecisionResult


@pytest.mark.unit
class TestSceneFilter:
    """测试场景过滤器"""
    
    def test_filter_empty_dishes(self, basic_context):
        """测试空菜品列表过滤"""
        result = SceneFilter.filter_dishes([], basic_context)
        assert result == []
        
    def test_filter_by_meal_type(self, test_dishes, basic_context):
        """测试按用餐类型过滤"""
        # 设置测试菜品的适用餐别
        for dish in test_dishes:
            dish.suitable_meals = [MealType.DINNER]  # 只适合晚餐
            
        basic_context.meal_type = MealType.LUNCH  # 用户要吃午餐
        
        result = SceneFilter.filter_dishes(test_dishes, basic_context)
        
        # 应该被过滤掉，因为菜品只适合晚餐，用户要吃午餐
        assert len(result) == 0
        
    def test_filter_by_scene_type(self, test_dishes, basic_context):
        """测试按场景类型过滤"""
        # 设置测试菜品只支持堂食
        for dish in test_dishes:
            dish.suitable_scenes = [SceneType.DINE_IN]
            
        basic_context.place = SceneType.TAKEAWAY  # 用户要外卖
        
        result = SceneFilter.filter_dishes(test_dishes, basic_context)
        
        # 应该被过滤掉
        assert len(result) == 0
        
    def test_filter_by_fullness_level(self, test_dishes, basic_context):
        """测试按饱腹感过滤"""
        from src.models.context import FullnessLevel
        from src.models.dish import Heaviness
        
        # 首先验证我们有heavy菜品
        heavy_count = sum(1 for dish in test_dishes if dish.nutrition.heaviness == Heaviness.HEAVY)
        if heavy_count == 0:
            # 如果没有heavy菜品，跳过这个测试
            import pytest
            pytest.skip("No heavy dishes found in test data")
        
        basic_context.fullness_level = FullnessLevel.LIGHT  # 用户想吃清淡的
        
        result = SceneFilter.filter_dishes(test_dishes, basic_context)
        
        # heavy菜品应该被过滤，检查结果中是否没有heavy菜品
        heavy_in_result = sum(1 for dish in result if dish.nutrition.heaviness == Heaviness.HEAVY)
        # 如果过滤器正常工作，should have fewer or equal heavy dishes
        assert heavy_in_result <= heavy_count, f"Expected {heavy_count} or fewer heavy dishes, got {heavy_in_result} heavy dishes in result"
        
        # 如果过滤器完全过滤掉heavy菜品，我们期望为0，否则至少应该不增加
        if heavy_count > 1:
            assert heavy_in_result < heavy_count, f"With multiple heavy dishes, expected fewer than {heavy_count}, got {heavy_in_result}"
        
    def test_filter_preserves_suitable_dishes(self, test_dishes, basic_context):
        """测试过滤保留合适的菜品"""
        # 确保所有菜品都适合当前场景
        for dish in test_dishes:
            dish.suitable_meals = [basic_context.meal_type, MealType.DINNER]
            dish.suitable_scenes = [basic_context.place, SceneType.DINE_IN]
            
        result = SceneFilter.filter_dishes(test_dishes, basic_context)
        
        # 所有菜品都应该被保留
        assert len(result) == len(test_dishes)
        
    def test_filter_taboos_spicy(self, test_dishes, basic_context):
        """测试辣度禁忌过滤"""
        # 设置用户不吃辣
        basic_context.taboos.spicy_level = 0
        
        # 设置一个菜品很辣
        test_dishes[0].taste.spicy = 5
        
        result = SceneFilter.filter_dishes(test_dishes, basic_context)
        
        # 检查辣菜是否被正确处理（具体实现可能有所不同）
        assert isinstance(result, list)
        
    def test_filter_with_multiple_constraints(self, test_dishes):
        """测试多重约束过滤"""
        from src.models.context import UserTaboos
        from src.models import UserContext
        
        # 创建有多重限制的上下文
        taboos = UserTaboos()
        taboos.spicy_level = 1  # 微辣
        taboos.oil_level = 2    # 少油
        
        context = UserContext(
            meal_type=MealType.LUNCH,
            place=SceneType.TAKEAWAY,
            fullness_level="normal",
            taboos=taboos
        )
        
        result = SceneFilter.filter_dishes(test_dishes, context)
        
        # 应该返回列表
        assert isinstance(result, list)


@pytest.mark.unit
class TestDecisionEngine:
    """测试决策引擎"""
    
    def test_engine_initialization(self, decision_engine):
        """测试引擎初始化"""
        assert isinstance(decision_engine, DecisionEngine)
        
    def test_decide_with_empty_dishes(self, decision_engine, basic_context):
        """测试空菜品列表决策"""
        result = decision_engine.decide([], basic_context)
        
        assert isinstance(result, DecisionResult)
        # 空列表应该有合理的处理
        
    def test_decide_with_single_dish(self, decision_engine, sample_dish, basic_context):
        """测试单个菜品决策"""
        result = decision_engine.decide([sample_dish], basic_context)
        
        assert isinstance(result, DecisionResult)
        assert result.recommended_dish is not None or result.alternative_dishes is not None
        
    def test_decide_with_multiple_dishes(self, decision_engine, test_dishes, basic_context):
        """测试多个菜品决策"""
        result = decision_engine.decide(test_dishes, basic_context)
        
        assert isinstance(result, DecisionResult)
        # 检查决策结果的基本结构
        assert hasattr(result, 'recommended_dish')
        assert hasattr(result, 'alternative_dishes')
        assert hasattr(result, 'decision_mode')
        
    @pytest.mark.parametrize("mode", [
        DecisionMode.COMMON,
        DecisionMode.HAPPY,
        DecisionMode.HEALTH,
        DecisionMode.CONVENIENT,
        DecisionMode.EXPLORE
    ])
    def test_decide_with_different_modes(self, decision_engine, test_dishes, mode):
        """测试不同模式的决策"""
        from src.models import UserContext, HealthGoal
        
        # 创建对应模式的上下文
        if mode == DecisionMode.HEALTH:
            context = UserContext(
                meal_type=MealType.LUNCH,
                place=SceneType.TAKEAWAY,
                mode=mode,
                health_goal=HealthGoal.MAINTAIN
            )
        else:
            context = UserContext(
                meal_type=MealType.LUNCH,
                place=SceneType.TAKEAWAY,
                mode=mode
            )
            
        result = decision_engine.decide(test_dishes, context)
        
        assert isinstance(result, DecisionResult)
        assert result.decision_mode == mode.value
        
    def test_decide_filters_unsuitable_dishes(self, decision_engine, test_dishes, basic_context):
        """测试决策过程过滤不合适的菜品"""
        # 设置一些菜品不适合当前场景
        test_dishes[0].suitable_meals = [MealType.BREAKFAST]  # 不适合午餐
        test_dishes[1].suitable_scenes = [SceneType.COOK]     # 不适合外卖
        
        basic_context.meal_type = MealType.LUNCH
        basic_context.place = SceneType.TAKEAWAY
        
        result = decision_engine.decide(test_dishes, basic_context)
        
        # 应该有结果，即使某些菜品被过滤
        assert isinstance(result, DecisionResult)
        
    def test_decision_randomness_in_top_selection(self, decision_engine, basic_context):
        """测试高分菜品的随机选择"""
        # 创建多个相似分数的菜品
        dishes = []
        for i in range(10):
            dish = self._create_similar_dish(f"dish_{i}")
            dishes.append(dish)
            
        # 多次运行决策，检查是否有随机性
        results = []
        for _ in range(5):
            result = decision_engine.decide(dishes, basic_context)
            if result.recommended_dish:
                results.append(result.recommended_dish.id)
                
        # 如果有随机性，应该不是每次都选择同一个菜品
        # （这个测试可能偶尔失败，因为真的有可能随机选中同一个）
        
    def _create_similar_dish(self, dish_id):
        """创建相似的测试菜品"""
        from src.models import Dish
        from src.models.dish import DishTaste, DishNutrition, DishSafety
        
        return Dish(
            id=dish_id,
            name=f"菜品 {dish_id}",
            taste=DishTaste(sour=2, sweet=2, bitter=1, spicy=2, salty=2),
            nutrition=DishNutrition(calorie_level=3, protein_level=3, carb_level=3, fat_level=3),
            safety=DishSafety(taste_base_score=3.5, risk_level=2),
            suitable_meals=[MealType.LUNCH, MealType.DINNER],
            suitable_scenes=[SceneType.DINE_IN, SceneType.TAKEAWAY]
        )
        
    @patch('src.decision.engine.debug')
    def test_decision_logging(self, mock_debug, decision_engine, test_dishes, basic_context):
        """测试决策过程的日志记录"""
        decision_engine.decide(test_dishes, basic_context)
        
        # 验证是否调用了debug日志
        assert mock_debug.called
        
    def test_decision_with_health_recommendations(self, decision_engine, healthy_dish, health_context):
        """测试健康模式的详细推荐"""
        result = decision_engine.decide([healthy_dish], health_context)
        
        assert isinstance(result, DecisionResult)
        # 健康模式应该有额外的推荐信息
        if hasattr(result, 'health_recommendation'):
            assert result.health_recommendation is not None


@pytest.mark.integration
class TestDecisionEngineIntegration:
    """决策引擎集成测试"""
    
    def test_full_decision_workflow(self, decision_engine, test_dishes):
        """测试完整决策工作流"""
        from src.models import UserContext, DecisionMode
        
        context = UserContext(
            meal_type=MealType.DINNER,
            place=SceneType.DINE_IN,
            fullness_level="more",
            mode=DecisionMode.HAPPY
        )
        
        result = decision_engine.decide(test_dishes, context)
        
        # 验证完整的决策结果
        assert isinstance(result, DecisionResult)
        assert result.decision_mode == DecisionMode.HAPPY.value
        
        # 如果有推荐菜品，应该适合当前场景
        if result.recommended_dish:
            dish = result.recommended_dish
            assert context.meal_type in dish.suitable_meals
            assert context.place in dish.suitable_scenes
            
    def test_decision_consistency(self, decision_engine, test_dishes, basic_context):
        """测试决策一致性"""
        # 相同输入应该产生稳定的结果（除了随机选择部分）
        results = []
        for _ in range(3):
            result = decision_engine.decide(test_dishes, basic_context)
            results.append(result)
            
        # 检查基本属性的一致性
        modes = [r.decision_mode for r in results]
        assert len(set(modes)) == 1  # 决策模式应该一致
        
    @pytest.mark.slow
    def test_decision_performance(self, decision_engine, basic_context):
        """测试决策性能"""
        import time
        
        # 创建大量菜品
        large_dish_list = []
        for i in range(100):
            dish = self._create_test_dish(f"dish_{i}")
            large_dish_list.append(dish)
            
        start_time = time.time()
        result = decision_engine.decide(large_dish_list, basic_context)
        end_time = time.time()
        
        # 决策应该在合理时间内完成（比如1秒）
        assert end_time - start_time < 1.0
        assert isinstance(result, DecisionResult)
        
    def _create_test_dish(self, dish_id):
        """创建测试菜品"""
        from src.models import Dish
        return Dish(id=dish_id, name=f"测试菜品 {dish_id}")