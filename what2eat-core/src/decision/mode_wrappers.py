"""
Mode-Specific Wrapper Scorers

Each mode wraps the generic dimension scorer with mode-specific adjustments.
This keeps the core dimension logic unified while allowing for mode customizations.
"""

from typing import List
from src.decision.scorers import BaseScorer
from src.decision.generic_scorer import GenericDimensionScorer
from src.decision.utils import clamp
from src.models import Dish, UserContext, DecisionMode
from src.utils import debug


class CommonWrapperScorer(BaseScorer):
    """常吃模式包装器：主要限制候选池为常吃清单"""
    
    def __init__(self, base_scorer: GenericDimensionScorer):
        self.base = base_scorer
    
    def score(self, dish: Dish, context: UserContext) -> float:
        # 常吃模式的硬性要求：必须在常吃清单中
        if not dish.user_state.in_usual_list:
            debug(f"常吃模式: 菜品 '{dish.name}' 不在常吃清单，直接排除")
            return float('-inf')  # 直接排除
        
        # 使用通用维度评分
        score = self.base.score(dish, context)
        
        # 可以添加一些常吃模式的特殊调整
        # 比如：根据历史偏好、最近吃过的频率等
        
        debug(f"常吃模式: 菜品 '{dish.name}' 最终得分: {score:.2f}")
        return score


class HappyWrapperScorer(BaseScorer):
    """快乐模式包装器：注重口感和满足感"""
    
    def __init__(self, base_scorer: GenericDimensionScorer):
        self.base = base_scorer
    
    def score(self, dish: Dish, context: UserContext) -> float:
        # 通用维度得分
        score = self.base.score(dish, context)
        
        # 快乐模式的特殊调整
        # 1. 对风险等级的惩罚（快乐模式避免踩雷）
        risk_level = getattr(dish.safety, "risk_level", 3)
        risk_penalty = (risk_level - 1) * 2  # 风险越高扣分越多
        score -= risk_penalty
        
        # 2. 对主观好吃程度的奖励
        taste_score = getattr(dish.safety, "taste_base_score", 3)
        taste_bonus = (taste_score - 3) * 3  # 好吃程度高的加分
        score += taste_bonus
        
        # 3. 饱腹感适中的奖励（快乐模式不要太撑也不要不够）
        satiety = getattr(dish.nutrition, "satiety_level", 3)
        if 3 <= satiety <= 4:  # 适中的饱腹感
            score += 5
        
        score = clamp(score, 0.0, 100.0)
        debug(f"快乐模式: 菜品 '{dish.name}' 调整后得分: {score:.2f} "
              f"(风险惩罚={risk_penalty:.1f}, 口感奖励={taste_bonus:.1f})")
        return score


class HealthWrapperScorer(BaseScorer):
    """健康模式包装器：注重营养和健康指标"""
    
    def __init__(self, base_scorer: GenericDimensionScorer):
        self.base = base_scorer
    
    def score(self, dish: Dish, context: UserContext) -> float:
        # 通用维度得分
        score = self.base.score(dish, context)
        
        # 健康模式的特殊调整
        # 1. 加工度惩罚（越加工越不健康）
        processed_level = getattr(dish.nutrition, "processed_level", 3)
        processed_penalty = (processed_level - 1) * 3
        score -= processed_penalty
        
        # 2. 蛋白质奖励
        protein_level = getattr(dish.nutrition, "protein_level", 3)
        protein_bonus = max(0, protein_level - 3) * 4
        score += protein_bonus
        
        # 3. 油腻度和糖分的双重惩罚
        oil_level = getattr(dish.nutrition, "oil_level", 3)
        sugar_level = getattr(dish.nutrition, "sugar_level", 3)
        unhealthy_penalty = (oil_level - 1) * 2 + (sugar_level - 1) * 2
        score -= unhealthy_penalty
        
        # 4. 根据健康目标调整热量评价
        calorie_level = getattr(dish.nutrition, "calorie_level", 3)
        if context.health_goal.value == "cut_fat":
            # 减脂：低热量加分
            calorie_adjustment = (3 - calorie_level) * 3
        elif context.health_goal.value == "gain":
            # 增重：高热量加分
            calorie_adjustment = (calorie_level - 3) * 2
        else:
            # 维持：中等热量最佳
            calorie_adjustment = -abs(calorie_level - 3) * 1
        score += calorie_adjustment
        
        score = clamp(score, 0.0, 100.0)
        debug(f"健康模式: 菜品 '{dish.name}' 调整后得分: {score:.2f}")
        return score


