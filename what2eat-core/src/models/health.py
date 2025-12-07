"""
Health Recommendation Data Models

Data structures for health mode recommendations including reasons and advice.
"""

from dataclasses import dataclass
from typing import List


@dataclass
class HealthReason:
    """推荐理由的结构化信息"""
    goal: str                   # 目标描述，例如 "减脂 / 控制体重"
    principles: List[str]       # 采用的健康原则（固定模板）
    dish_analysis: List[str]    # 针对这道菜的具体分析 bullet


@dataclass
class PortionAndExerciseAdvice:
    """配量 + 运动建议"""
    portion_text: str           # 吃多少 + 怎么搭配
    cardio_minutes: int         # 推荐有氧时长（分钟）
    strength_minutes: int       # 推荐力量训练时长（分钟）
    exercise_text: str          # 用自然语言解释运动建议


@dataclass
class HealthRecommendation:
    """健康模式下单道菜的完整推荐信息"""
    score: float                        # 综合分 0~100
    reason: HealthReason                # 推荐理由
    advice: PortionAndExerciseAdvice    # 配量+运动建议

    def to_dict(self):
        """转换为字典格式"""
        return {
            'score': self.score,
            'reason': {
                'goal': self.reason.goal,
                'principles': self.reason.principles,
                'dish_analysis': self.reason.dish_analysis
            },
            'advice': {
                'portion_text': self.advice.portion_text,
                'cardio_minutes': self.advice.cardio_minutes,
                'strength_minutes': self.advice.strength_minutes,
                'exercise_text': self.advice.exercise_text
            }
        }