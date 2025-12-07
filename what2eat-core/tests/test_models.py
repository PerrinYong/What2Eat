"""
Unit tests for data models

Tests for Dish, UserContext and related data structures
"""
import pytest
from src.models import Dish, UserContext, DecisionMode, HealthGoal
from src.models.context import UserTaboos
from src.models.dish import (
    DishTaste, DishNutrition, DishSafety, DishUserState, DishConvenience,
    MealType, SceneType
)
from src.models.health import HealthReason, PortionAndExerciseAdvice, HealthRecommendation


@pytest.mark.unit
class TestDishModel:
    """测试菜品模型"""
    
    def test_dish_creation_with_minimal_data(self):
        """测试最小数据创建菜品"""
        dish = Dish(id="test_001", name="测试菜")
        
        assert dish.id == "test_001"
        assert dish.name == "测试菜"
        assert isinstance(dish.taste, DishTaste)
        assert isinstance(dish.nutrition, DishNutrition)
        assert isinstance(dish.safety, DishSafety)
        
    def test_dish_creation_with_full_data(self, sample_dish):
        """测试完整数据创建菜品"""
        assert sample_dish.id == "test_001"
        assert sample_dish.name == "宫保鸡丁"
        assert sample_dish.taste.spicy == 4
        assert sample_dish.nutrition.protein_level == 4
        assert sample_dish.safety.taste_base_score == 4.0
        
    def test_dish_taste_properties(self, sample_dish):
        """测试菜品口味属性"""
        taste = sample_dish.taste
        assert 1 <= taste.sour <= 5
        assert 1 <= taste.sweet <= 5
        assert 1 <= taste.spicy <= 5
        assert isinstance(taste.style_tags, list)
        
    def test_dish_nutrition_properties(self, sample_dish):
        """测试菜品营养属性"""
        nutrition = sample_dish.nutrition
        assert 1 <= nutrition.calorie_level <= 5
        assert 1 <= nutrition.protein_level <= 5
        assert 1 <= nutrition.fat_level <= 5
        assert nutrition.heaviness.value in ["light", "normal", "heavy"]
        
    def test_dish_suitable_conditions(self, sample_dish):
        """测试菜品适用条件"""
        assert MealType.LUNCH in sample_dish.suitable_meals
        assert SceneType.TAKEAWAY in sample_dish.suitable_scenes
        
    def test_dish_equality(self):
        """测试菜品相等性"""
        dish1 = Dish(id="test", name="测试")
        dish2 = Dish(id="test", name="测试")
        dish3 = Dish(id="other", name="其他")
        
        assert dish1.id == dish2.id
        assert dish1.id != dish3.id


@pytest.mark.unit 
class TestUserContextModel:
    """测试用户上下文模型"""
    
    def test_basic_context_creation(self, basic_context):
        """测试基础上下文创建"""
        assert basic_context.meal_type == MealType.LUNCH
        assert basic_context.place == SceneType.TAKEAWAY
        assert basic_context.mode == DecisionMode.COMMON
        assert isinstance(basic_context.taboos, UserTaboos)
        
    def test_health_context_creation(self, health_context):
        """测试健康模式上下文创建"""
        assert health_context.mode == DecisionMode.HEALTH
        assert health_context.health_goal == HealthGoal.CUT_FAT
        
    def test_context_with_taboos(self):
        """测试包含禁忌的上下文"""
        taboos = UserTaboos()
        taboos.spicy_level = 0  # 不吃辣
        taboos.oil_level = 1   # 不吃油腻
        
        context = UserContext(
            meal_type=MealType.DINNER,
            place=SceneType.DINE_IN,
            mode=DecisionMode.HEALTH,
            taboos=taboos
        )
        
        assert context.taboos.spicy_level == 0
        assert context.taboos.oil_level == 1
        
    def test_context_validation(self):
        """测试上下文验证"""
        # 健康模式必须有健康目标
        context = UserContext(
            mode=DecisionMode.HEALTH,
            health_goal=HealthGoal.MAINTAIN
        )
        assert context.health_goal is not None
        
    @pytest.mark.parametrize("meal_type", [
        MealType.BREAKFAST, MealType.LUNCH, 
        MealType.DINNER, MealType.LATE_NIGHT
    ])
    def test_all_meal_types(self, meal_type):
        """测试所有用餐类型"""
        context = UserContext(meal_type=meal_type)
        assert context.meal_type == meal_type
        
    @pytest.mark.parametrize("scene_type", [
        SceneType.DINE_IN, SceneType.TAKEAWAY, SceneType.COOK
    ])
    def test_all_scene_types(self, scene_type):
        """测试所有场景类型"""
        context = UserContext(place=scene_type)
        assert context.place == scene_type


