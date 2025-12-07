"""
Decision Result Data Model

Used for storing and displaying decision results.
"""

from dataclasses import dataclass
from typing import List, Optional, Dict, Any
from src.models.dish import Dish


@dataclass
class DecisionResult:
    """决策结果数据结构"""
    recommended_dish: Dish  # 今日推荐
    alternative_dishes: List[Dish]  # 备选方案
    decision_mode: str  # 决策模式
    reasoning: str = ""  # 推荐理由
    health_recommendations: Optional[Dict[str, Any]] = None  # 健康模式专用推荐信息
    
    @property
    def all_dishes(self) -> List[Dish]:
        """获取所有菜品（推荐+备选）"""
        return [self.recommended_dish] + self.alternative_dishes
    
    def to_dict(self):
        """转换为字典格式"""
        result = {
            'recommended_dish': self.recommended_dish.to_dict(),
            'alternative_dishes': [dish.to_dict() for dish in self.alternative_dishes],
            'decision_mode': self.decision_mode,
            'reasoning': self.reasoning
        }
        
        # 如果是健康模式，添加健康推荐信息
        if self.health_recommendations:
            result['health_recommendations'] = self.health_recommendations
            
        return result