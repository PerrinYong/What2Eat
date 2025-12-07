"""
Universal Scorer - 通用评分器

实现决策机制 v2 的通用评分流程：
1. 场景过滤（SceneFilter）
2. 硬性维度过滤（Hard Constraints）
3. 软性维度评分（Soft Dimension Scoring）
4. 模式特殊逻辑（Mode-specific Special）
"""

from typing import Dict, List, Optional
from src.decision.scoring import BaseScorer, clamp
from src.decision.scoring.dimension_scorer import DimensionScorer
from src.decision.filters import SceneFilter
from src.models import Dish, UserContext
from src.models.decision import DecisionResult
from src.models.context import ExploreRiskPreference
from src.utils import debug


class UniversalScorer(BaseScorer):
    """
    通用评分器 - 所有决策模式的统一基础
    
    实现完整的决策流程：
    1. 场景过滤 -> 2. 硬性维度过滤 -> 3. 软性维度评分 -> 4. 模式特殊逻辑
    """

    def __init__(self, mode_name: str):
        self.mode_name = mode_name
        self.dimension_scorer = DimensionScorer(mode_name)
        self.scene_filter = SceneFilter()

    def score(self, dish: Dish, context: UserContext) -> float:
        """基础评分接口"""
        # 场景过滤（单个菜品）
        if not self._check_scene_filter(dish, context):
            return float('-inf')
        
        # 通用维度评分
        base_score = self.dimension_scorer.score(dish, context)
        
        # 模式特殊逻辑
        return self._apply_mode_specific_logic(dish, context, base_score)
    
    def _check_scene_filter(self, dish: Dish, context: UserContext) -> bool:
        """检查单个菜品是否通过场景过滤"""
        # 这里可以添加场景相关的过滤逻辑
        # 目前简化处理，假设都通过
        return True
    
    def score_with_details(self, dish: Dish, context: UserContext) -> DecisionResult:
        """详细评分接口"""
        # 场景过滤
        if not self._check_scene_filter(dish, context):
            return DecisionResult(
                dish=dish,
                score=float('-inf'),
                reason="不符合场景要求",
                details={}
            )
        
        # 通用维度评分
        base_score = self.dimension_scorer.score(dish, context)
        
        if base_score == float('-inf'):
            return DecisionResult(
                dish=dish,
                score=float('-inf'), 
                reason="违反硬性约束",
                details={}
            )
        
        # 模式特殊逻辑
        final_score = self._apply_mode_specific_logic(dish, context, base_score)
        
        # 生成推荐理由和详情
        reason = self._generate_reason(dish, context, final_score)
        details = self._generate_details(dish, context, base_score, final_score)
        
        return DecisionResult(
            recommended_dish=dish,
            alternative_dishes=[],
            decision_mode=self.mode.value,
            reasoning=reason
        )
    
    def _apply_mode_specific_logic(self, dish: Dish, context: UserContext, base_score: float) -> float:
        """模式特殊逻辑（子类覆盖）"""
        return base_score
    
    def _generate_reason(self, dish: Dish, context: UserContext, score: float) -> str:
        """生成推荐理由（子类覆盖）"""
        return f"基于维度偏好评分: {score:.1f}"
    
    def _generate_details(self, dish: Dish, context: UserContext, base_score: float, final_score: float) -> dict:
        """生成详细信息（子类覆盖）"""
        return {
            "base_score": base_score,
            "final_score": final_score,
            "mode": self.mode_name
        }


class CommonModeScorer(UniversalScorer):
    """常吃模式评分器"""
    
    def __init__(self):
        super().__init__("common")
    
    def _apply_mode_specific_logic(self, dish: Dish, context: UserContext, base_score: float) -> float:
        """常吃模式特殊逻辑"""
        # 不在常吃列表中直接排除
        if not dish.user_state.in_usual_list:
            return float('-inf')
        
        # 本轮已出现惩罚
        if dish.user_state.shown_this_session:
            base_score -= 20.0
        
        return clamp(base_score, 0.0, 100.0)
    
    def _generate_reason(self, dish: Dish, context: UserContext, score: float) -> str:
        """生成常吃模式推荐理由"""
        return f"这是您的常吃菜品，熟悉的味道不会踩雷"


