"""
Decision Scoring Framework - Core Abstraction

This module defines the core scoring interfaces and base classes for the decision system.
All scoring implementations should inherit from these abstractions.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from src.models import Dish, UserContext


class BaseScorer(ABC):
    """
    评分器基类 - 所有评分器的统一接口
    """
    
    @abstractmethod
    def score(self, dish: Dish, context: UserContext) -> float:
        """
        对单个菜品进行评分
        
        Args:
            dish: 菜品对象
            context: 用户上下文
            
        Returns:
            评分结果 (0-100)，-inf表示不符合要求
        """
        pass


class EnhancedScorer(BaseScorer):
    """
    增强评分器基类 - 支持详细推荐信息的评分器
    """
    
    @abstractmethod
    def score_with_details(self, dish: Dish, context: UserContext) -> Dict[str, Any]:
        """
        对菜品进行评分并返回详细信息
        
        Args:
            dish: 菜品对象
            context: 用户上下文
            
        Returns:
            包含评分和详细信息的字典
            {
                'score': float,
                'details': Any  # 模式特定的详细信息
            }
        """
        pass
    
    def score(self, dish: Dish, context: UserContext) -> float:
        """默认实现：只返回评分部分"""
        result = self.score_with_details(dish, context)
        return result.get('score', float('-inf'))


class ScorerRegistry:
    """
    评分器注册表 - 管理所有评分器的注册和获取
    """
    
    _scorers: Dict[str, BaseScorer] = {}
    
    @classmethod
    def register(cls, name: str, scorer: BaseScorer):
        """注册评分器"""
        cls._scorers[name] = scorer
    
    @classmethod
    def get_scorer(cls, name: str) -> Optional[BaseScorer]:
        """获取评分器"""
        return cls._scorers.get(name)
    
    @classmethod
    def list_scorers(cls) -> List[str]:
        """列出所有已注册的评分器"""
        return list(cls._scorers.keys())


def clamp(value: float, min_val: float = 0, max_val: float = 100) -> float:
    """将数值限制在指定范围内"""
    return max(min_val, min(max_val, value))


# Export all classes
__all__ = [
    'BaseScorer', 
    'EnhancedScorer', 
    'ScorerRegistry', 
    'clamp'
]

# Import factory at the end to avoid circular imports
try:
    from .factory import ScorerFactory
    __all__.append('ScorerFactory')
except ImportError:
    pass