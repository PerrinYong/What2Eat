"""
Decision Engine

Main decision engine that orchestrates filtering, scoring, and recommendation logic.
"""

import random
from typing import List, Dict, Tuple
from src.models import Dish, UserContext, DecisionMode, DecisionResult, ExploreRiskPreference
from src.models.context import DimensionPreference
from src.decision.filters import SceneFilter
from src.decision.dimensions import DIMENSIONS, DimensionDef
from src.decision.utils import get_nested_attr
from src.decision.generic_scorer import GenericDimensionScorer
from src.decision.mode_wrappers import (
    CommonWrapperScorer, HappyWrapperScorer, HealthWrapperScorer,
    ConvenientWrapperScorer, ExploreWrapperScorer
)
from src.decision.scorers import BaseScorer
from src.decision.health_scorer import score_health
from src.utils import debug, info, error


class DecisionEngine:
    """决策引擎主类"""
    
    def __init__(self):
        self._scorers: Dict[DecisionMode, BaseScorer] = {}
    
    def _get_scorer(self, mode: DecisionMode) -> BaseScorer:
        """懒加载获取评分器"""
        if mode not in self._scorers:
            debug(f"创建评分器实例: {mode.value}")
            
            # 创建通用维度评分器
            generic_scorer = GenericDimensionScorer(mode.value)
            
            # 根据模式包装成对应的专用评分器
            if mode == DecisionMode.COMMON:
                self._scorers[mode] = CommonWrapperScorer(generic_scorer)
            elif mode == DecisionMode.HAPPY:
                self._scorers[mode] = HappyWrapperScorer(generic_scorer)
            elif mode == DecisionMode.HEALTH:
                self._scorers[mode] = HealthWrapperScorer(generic_scorer)
            elif mode == DecisionMode.CONVENIENT:
                self._scorers[mode] = ConvenientWrapperScorer(generic_scorer)
            elif mode == DecisionMode.EXPLORE:
                self._scorers[mode] = ExploreWrapperScorer(generic_scorer)
            else:
                error(f"未知的决策模式: {mode}")
                raise ValueError(f"未知的决策模式: {mode}")
        
        return self._scorers[mode]
    
    def decide(self, dishes: List[Dish], context: UserContext) -> DecisionResult:
        """
        主决策方法
        
        Args:
            dishes: 候选菜品列表
            context: 用户上下文
            
        Returns:
            决策结果
        """
        debug(f"开始决策过程 - 模式: {context.mode.value}, 原始菜品数: {len(dishes)}")
        
        # 步骤1: 场景过滤
        debug("步骤1: 开始场景过滤")
        filtered_dishes = SceneFilter.filter_dishes(dishes, context)
        debug(f"场景过滤后剩余菜品数: {len(filtered_dishes)}")
        
        if not filtered_dishes:
            # 如果没有符合条件的菜，返回空结果
            error("场景过滤后没有符合条件的菜品")
            return DecisionResult(
                recommended_dish=None,
                alternative_dishes=[],
                decision_mode=context.mode.value,
                reasoning="没有找到符合条件的菜品"
            )

        # 步骤1.5：硬性维度过滤
        debug("步骤1.5: 应用硬性维度过滤")
        filtered_dishes = self._apply_hard_constraints(filtered_dishes, context)
        debug(f"硬性维度过滤后菜品数: {len(filtered_dishes)}")
        
        if not filtered_dishes:
            error("所有菜品都被硬性条件过滤掉了")
            return DecisionResult(
                recommended_dish=None,
                alternative_dishes=[],
                decision_mode=context.mode.value,
                reasoning="没有找到满足硬性条件的菜品"
            )
        
        # 步骤2: 获取对应模式的评分器
        scorer = self._get_scorer(context.mode)
        debug(f"步骤2: 使用评分器 {scorer.__class__.__name__}")
        
        # 步骤3: 特殊处理探索模式的候选池构造
        if context.mode == DecisionMode.EXPLORE:
            debug("步骤3: 构造探索模式候选池")
            candidates = self._build_explore_candidates(filtered_dishes, context)
            debug(f"探索模式候选池菜品数: {len(candidates)}")
        else:
            debug("步骤3: 使用过滤后的菜品作为候选")
            candidates = filtered_dishes
        
        # 步骤4: 对每个候选计算分数
        debug(f"步骤4: 开始为 {len(candidates)} 个候选菜品评分")
        scored_dishes = []
        for dish in candidates:
            score = scorer.score(dish, context)
            debug(f"菜品 '{dish.name}' 得分: {score:.2f}")
            if score > float('-inf'):  # 排除无效的菜品（如常吃模式中不在常吃清单的菜）
                scored_dishes.append((dish, score))
        
        if not scored_dishes:
            error("没有找到有效的评分菜品")
            return DecisionResult(
                recommended_dish=None,
                alternative_dishes=[],
                decision_mode=context.mode.value,
                reasoning="没有找到合适的菜品"
            )
        
        # 步骤5: 按分值排序
        scored_dishes.sort(key=lambda x: x[1], reverse=True)
        debug(f"步骤5: 按分数排序后，最高分: {scored_dishes[0][1]:.2f}, 最低分: {scored_dishes[-1][1]:.2f}")
        
        # 步骤6: 在 Top N 内做随机选择 (抽卡感)
        debug("步骤6: 从高分菜品中随机选择")
        selected_dishes = self._random_select_from_top(scored_dishes, top_n=8, select_count=3)
        debug(f"选中菜品数量: {len(selected_dishes)}")
        
        # 步骤7: 构造结果
        if selected_dishes:
            recommended = selected_dishes[0]
            alternatives = selected_dishes[1:] if len(selected_dishes) > 1 else []
            
            debug(f"推荐菜品: {recommended.name}")
            debug(f"备选菜品数量: {len(alternatives)}")
            
            # 标记本轮已显示
            for dish in selected_dishes:
                dish.user_state.shown_this_session = True
                debug(f"标记菜品 '{dish.name}' 为已显示")
            
            reasoning = self._generate_reasoning(recommended, context)
            debug(f"生成推荐理由: {reasoning}")
            
            # 如果是健康模式，获取详细的健康推荐信息
            health_recommendations = None
            if context.mode == DecisionMode.HEALTH:
                health_recommendations = self._get_health_recommendations(recommended, context)
            
            result = DecisionResult(
                recommended_dish=recommended,
                alternative_dishes=alternatives,
                decision_mode=context.mode.value,
                reasoning=reasoning,
                health_recommendations=health_recommendations
            )
            info(f"决策完成 - 推荐: {recommended.name}, 备选数: {len(alternatives)}")
            return result
        
        error("无法生成推荐结果")
        return DecisionResult(
            recommended_dish=None,
            alternative_dishes=[],
            decision_mode=context.mode.value,
            reasoning="无法生成推荐"
        )
    
    def _apply_hard_constraints(self, dishes: List[Dish], context: UserContext) -> List[Dish]:
        """应用所有硬性维度，过滤掉不满足的菜品"""
        if not context.dimensions:
            debug("没有维度偏好，跳过硬性约束过滤")
            return dishes
        
        hard_prefs = {
            name: pref
            for name, pref in context.dimensions.items()
            if pref.is_hard
        }
        
        if not hard_prefs:
            debug("没有硬性维度偏好，跳过硬性约束过滤")
            return dishes

        debug(f"应用 {len(hard_prefs)} 个硬性约束: {list(hard_prefs.keys())}")

        def passes_all_hard_constraints(dish: Dish) -> bool:
            """检查菜品是否通过所有硬性约束"""
            for dim_name, pref in hard_prefs.items():
                dim_def = DIMENSIONS.get(dim_name)
                if not dim_def:
                    debug(f"未找到维度定义: {dim_name}，跳过检查")
                    continue
                
                if not self._check_hard_constraint(dim_def, pref, dish):
                    debug(f"菜品 '{dish.name}' 不满足硬性约束 '{dim_name}'")
                    return False
            return True

        filtered = [dish for dish in dishes if passes_all_hard_constraints(dish)]
        debug(f"硬性约束过滤: {len(dishes)} → {len(filtered)} 道菜品")
        return filtered

    def _check_hard_constraint(self, dim_def: DimensionDef,
                              pref: DimensionPreference, dish: Dish) -> bool:
        """
        检查单个硬性约束
        
        Args:
            dim_def: 维度定义
            pref: 用户偏好（硬性）
            dish: 菜品对象
            
        Returns:
            是否通过硬性约束
        """
        dish_value = get_nested_attr(dish, dim_def.dish_field, None)
        if dish_value is None:
            debug(f"菜品 '{dish.name}' 缺少维度 '{dim_def.name}' 数据，视为不通过")
            return False  # 没数据就当不通过

        # 针对某些维度的自定义硬性规则
        if dim_def.name == "spicy":
            # 辣度硬性约束的特殊处理
            if pref.value == 0:
                # 一点辣都不行
                return dish_value <= 0.0
            elif pref.value == 1:
                # 最多微辣
                return dish_value <= 1.0
            else:
                # 其它情况当作软性处理，这里不做硬过滤
                return True

        # 通用硬性规则
        if pref.value <= 0:
            # value<=0 表示不启用硬性约束，只做软性
            return True

        # 基于维度方向的通用规则
        v_min, v_max = dim_def.value_range
        mid = (v_min + v_max) / 2.0

        if dim_def.score_type == "monotonic":
            if dim_def.direction > 0:
                # 越大越好的维度，硬性要求至少达到中位数
                return dish_value >= mid
            else:
                # 越小越好的维度，硬性要求不超过中位数
                return dish_value <= mid
        else:
            # target_match 类型的维度，硬性要求与理想值的距离不超过一定范围
            # 将偏好值映射为目标值
            norm = (pref.value + 3.0) / 6.0
            target = v_min + norm * (v_max - v_min)
            # 允许的偏离范围：总范围的1/4
            tolerance = (v_max - v_min) * 0.25
            return abs(dish_value - target) <= tolerance
    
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
        debug(f"随机选择参数: 总数={len(scored_dishes)}, 高分范围={top_n}, 选择数量={select_count}")
        
        top_dishes = [dish for dish, score in scored_dishes[:top_n]]
        debug(f"高分候选: {[dish.name for dish in top_dishes]}")
        
        if len(top_dishes) <= select_count:
            debug(f"候选数量不足，直接返回全部 {len(top_dishes)} 个")
            return top_dishes
        
        # 加权随机：分数越高，被选中概率越大
        weights = []
        for i, (dish, score) in enumerate(scored_dishes[:top_n]):
            # 排名越靠前权重越大
            weight = top_n - i
            weights.append(weight)
        
        debug(f"权重分布: {weights[:5]}...")  # 显示前5个权重
        
        selected = []
        available_dishes = top_dishes.copy()
        available_weights = weights.copy()
        
        debug("开始加权随机选择")
        for i in range(min(select_count, len(available_dishes))):
            chosen_dish = random.choices(available_dishes, weights=available_weights)[0]
            chosen_idx = available_dishes.index(chosen_dish)
            
            debug(f"第{i+1}次选择: {chosen_dish.name}")
            selected.append(chosen_dish)
            available_dishes.pop(chosen_idx)
            available_weights.pop(chosen_idx)
        
        debug(f"随机选择完成，选中: {[dish.name for dish in selected]}")
        return selected
    
    def _generate_reasoning(self, dish: Dish, context: UserContext) -> str:
        """生成推荐理由"""
        debug(f"生成菜品 '{dish.name}' 的推荐理由, 模式: {context.mode.value}")
        
        mode_reasons = {
            DecisionMode.COMMON: f"从您的常吃清单中为您推荐，{dish.name}是您之前喜欢的选择",
            DecisionMode.HAPPY: f"基于您的口味偏好，{dish.name}应该很合您胃口",
            DecisionMode.HEALTH: f"根据您的健康目标，{dish.name}营养搭配比较合理",
            DecisionMode.CONVENIENT: f"考虑到便利性，{dish.name}比较适合快速解决",
            DecisionMode.EXPLORE: f"为您推荐一个新选择，{dish.name}值得一试"
        }
        
        base_reason = mode_reasons.get(context.mode, f"为您推荐 {dish.name}")
        debug(f"基础理由: {base_reason}")
        
        # 添加一些具体的特征描述
        features = []
        if dish.cuisine:
            features.append(dish.cuisine)
        if hasattr(dish.taste, 'style_tags') and dish.taste.style_tags:
            features.extend(dish.taste.style_tags[:2])  # 最多取2个标签
        
        if features:
            feature_desc = "、".join(features)
            final_reason = f"{base_reason}，{feature_desc}"
            debug(f"添加特征描述: {feature_desc}")
        else:
            final_reason = base_reason
            debug("无特征描述可添加")
        
        debug(f"最终推荐理由: {final_reason}")
        return final_reason
    
    def _get_health_recommendations(self, dish: Dish, context: UserContext) -> Dict:
        """获取健康模式的详细推荐信息"""
        debug(f"获取菜品 '{dish.name}' 的健康推荐信息")
        
        # 如果已经存储了推荐信息，直接使用
        if hasattr(dish, '_health_recommendation'):
            health_recommendation = dish._health_recommendation
        else:
            # 重新计算
            health_recommendation = score_health(context, dish)
        
        if health_recommendation:
            debug("成功获取健康推荐信息")
            return health_recommendation.to_dict()
        else:
            debug("未找到健康推荐信息")
            return None