class ConvenientWrapperScorer(BaseScorer):
    """方便模式包装器：注重便利性和速度"""
    
    def __init__(self, base_scorer: GenericDimensionScorer):
        self.base = base_scorer
    
    def score(self, dish: Dish, context: UserContext) -> float:
        # 通用维度得分
        score = self.base.score(dish, context)
        
        # 方便模式的特殊调整
        # 1. 出餐速度奖励
        serving_speed = getattr(dish.convenience, "serving_speed", 3)
        speed_bonus = (serving_speed - 3) * 5
        score += speed_bonus
        
        # 2. 食用方便度奖励
        eating_convenience = getattr(dish.convenience, "eating_convenience", 3)
        convenience_bonus = (eating_convenience - 3) * 3
        score += convenience_bonus
        
        # 3. 时间压力相关调整
        if context.time_pressure.value == "very_hurry":
            # 很赶时间：更重视速度
            score += speed_bonus  # 双倍速度奖励
            
            # 复杂菜品额外惩罚
            cook_difficulty = getattr(dish.convenience, "cook_difficulty", 3)
            if cook_difficulty > 3:
                score -= (cook_difficulty - 3) * 8
        
        # 4. 外卖适宜性（如果是外卖场景）
        if context.place.value == "takeaway":
            is_good_for_takeaway = getattr(dish.convenience, "good_for_takeaway", True)
            if not is_good_for_takeaway:
                score -= 15  # 不适合外卖的惩罚
        
        score = clamp(score, 0.0, 100.0)
        debug(f"方便模式: 菜品 '{dish.name}' 调整后得分: {score:.2f}")
        return score


class ExploreWrapperScorer(BaseScorer):
    """探索模式包装器：在通用评分基础上加入新鲜度考虑"""
    
    def __init__(self, base_scorer: GenericDimensionScorer):
        self.base = base_scorer
    
    def score(self, dish: Dish, context: UserContext) -> float:
        # 通用维度得分
        score = self.base.score(dish, context)
        
        # 探索模式的特殊调整
        # 1. 新鲜度奖励：没吃过的菜品加分
        if not dish.user_state.in_usual_list:
            freshness_bonus = 10
            score += freshness_bonus
            debug(f"探索模式: 菜品 '{dish.name}' 获得新鲜度奖励 {freshness_bonus}")
        
        # 2. 本轮已显示过的惩罚
        if dish.user_state.shown_this_session:
            repetition_penalty = 20
            score -= repetition_penalty
            debug(f"探索模式: 菜品 '{dish.name}' 本轮已显示，扣分 {repetition_penalty}")
        
        # 3. 根据探索风险偏好调整风险容忍度
        risk_level = getattr(dish.safety, "risk_level", 3)
        if context.explore_risk_preference.value == "safe":
            # 安全偏好：风险惩罚较重
            risk_penalty = max(0, risk_level - 2) * 8
            score -= risk_penalty
        elif context.explore_risk_preference.value == "adventurous":
            # 冒险偏好：适度风险反而加分
            if 2 <= risk_level <= 3:
                score += 5  # 适度风险的奖励
        # balanced 模式保持中性，不额外调整
        
        # 4. 口感基础分的保底
        taste_score = getattr(dish.safety, "taste_base_score", 3)
        if taste_score < 3:
            # 口感太差的探索菜品仍要适度惩罚
            taste_penalty = (3 - taste_score) * 5
            score -= taste_penalty
        
        score = clamp(score, 0.0, 100.0)
        debug(f"探索模式: 菜品 '{dish.name}' 最终得分: {score:.2f}")
        return score