"""
What2Eat Main Package

今天吃什么？- 零压力聊天决策系统
"""

from src.models import *
from src.decision import *
from src.interaction import *
from src.data_loader import DishLoader

__version__ = "1.0.0"
__author__ = "What2Eat Team"
__description__ = "零压力聊天决定今天吃什么"

__all__ = [
    'ChatBot',
    'DecisionEngine',
    'DishLoader',
    'Dish',
    'UserContext',
    'DecisionResult'
]