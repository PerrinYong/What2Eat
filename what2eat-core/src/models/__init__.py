"""
What2Eat Models Module

This module contains data models and structures for the What2Eat decision system.
Based on the design documents V1-功能-字段与评分模型设计-1.md
"""

from src.models.dish import (
    Dish, DishTaste, DishNutrition, DishConvenience, DishSafety, DishUserState,
    MealType, SceneType, Heaviness, CookTimeLevel
)
from src.models.context import (
    UserContext, UserTaboos, FlavorPreference, FullnessLevel, 
    DecisionMode, HealthGoal, TimePressure, ExploreRiskPreference,
    DimensionPreference
)
from src.models.decision import DecisionResult
from src.models.health import HealthReason, PortionAndExerciseAdvice, HealthRecommendation

__all__ = [
    # Dish related
    'Dish', 'DishTaste', 'DishNutrition', 'DishConvenience', 'DishSafety', 'DishUserState',
    'MealType', 'SceneType', 'Heaviness', 'CookTimeLevel',
    # Context related
    'UserContext', 'UserTaboos', 'FlavorPreference', 'FullnessLevel', 
    'DecisionMode', 'HealthGoal', 'TimePressure', 'ExploreRiskPreference',
    'DimensionPreference',
    # Decision result
    'DecisionResult',
    # Health recommendations
    'HealthReason', 'PortionAndExerciseAdvice', 'HealthRecommendation'
]