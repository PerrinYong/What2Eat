"""
Scoring Systems for Different Decision Modes

Implements the scoring algorithms described in V1-功能-字段与评分模型设计-1.md
"""

from abc import ABC, abstractmethod
from typing import List
from src.models import Dish, UserContext, FlavorPreference, HealthGoal, SceneType
from src.models.dish import CookTimeLevel


def clamp(value: float, min_val: float = 0, max_val: float = 100) -> float:
    """将数值限制在指定范围内"""
    return max(min_val, min(max_val, value))


class BaseScorer(ABC):
    """评分器基类"""
    
    @abstractmethod
    def score(self, dish: Dish, context: UserContext) -> float:
        """
        为单个菜品打分
        
        Args:
            dish: 菜品
            context: 用户上下文
            
        Returns:
            分数 (0-100)
        """
        pass


class CommonScorer(BaseScorer):
    """常吃饭菜决策法评分器"""
    
    def score(self, dish: Dish, context: UserContext) -> float:
        """常吃模式打分"""
        # 如果不在常吃清单中，返回负无穷
        if not dish.user_state.in_usual_list:
            return float('-inf')
        
        # 基础分
        base_common = 50
        
        # 好吃加成
        taste_part = dish.safety.taste_base_score * 10
        
        # 本轮已出现惩罚
        shown_penalty = 20 if dish.user_state.shown_this_session else 0
        
        score = base_common + taste_part - shown_penalty
        return clamp(score)


class HappyScorer(BaseScorer):
    """快乐模式（口味优先）评分器"""
    
    def score(self, dish: Dish, context: UserContext) -> float:
        """快乐模式打分"""
        # 步骤1: 计算口味匹配度
        taste_match = self._calculate_taste_match(dish, context)
        
        # 步骤2: 计算快乐模式总分
        # 内部好吃评分标准化
        taste_base_norm = dish.safety.taste_base_score / 5 * 100
        
        # 风险惩罚
        risk_penalty = (dish.safety.risk_level - 1) * 10
        
        # 综合评分（线性加权）
        score = (0.5 * taste_match + 
                0.4 * taste_base_norm + 
                0.1 * (100 - risk_penalty))
        
        return clamp(score)
    
    def _calculate_taste_match(self, dish: Dish, context: UserContext) -> float:
        """计算口味匹配度"""
        taste_match = 50
        
        # 辣度相关调整
        taboos = context.taboos
        if taboos.no_spicy:
            if dish.taste.spicy <= 1:
                taste_match += 20
            elif dish.taste.spicy >= 3:
                taste_match -= 30
        elif taboos.no_too_spicy:
            if dish.taste.spicy <= 2:
                taste_match += 10
            elif dish.taste.spicy >= 4:
                taste_match -= 20
        
        # 重口/清淡偏好
        heavy_index = dish.taste.spicy + dish.taste.salty
        
        if context.flavor_preference == FlavorPreference.HEAVY:
            if heavy_index >= 6:
                taste_match += 20
            elif heavy_index <= 2:
                taste_match -= 10
        elif context.flavor_preference == FlavorPreference.LIGHT:
            if heavy_index <= 3:
                taste_match += 15
            elif heavy_index >= 7:
                taste_match -= 10
        
        return clamp(taste_match)


class HealthScorer(BaseScorer):
    """健康模式评分器"""
    
    def score(self, dish: Dish, context: UserContext) -> float:
        """健康模式打分"""
        # 步骤1: 计算健康基础分
        health_base = self._calculate_health_base(dish)
        
        # 步骤2: 根据健康目标调整
        final_score = self._adjust_by_health_goal(health_base, dish, context)
        
        return clamp(final_score)
    
    def _calculate_health_base(self, dish: Dish) -> float:
        """计算健康基础分"""
        # 蛋白加分
        protein_part = dish.nutrition.protein_level * 8
        
        # 饱腹加分
        satiety_part = dish.nutrition.satiety_level * 4
        
        # 含糖惩罚
        sugar_penalty = (dish.nutrition.sugar_level - 1) * 5
        
        # 油腻惩罚
        oil_penalty = (dish.nutrition.oil_level - 1) * 5
        
        # 加工度惩罚
        process_penalty = (dish.nutrition.processed_level - 1) * 4
        
        health_base = (50 + protein_part + satiety_part - 
                      sugar_penalty - oil_penalty - process_penalty)
        
        return health_base
    
    def _adjust_by_health_goal(self, health_base: float, dish: Dish, context: UserContext) -> float:
        """根据健康目标调整分数"""
        cal = dish.nutrition.calorie_level
        
        if context.health_goal == HealthGoal.CUT_FAT:
            # 减脂：惩罚高热量
            calorie_penalty_cut = max(0, (cal - 2) * 8)
            return health_base - calorie_penalty_cut
            
        elif context.health_goal == HealthGoal.MAINTAIN:
            # 维持：偏好中等热量
            calorie_center_bonus = -abs(cal - 3) * 5
            return health_base + calorie_center_bonus
            
        elif context.health_goal == HealthGoal.GAIN:
            # 增重：鼓励高热量
            calorie_bonus_gain = max(0, (cal - 3) * 8)
            return health_base + calorie_bonus_gain
            
        return health_base


class ConvenientScorer(BaseScorer):
    """方便模式评分器"""
    
    def score(self, dish: Dish, context: UserContext) -> float:
        """方便模式打分"""
        if context.place == SceneType.COOK:
            return self._score_cook_convenience(dish)
        else:
            return self._score_dine_takeaway_convenience(dish, context)
    
    def _score_dine_takeaway_convenience(self, dish: Dish, context: UserContext) -> float:
        """堂食/外卖场景便利性评分"""
        speed_part = dish.convenience.serving_speed * 15
        eat_conv_part = dish.convenience.eating_convenience * 10
        
        takeaway_bonus = 0
        if (context.place == SceneType.TAKEAWAY and 
            dish.convenience.good_for_takeaway):
            takeaway_bonus = 10
        
        raw_convenience = speed_part + eat_conv_part + takeaway_bonus
        convenience_score = raw_convenience / 135 * 100
        
        return clamp(convenience_score)
    
    def _score_cook_convenience(self, dish: Dish) -> float:
        """自己做场景便利性评分"""
        # 烹饪难度（越简单越好）
        cook_easy_part = (6 - dish.convenience.cook_difficulty) * 12
        
        # 时间档位
        time_level = dish.convenience.cook_time_level
        if time_level == CookTimeLevel.LESS_THAN_10:
            time_part = 40
        elif time_level == CookTimeLevel.BETWEEN_10_20:
            time_part = 25
        else:  # MORE_THAN_20
            time_part = 10
        
        raw_cook_convenience = cook_easy_part + time_part
        return clamp(raw_cook_convenience)


class ExploreScorer(BaseScorer):
    """随机探索模式评分器"""
    
    def score(self, dish: Dish, context: UserContext) -> float:
        """探索模式打分"""
        # 先计算快乐模式得分
        happy_scorer = HappyScorer()
        happy_score = happy_scorer.score(dish, context)
        
        # 计算新鲜感
        novelty = self._calculate_novelty(dish)
        
        # 综合评分
        score = 0.5 * happy_score + 0.5 * novelty
        
        return clamp(score)
    
    def _calculate_novelty(self, dish: Dish) -> float:
        """计算新鲜感"""
        if dish.user_state.in_usual_list:
            return 30
        elif not dish.user_state.shown_this_session:
            return 80
        else:
            return 50