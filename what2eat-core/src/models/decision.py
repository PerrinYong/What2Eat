"""
Decision Result Data Model

Used for storing and displaying decision results.
"""

from dataclasses import dataclass
from typing import List, Optional
from src.models.dish import Dish


@dataclass
class DecisionResult:
    """决策结果数据结构"""
    recommended_dish: Dish  # 今日推荐
    alternative_dishes: List[Dish]  # 备选方案
    decision_mode: str  # 决策模式
    reasoning: str = ""  # 推荐理由
    
    @property
    def all_dishes(self) -> List[Dish]:
        """获取所有菜品（推荐+备选）"""
        return [self.recommended_dish] + self.alternative_dishes
    
    def to_dict(self):
        """转换为字典格式"""
        return {
            'recommended_dish': self.recommended_dish.to_dict(),
            'alternative_dishes': [dish.to_dict() for dish in self.alternative_dishes],
            'decision_mode': self.decision_mode,
            'reasoning': self.reasoning
        }