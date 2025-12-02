"""
Scene and Context Filters

Implements the unified preprocessing filters described in the design document.
This includes meal type, scene, fullness level, and taboo filtering.
"""

from typing import List
from src.models import Dish, UserContext, MealType, SceneType, FullnessLevel


class SceneFilter:
    """场景过滤器 - 统一预处理过滤逻辑"""
    
    @staticmethod
    def filter_dishes(dishes: List[Dish], context: UserContext) -> List[Dish]:
        """
        对菜品列表进行场景过滤
        
        Args:
            dishes: 原始菜品列表
            context: 用户上下文
            
        Returns:
            过滤后的菜品列表
        """
        filtered = []
        
        for dish in dishes:
            # 1. 餐别过滤
            if not SceneFilter._check_meal_type(dish, context):
                continue
                
            # 2. 场景过滤 
            if not SceneFilter._check_scene(dish, context):
                continue
                
            # 3. 饭量/轻重感过滤
            if not SceneFilter._check_fullness_level(dish, context):
                continue
                
            # 4. 禁忌过滤
            if not SceneFilter._check_taboos(dish, context):
                continue
                
            filtered.append(dish)
            
        return filtered
    
    @staticmethod
    def _check_meal_type(dish: Dish, context: UserContext) -> bool:
        """检查餐别匹配"""
        return context.meal_type in dish.suitable_meals
    
    @staticmethod
    def _check_scene(dish: Dish, context: UserContext) -> bool:
        """检查场景匹配"""
        return context.place in dish.suitable_scenes
    
    @staticmethod
    def _check_fullness_level(dish: Dish, context: UserContext) -> bool:
        """检查饭量/轻重感匹配"""
        if context.fullness_level == FullnessLevel.LIGHT:
            # 垫肚子：过滤掉饱腹感>=5且轻重感=heavy的菜
            if (dish.nutrition.satiety_level >= 5 and 
                dish.nutrition.heaviness.value == "heavy"):
                return False
                
        elif context.fullness_level == FullnessLevel.HEAVY:
            # 吃饱一点：过滤掉饱腹感<=2且轻重感=light的菜
            if (dish.nutrition.satiety_level <= 2 and 
                dish.nutrition.heaviness.value == "light"):
                return False
                
        return True
    
    @staticmethod
    def _check_taboos(dish: Dish, context: UserContext) -> bool:
        """检查禁忌"""
        taboos = context.taboos
        
        # 辣度禁忌
        if taboos.no_spicy and dish.taste.spicy >= 2:
            return False
        if taboos.no_too_spicy and dish.taste.spicy >= 4:
            return False
            
        # 油腻禁忌  
        if taboos.no_too_greasy and dish.nutrition.oil_level >= 4:
            return False
            
        # 咸度禁忌
        if taboos.no_too_salty and dish.taste.salty >= 4:
            return False
            
        # 食材禁忌 (这里简化处理，后续可以加入ingredient_tags)
        # TODO: 实现具体的食材标签匹配逻辑
        
        return True