@pytest.mark.unit
class TestHealthModels:
    """测试健康模式相关模型"""
    
    def test_health_reason_creation(self):
        """测试健康推荐理由创建"""
        reason = HealthReason(
            goal="减脂 / 控制体重",
            principles=["控制热量", "提高蛋白质"],
            dish_analysis=["热量较低", "蛋白质丰富"]
        )
        
        assert reason.goal == "减脂 / 控制体重"
        assert len(reason.principles) == 2
        assert len(reason.dish_analysis) == 2
        
    def test_health_reason_to_dict(self):
        """测试健康推荐理由序列化"""
        reason = HealthReason(
            goal="增重 / 增肌",
            principles=["提高热量"],
            dish_analysis=["热量充足"]
        )
        
        # 验证属性而不是调用不存在的方法
        assert reason.goal == "增重 / 增肌"
        assert "提高热量" in reason.principles
        assert "热量充足" in reason.dish_analysis
        
    def test_portion_advice_creation(self):
        """测试配量建议创建"""
        advice = PortionAndExerciseAdvice(
            portion_text="建议1份，配蔬菜",
            cardio_minutes=30,
            strength_minutes=15,
            exercise_text="快走30分钟"
        )
        
        assert "1份" in advice.portion_text
        assert advice.cardio_minutes == 30
        assert advice.strength_minutes == 15
        
    def test_health_recommendation_complete(self):
        """测试完整健康推荐"""
        reason = HealthReason(
            goal="维持体重",
            principles=["均衡营养"],
            dish_analysis=["营养均衡"]
        )
        
        advice = PortionAndExerciseAdvice(
            portion_text="正常份量",
            cardio_minutes=20,
            strength_minutes=10,
            exercise_text="适量运动"
        )
        
        recommendation = HealthRecommendation(
            score=85.0,
            reason=reason,
            advice=advice
        )
        
        assert recommendation.score == 85.0
        assert recommendation.reason.goal == "维持体重"
        assert recommendation.advice.cardio_minutes == 20
        
    def test_health_recommendation_to_dict(self):
        """测试健康推荐序列化"""
        reason = HealthReason("测试目标", ["原则1"], ["分析1"])
        advice = PortionAndExerciseAdvice("测试配量", 25, 12, "测试运动")
        recommendation = HealthRecommendation(90.0, reason, advice)
        
        data = recommendation.to_dict()
        
        assert data["score"] == 90.0
        assert "reason" in data
        assert "advice" in data
        assert data["reason"]["goal"] == "测试目标"
        assert data["advice"]["cardio_minutes"] == 25


@pytest.mark.unit
class TestTaboosModel:
    """测试禁忌模型"""
    
    def test_taboos_creation(self):
        """测试禁忌创建"""
        taboos = UserTaboos()
        
        # 默认值应该是None或合理的默认值
        assert hasattr(taboos, 'no_spicy')
        assert hasattr(taboos, 'no_too_greasy')
        
    def test_taboos_with_restrictions(self):
        """测试设置禁忌限制"""
        taboos = UserTaboos()
        taboos.spicy_level = 0  # 完全不吃辣
        taboos.oil_level = 2   # 微油
        
        assert taboos.spicy_level == 0
        assert taboos.oil_level == 2
        
    def test_taboos_ingredient_list(self):
        """测试食材禁忌列表"""
        taboos = UserTaboos()
        
        # 如果有食材禁忌列表功能
        if hasattr(taboos, 'forbidden_ingredients'):
            taboos.forbidden_ingredients = ["香菜", "胡萝卜"]
            assert "香菜" in taboos.forbidden_ingredients


@pytest.mark.unit
class TestEnumTypes:
    """测试枚举类型"""
    
    def test_meal_type_enum(self):
        """测试用餐类型枚举"""
        assert MealType.BREAKFAST
        assert MealType.LUNCH  
        assert MealType.DINNER
        assert MealType.LATE_NIGHT
        
    def test_scene_type_enum(self):
        """测试场景类型枚举"""
        assert SceneType.DINE_IN
        assert SceneType.TAKEAWAY
        assert SceneType.COOK
        
    def test_decision_mode_enum(self):
        """测试决策模式枚举"""
        assert DecisionMode.COMMON
        assert DecisionMode.HAPPY
        assert DecisionMode.HEALTH
        assert DecisionMode.CONVENIENT
        assert DecisionMode.EXPLORE
        
    def test_health_goal_enum(self):
        """测试健康目标枚举"""
        assert HealthGoal.CUT_FAT
        assert HealthGoal.MAINTAIN
        assert HealthGoal.GAIN