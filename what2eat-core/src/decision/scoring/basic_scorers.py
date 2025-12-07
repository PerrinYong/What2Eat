"""
Basic Mode Scorers

Traditional mode-specific scoring implementations for simple decision modes.
These implement straightforward scoring logic without complex details.
"""

from src.decision.scoring import BaseScorer, clamp
from src.models import Dish, UserContext, FlavorPreference, HealthGoal, SceneType
from src.models.dish import CookTimeLevel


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
    """快乐模式（口味优先）评分器 - 基于维度系统的精细味道匹配"""
    
    def score(self, dish: Dish, context: UserContext) -> float:
        """快乐模式打分"""
        # 步骤1: 计算口味匹配度（新版算法）
        taste_match = self._calculate_taste_match_v2(dish, context)
        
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
    
    def _calculate_taste_match_v2(self, dish: Dish, context: UserContext) -> float:
        """计算口味匹配度 - 基于维度系统的新版算法"""
        taste_match = 50.0  # 基线分数
        
        # 1. 禁忌检查（硬性过滤）
        if not self._check_taboos(dish, context):
            return float('-inf')  # 违反禁忌直接排除
        
        # 2. 整体口味偏好（flavor_preference）
        taste_match += self._score_flavor_preference(dish, context)
        
        # 3. 维度匹配（dimensions系统）
        taste_match += self._score_dimensions_match(dish, context)
        
        return clamp(taste_match, 0.0, 100.0)
    
    def _check_taboos(self, dish: Dish, context: UserContext) -> bool:
        """检查是否违反禁忌"""
        taboos = context.taboos
        
        # 辣度禁忌
        if taboos.no_spicy and dish.taste.spicy > 0:
            return False
        if taboos.no_too_spicy and dish.taste.spicy >= 4:
            return False
        
        # 油腻禁忌
        if taboos.no_too_greasy and dish.nutrition.oil_level >= 5:
            return False
            
        return True
    
    def _score_flavor_preference(self, dish: Dish, context: UserContext) -> float:
        """整体口味偏好评分"""
        if not hasattr(context, 'flavor_preference') or context.flavor_preference is None:
            return 0.0
            
        # 计算菜品重口程度
        heavy_index = dish.taste.spicy + dish.taste.salty
        
        if context.flavor_preference == FlavorPreference.HEAVY:
            if heavy_index >= 6:
                return 20.0
            elif heavy_index <= 2:
                return -10.0
            else:
                return 5.0
        elif context.flavor_preference == FlavorPreference.LIGHT:
            if heavy_index <= 3:
                return 15.0
            elif heavy_index >= 7:
                return -10.0
            else:
                return 0.0
        
        return 0.0  # NONE或其他情况
    
    def _score_dimensions_match(self, dish: Dish, context: UserContext) -> float:
        """维度匹配评分"""
        if not hasattr(context, 'dimensions') or not context.dimensions:
            return 0.0
        
        total_score = 0.0
        dimension_count = 0
        
        # 辣度维度
        if 'spicy' in context.dimensions:
            score = self._score_spicy_dimension(dish, context.dimensions['spicy'])
            if score is not None:
                total_score += score
                dimension_count += 1
        
        # 油腻维度
        if 'oil' in context.dimensions:
            score = self._score_oil_dimension(dish, context.dimensions['oil'])
            if score is not None:
                total_score += score
                dimension_count += 1
        
        # 蛋白质维度
        if 'protein' in context.dimensions:
            score = self._score_protein_dimension(dish, context.dimensions['protein'])
            if score is not None:
                total_score += score
                dimension_count += 1
        
        # 味道维度（甜/咸/酸）
        for taste_dim in ['sweet', 'salty', 'sour']:
            if taste_dim in context.dimensions:
                score = self._score_taste_dimension(dish, context.dimensions[taste_dim], taste_dim)
                if score is not None:
                    total_score += score
                    dimension_count += 1
        
        # 返回平均分（如果有维度的话）
        return total_score / max(dimension_count, 1) if dimension_count > 0 else 0.0
    
    def _score_spicy_dimension(self, dish, dimension_pref) -> float:
        """辣度维度评分"""
        if dimension_pref.is_hard:
            # 硬性要求应该在禁忌检查阶段处理
            return None
            
        # 菜品辣度归一化到 [-2, 3] 范围
        dish_spicy_norm = dish.taste.spicy - 2  # 0→-2, 2→0, 5→3
        pref_spicy = dimension_pref.value  # -2 ~ 3
        
        delta = abs(dish_spicy_norm - pref_spicy)
        
        if delta <= 0.5:
            return 20.0  # 完美匹配
        elif delta <= 1.5:
            return 8.0   # 还不错
        elif delta <= 2.5:
            return 0.0   # 一般
        else:
            return -15.0  # 不合胃口
    
    def _score_oil_dimension(self, dish, dimension_pref) -> float:
        """油腻维度评分"""
        if dimension_pref.is_hard:
            return None
            
        # 菜品油腻度归一化到 [-2, 2] 范围
        dish_oil_norm = dish.nutrition.oil_level - 3  # 1→-2, 3→0, 5→2
        pref_oil = dimension_pref.value  # -2, 0, 1
        
        delta = abs(dish_oil_norm - pref_oil)
        
        if delta <= 0.5:
            return 15.0
        elif delta <= 1.5:
            return 5.0
        else:
            return -10.0
    
    def _score_protein_dimension(self, dish, dimension_pref) -> float:
        """蛋白质维度评分"""
        if dimension_pref.is_hard:
            return None
            
        # 菜品蛋白质归一化到 [-2, 2] 范围
        dish_protein_norm = dish.nutrition.protein_level - 3  # 1→-2, 3→0, 5→2
        pref_protein = dimension_pref.value  # -1, 0, 2
        
        delta = abs(dish_protein_norm - pref_protein)
        
        if delta <= 0.5:
            return 12.0
        elif delta <= 1.5:
            return 4.0
        else:
            return -8.0
    
    def _score_taste_dimension(self, dish, dimension_pref, taste_type: str) -> float:
        """味道维度评分（甜/咸/酸）"""
        if dimension_pref.is_hard:
            return None
            
        # 获取对应的味道值
        if taste_type == 'sweet':
            dish_value = dish.taste.sweet
        elif taste_type == 'salty':
            dish_value = dish.taste.salty
        elif taste_type == 'sour':
            dish_value = dish.taste.sour
        else:
            return None
        
        # 菜品味道值归一化到 [-2.5, 2.5] 范围
        dish_taste_norm = dish_value - 2.5  # 0→-2.5, 5→2.5
        pref_taste = dimension_pref.value  # 通常是1.5
        
        delta = abs(dish_taste_norm - pref_taste)
        
        if delta <= 0.5:
            return 12.0
        elif delta <= 1.5:
            return 5.0
        else:
            return -8.0
    
    def _calculate_taste_match(self, dish: Dish, context: UserContext) -> float:
        """旧版口味匹配算法（保持向后兼容）"""
        return self._calculate_taste_match_v2(dish, context)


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
            time_part = 20
        else:  # MORE_THAN_20
            time_part = 0
        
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
            return 30  # 常吃的新鲜感较低
        elif not dish.user_state.shown_this_session:
            return 80  # 本轮未出现过，新鲜感高
        else:
            return 10  # 本轮已出现，新鲜感很低