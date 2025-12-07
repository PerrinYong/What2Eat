"""
Pytest configuration and shared fixtures

This module provides common test fixtures and configuration
for the What2Eat test suite.
"""
import pytest
import sys
import os
from typing import List, Dict, Any
from unittest.mock import Mock, MagicMock

# Add src to path for testing
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.models import Dish, UserContext, DecisionMode, HealthGoal
from src.models.context import UserTaboos
from src.models.dish import (
    DishTaste, DishNutrition, DishSafety, DishUserState, DishConvenience,
    MealType, SceneType, CookTimeLevel, Heaviness
)
from src.decision import DecisionEngine
from src.decision.scoring.factory import ScorerFactory


@pytest.fixture
def sample_dish() -> Dish:
    """创建标准测试菜品"""
    return Dish(
        id="test_001",
        name="宫保鸡丁",
        taste=DishTaste(
            sour=2, sweet=3, bitter=1, spicy=4, salty=3,
            style_tags=["川菜", "家常菜"]
        ),
        nutrition=DishNutrition(
            calorie_level=3,
            protein_level=4,
            carb_level=2,
            fat_level=3,
            sugar_level=2,
            processed_level=2,
            satiety_level=4,
            oil_level=3,
            heaviness=Heaviness.NORMAL
        ),
        safety=DishSafety(
            taste_base_score=4.0,
            risk_level=2
        ),
        user_state=DishUserState(
            in_usual_list=True,
            shown_this_session=False
        ),
        convenience=DishConvenience(
            good_for_takeaway=True,
            cook_difficulty=3,
            cook_time_level=CookTimeLevel.BETWEEN_10_20
        ),
        suitable_meals=[MealType.LUNCH, MealType.DINNER],
        suitable_scenes=[SceneType.DINE_IN, SceneType.TAKEAWAY]
    )


@pytest.fixture
def healthy_dish() -> Dish:
    """创建健康菜品"""
    return Dish(
        id="healthy_001", 
        name="清蒸鸡胸肉",
        taste=DishTaste(
            sour=1, sweet=1, bitter=1, spicy=1, salty=2,
            style_tags=["健康", "清淡"]
        ),
        nutrition=DishNutrition(
            calorie_level=2,
            protein_level=5,
            carb_level=1,
            fat_level=1,
            sugar_level=1,
            processed_level=1,
            satiety_level=4,
            oil_level=1,
            heaviness=Heaviness.LIGHT
        ),
        safety=DishSafety(
            taste_base_score=3.5,
            risk_level=1
        ),
        user_state=DishUserState(),
        convenience=DishConvenience(),
        suitable_meals=[MealType.LUNCH, MealType.DINNER],
        suitable_scenes=[SceneType.DINE_IN, SceneType.TAKEAWAY]
    )


@pytest.fixture
def unhealthy_dish() -> Dish:
    """创建不健康菜品"""
    return Dish(
        id="unhealthy_001",
        name="炸鸡汉堡",
        taste=DishTaste(
            sour=1, sweet=3, bitter=1, spicy=2, salty=4,
            style_tags=["快餐", "油腻"]
        ),
        nutrition=DishNutrition(
            calorie_level=5,
            protein_level=3,
            carb_level=4,
            fat_level=5,
            sugar_level=4,
            processed_level=5,
            satiety_level=2,
            oil_level=5,
            heaviness=Heaviness.HEAVY
        ),
        safety=DishSafety(
            taste_base_score=4.2,
            risk_level=3
        ),
        user_state=DishUserState(),
        convenience=DishConvenience(),
        suitable_meals=[MealType.LUNCH, MealType.DINNER],
        suitable_scenes=[SceneType.TAKEAWAY]
    )


@pytest.fixture
def test_dishes(sample_dish, healthy_dish, unhealthy_dish) -> List[Dish]:
    """创建测试菜品列表"""
    return [sample_dish, healthy_dish, unhealthy_dish]


