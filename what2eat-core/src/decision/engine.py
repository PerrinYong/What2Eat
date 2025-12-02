"""
Decision Engine

Main decision engine that orchestrates filtering, scoring, and recommendation logic.
"""

import random
from typing import List, Dict, Tuple
from src.models import Dish, UserContext, DecisionMode, DecisionResult, ExploreRiskPreference
from src.decision.filters import SceneFilter
from src.decision.scorers import (
    BaseScorer, CommonScorer, HappyScorer, HealthScorer, 
    ConvenientScorer, ExploreScorer
)


class DecisionEngine:
    """决策引擎主类"""
    
    def __init__(self):
        self.scorers: Dict[DecisionMode, BaseScorer] = {
            DecisionMode.COMMON: CommonScorer(),
            DecisionMode.HAPPY: HappyScorer(), 
            DecisionMode.HEALTH: HealthScorer(),
            DecisionMode.CONVENIENT: ConvenientScorer(),
            DecisionMode.EXPLORE: ExploreScorer()
        }
    
    def decide(self, dishes: List[Dish], context: UserContext) -> DecisionResult:
        """
        主决策方法
        
        Args:
            dishes: 候选菜品列表
            context: 用户上下文
            
        Returns:
            决策结果
        """
        # 步骤1: 场景过滤
        filtered_dishes = SceneFilter.filter_dishes(dishes, context)
        
        if not filtered_dishes:
            # 如果没有符合条件的菜，返回空结果
            return DecisionResult(
                recommended_dish=None,
                alternative_dishes=[],
                decision_mode=context.mode.value,
                reasoning="没有找到符合条件的菜品"
            )
        
        # 步骤2: 获取对应模式的评分器
        scorer = self.scorers[context.mode]
        
        # 步骤3: 特殊处理探索模式的候选池构造
        if context.mode == DecisionMode.EXPLORE:
            candidates = self._build_explore_candidates(filtered_dishes, context)
        else:
            candidates = filtered_dishes
        
        # 步骤4: 对每个候选计算分数
        scored_dishes = []
        for dish in candidates:
            score = scorer.score(dish, context)
            if score > float('-inf'):  # 排除无效的菜品（如常吃模式中不在常吃清单的菜）
                scored_dishes.append((dish, score))
        
        if not scored_dishes:
            return DecisionResult(
                recommended_dish=None,
                alternative_dishes=[],
                decision_mode=context.mode.value,
                reasoning="没有找到合适的菜品"
            )
        
        # 步骤5: 按分值排序
        scored_dishes.sort(key=lambda x: x[1], reverse=True)
        
        # 步骤6: 在 Top N 内做随机选择 (抽卡感)
        selected_dishes = self._random_select_from_top(scored_dishes, top_n=8, select_count=3)
        
        # 步骤7: 构造结果
        if selected_dishes:
            recommended = selected_dishes[0]
            alternatives = selected_dishes[1:] if len(selected_dishes) > 1 else []
            
            # 标记本轮已显示
            for dish in selected_dishes:
                dish.user_state.shown_this_session = True
            
            reasoning = self._generate_reasoning(recommended, context)
            
            return DecisionResult(
                recommended_dish=recommended,
                alternative_dishes=alternatives,
                decision_mode=context.mode.value,
                reasoning=reasoning
            )
        
        return DecisionResult(
            recommended_dish=None,
            alternative_dishes=[],
            decision_mode=context.mode.value,
            reasoning="无法生成推荐"
        )
    
    def _build_explore_candidates(self, dishes: List[Dish], context: UserContext) -> List[Dish]:
        """为探索模式构建候选池"""
        # 分类：安全菜 vs 探索菜
        safe_dishes = []
        explore_dishes = []
        
        for dish in dishes:
            if (dish.user_state.in_usual_list and 
                dish.safety.risk_level <= 3):
                safe_dishes.append(dish)
            elif (not dish.user_state.in_usual_list and 
                  dish.safety.risk_level <= 3 and 
                  not dish.user_state.shown_this_session):
                explore_dishes.append(dish)
        
        # 根据风险偏好决定比例
        preference = context.explore_risk_preference
        if preference == ExploreRiskPreference.SAFE:
            safe_ratio, explore_ratio = 0.4, 0.6
        elif preference == ExploreRiskPreference.BALANCED:
            safe_ratio, explore_ratio = 0.2, 0.8
        else:  # ADVENTUROUS
            safe_ratio, explore_ratio = 0.1, 0.9
            # 允许风险等级4的菜
            for dish in dishes:
                if (not dish.user_state.in_usual_list and 
                    dish.safety.risk_level <= 4 and 
                    not dish.user_state.shown_this_session and 
                    dish not in explore_dishes):
                    explore_dishes.append(dish)
        
        # 按比例选择
        total_count = min(20, len(safe_dishes) + len(explore_dishes))
        safe_count = int(total_count * safe_ratio)
        explore_count = total_count - safe_count
        
        selected_safe = random.sample(safe_dishes, min(safe_count, len(safe_dishes)))
        selected_explore = random.sample(explore_dishes, min(explore_count, len(explore_dishes)))
        
        return selected_safe + selected_explore
    
    def _random_select_from_top(self, scored_dishes: List[Tuple[Dish, float]], 
                               top_n: int, select_count: int) -> List[Dish]:
        """从Top N中随机选择"""
        top_dishes = [dish for dish, score in scored_dishes[:top_n]]
        
        if len(top_dishes) <= select_count:
            return top_dishes
        
        # 加权随机：分数越高，被选中概率越大
        weights = []
        for i, (dish, score) in enumerate(scored_dishes[:top_n]):
            # 排名越靠前权重越大
            weight = top_n - i
            weights.append(weight)
        
        selected = []
        available_dishes = top_dishes.copy()
        available_weights = weights.copy()
        
        for _ in range(min(select_count, len(available_dishes))):
            chosen_dish = random.choices(available_dishes, weights=available_weights)[0]
            chosen_idx = available_dishes.index(chosen_dish)
            
            selected.append(chosen_dish)
            available_dishes.pop(chosen_idx)
            available_weights.pop(chosen_idx)
        
        return selected
    
    def _generate_reasoning(self, dish: Dish, context: UserContext) -> str:
        """生成推荐理由"""
        mode_reasons = {
            DecisionMode.COMMON: f"从您的常吃清单中为您推荐，{dish.name}是您之前喜欢的选择",
            DecisionMode.HAPPY: f"基于您的口味偏好，{dish.name}应该很合您胃口",
            DecisionMode.HEALTH: f"根据您的健康目标，{dish.name}营养搭配比较合理",
            DecisionMode.CONVENIENT: f"考虑到便利性，{dish.name}比较适合快速解决",
            DecisionMode.EXPLORE: f"为您推荐一个新选择，{dish.name}值得一试"
        }
        
        base_reason = mode_reasons.get(context.mode, f"为您推荐 {dish.name}")
        
        # 添加一些具体的特征描述
        features = []
        if dish.cuisine:
            features.append(dish.cuisine)
        if hasattr(dish.taste, 'style_tags') and dish.taste.style_tags:
            features.extend(dish.taste.style_tags[:2])  # 最多取2个标签
        
        if features:
            feature_desc = "、".join(features)
            return f"{base_reason}，{feature_desc}"
        
        return base_reason