"""
What2Eat Models Module

This module contains data models and structures for the What2Eat decision system.
Based on the design documents V1-功能-字段与评分模型设计-1.md
"""

from .dish import Dish, DishTaste, DishNutrition, DishConvenience, DishSafety, DishUserState
from .context import UserContext, UserTaboos
from .decision import DecisionResult

__all__ = [
    'Dish',
    'DishTaste', 
    'DishNutrition',
    'DishConvenience',
    'DishSafety',
    'DishUserState',
    'UserContext',
    'UserTaboos',
    'DecisionResult'
]