@pytest.fixture
def basic_context() -> UserContext:
    """创建基础测试上下文"""
    return UserContext(
        meal_type=MealType.LUNCH,
        place=SceneType.TAKEAWAY,
        fullness_level="normal",
        mode=DecisionMode.COMMON,
        taboos=UserTaboos()
    )


@pytest.fixture
def health_context() -> UserContext:
    """创建健康模式测试上下文"""
    return UserContext(
        meal_type=MealType.LUNCH,
        place=SceneType.TAKEAWAY,
        fullness_level="normal",
        mode=DecisionMode.HEALTH,
        health_goal=HealthGoal.CUT_FAT,
        taboos=UserTaboos()
    )


@pytest.fixture
def happy_context() -> UserContext:
    """创建快乐模式测试上下文"""
    return UserContext(
        meal_type=MealType.DINNER,
        place=SceneType.DINE_IN,
        fullness_level="more",
        mode=DecisionMode.HAPPY,
        taboos=UserTaboos()
    )


@pytest.fixture
def convenient_context() -> UserContext:
    """创建方便模式测试上下文"""
    return UserContext(
        meal_type=MealType.LUNCH,
        place=SceneType.TAKEAWAY,
        fullness_level="normal",
        mode=DecisionMode.CONVENIENT,
        taboos=UserTaboos()
    )


@pytest.fixture
def decision_engine() -> DecisionEngine:
    """创建决策引擎实例"""
    return DecisionEngine()


@pytest.fixture
def scorer_factory() -> ScorerFactory:
    """创建评分器工厂实例"""
    return ScorerFactory()


@pytest.fixture
def mock_dish_loader():
    """模拟菜品加载器"""
    mock = Mock()
    mock.get_default_dishes.return_value = [
        Dish(id="mock_001", name="模拟菜品1"),
        Dish(id="mock_002", name="模拟菜品2"),
    ]
    return mock


@pytest.fixture
def user_preferences() -> Dict[str, Any]:
    """用户偏好设置"""
    return {
        "spicy_tolerance": 3,
        "oil_preference": "normal",
        "favorite_styles": ["川菜", "粤菜"],
        "dislike_ingredients": ["香菜"]
    }


# 测试用例参数化数据
@pytest.fixture(params=[
    DecisionMode.COMMON,
    DecisionMode.HAPPY,
    DecisionMode.HEALTH,
    DecisionMode.CONVENIENT,
    DecisionMode.EXPLORE
])
def all_modes(request):
    """所有决策模式参数化"""
    return request.param


@pytest.fixture(params=[
    HealthGoal.CUT_FAT,
    HealthGoal.MAINTAIN,
    HealthGoal.GAIN
])
def all_health_goals(request):
    """所有健康目标参数化"""
    return request.param


@pytest.fixture(params=[
    MealType.BREAKFAST,
    MealType.LUNCH,
    MealType.DINNER,
    MealType.LATE_NIGHT
])
def all_meal_types(request):
    """所有用餐类型参数化"""
    return request.param


@pytest.fixture(params=[
    SceneType.DINE_IN,
    SceneType.TAKEAWAY,
    SceneType.COOK
])
def all_scene_types(request):
    """所有场景类型参数化"""
    return request.param


# Mock配置
@pytest.fixture(autouse=True)
def setup_test_environment(monkeypatch):
    """自动设置测试环境"""
    # 设置测试环境变量
    monkeypatch.setenv("TESTING", "1")
    monkeypatch.setenv("WHAT2EAT_DEBUG", "false")
    
    # 禁用日志输出以避免测试时的干扰
    import logging
    logging.disable(logging.CRITICAL)
    
    yield
    
    # 恢复日志
    logging.disable(logging.NOTSET)


# 性能测试标记
slow = pytest.mark.slow
unit = pytest.mark.unit
integration = pytest.mark.integration
smoke = pytest.mark.smoke