class HappyModeScorer(UniversalScorer):
    """快乐模式评分器"""
    
    def __init__(self):
        super().__init__("happy")
    
    def _apply_mode_specific_logic(self, dish: Dish, context: UserContext, base_score: float) -> float:
        """快乐模式特殊逻辑"""
        # 基于好吃度的额外加成
        taste_bonus = (dish.safety.taste_base_score - 3.0) * 5.0  # 好吃度3为中性
        
        # 风险惩罚
        risk_penalty = (dish.safety.risk_level - 1.0) * 3.0  # 风险1为最低
        
        adjusted_score = base_score + taste_bonus - risk_penalty
        
        return clamp(adjusted_score, 0.0, 100.0)
    
    def _generate_reason(self, dish: Dish, context: UserContext, score: float) -> str:
        """生成快乐模式推荐理由"""
        reasons = []
        
        # 基于维度偏好
        if hasattr(context, 'dimensions') and context.dimensions:
            strong_prefs = [name for name, pref in context.dimensions.items() 
                           if not pref.is_hard and abs(pref.value) >= 2.0]
            if strong_prefs:
                reasons.append(f"符合您在{', '.join(strong_prefs)}方面的偏好")
        
        # 基于好吃度
        if dish.safety.taste_base_score >= 4.0:
            reasons.append("这道菜的口味评分很高")
        
        # 基于风险
        if dish.safety.risk_level <= 2:
            reasons.append("比较安全不容易踩雷")
        
        if not reasons:
            reasons.append("综合口味匹配度较好")
        
        return "推荐理由: " + "，".join(reasons)


class ExploreModeScorer(UniversalScorer):
    """探索模式评分器"""
    
    def __init__(self):
        super().__init__("explore")
    
    def _apply_mode_specific_logic(self, dish: Dish, context: UserContext, base_score: float) -> float:
        """探索模式特殊逻辑"""
        # 新鲜度加成
        novelty_bonus = self._calculate_novelty_bonus(dish)
        
        # 探索风险偏好调整
        risk_adjustment = self._calculate_risk_adjustment(dish, context)
        
        adjusted_score = base_score + novelty_bonus + risk_adjustment
        
        return clamp(adjusted_score, 0.0, 100.0)
    
    def _calculate_novelty_bonus(self, dish: Dish) -> float:
        """计算新鲜度加成"""
        if not dish.user_state.in_usual_list:
            if not dish.user_state.shown_this_session:
                return 20.0  # 全新菜品
            else:
                return 10.0  # 非常吃但本轮已出现
        else:
            if not dish.user_state.shown_this_session:
                return 5.0   # 常吃但本轮未出现
            else:
                return -10.0 # 常吃且本轮已出现
    
    def _calculate_risk_adjustment(self, dish: Dish, context: UserContext) -> float:
        """计算风险偏好调整"""
        if not hasattr(context, 'explore_risk_preference'):
            return 0.0
        
        risk_level = dish.safety.risk_level
        
        if context.explore_risk_preference.value == "safe":
            # 安全偏好：低风险加分，高风险扣分
            return (3.0 - risk_level) * 3.0
        elif context.explore_risk_preference.value == "adventurous":
            # 冒险偏好：高风险加分
            return (risk_level - 3.0) * 2.0
        else:
            # 平衡偏好：中等风险最优
            return -abs(risk_level - 3.0) * 2.0
    
    def _generate_reason(self, dish: Dish, context: UserContext, score: float) -> str:
        """生成探索模式推荐理由"""
        if not dish.user_state.in_usual_list:
            return "探索新菜品，为您带来新的味觉体验"
        else:
            return "虽然是熟悉的菜品，但这次可以尝试不同的做法"


class ConvenientModeScorer(UniversalScorer):
    """方便模式评分器"""
    
    def __init__(self):
        super().__init__("convenient")
    
    def _apply_mode_specific_logic(self, dish: Dish, context: UserContext, base_score: float) -> float:
        """方便模式特殊逻辑"""
        # 重点关注便利性维度
        convenience_score = self._calculate_convenience_score(dish, context)
        
        # 便利性权重更高
        weighted_score = 0.3 * base_score + 0.7 * convenience_score
        
        # 时间压力调整
        if hasattr(context, 'time_pressure') and context.time_pressure.value == "very_hurry":
            # 非常赶时间时，进一步偏向快速选项
            speed_bonus = dish.convenience.serving_speed * 5.0
            weighted_score += speed_bonus
        
        return clamp(weighted_score, 0.0, 100.0)
    
    def _calculate_convenience_score(self, dish: Dish, context: UserContext) -> float:
        """计算便利性得分"""
        if context.place.value == "cook":
            # 自己做：关注烹饪难度和时间
            cook_ease = (6.0 - dish.convenience.cook_difficulty) / 5.0 * 100.0
            return cook_ease
        else:
            # 外卖/堂食：关注出餐速度和食用便利性
            speed_score = dish.convenience.serving_speed / 5.0 * 100.0
            eating_score = dish.convenience.eating_convenience / 5.0 * 100.0
            return (speed_score + eating_score) / 2.0
    
    def _generate_reason(self, dish: Dish, context: UserContext, score: float) -> str:
        """生成方便模式推荐理由"""
        if context.place.value == "cook":
            return "这道菜制作简单，能够快速完成"
        else:
            return "出餐快速，食用方便，适合快节奏生活"