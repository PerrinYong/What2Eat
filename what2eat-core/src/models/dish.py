"""
Dish Data Model

Based on the JSON structure from V1-功能-字段与评分模型设计-1.md
"""

from dataclasses import dataclass
from typing import List, Dict, Any
from enum import Enum


class MealType(Enum):
    """餐别类型"""
    BREAKFAST = "breakfast"
    LUNCH = "lunch"
    DINNER = "dinner"
    LATE_NIGHT = "late_night"


class SceneType(Enum):
    """用餐场景类型"""
    DINE_IN = "dine_in"
    TAKEAWAY = "takeaway"
    COOK = "cook"


class Heaviness(Enum):
    """轻重感"""
    LIGHT = "light"
    NORMAL = "normal"
    HEAVY = "heavy"


class CookTimeLevel(Enum):
    """烹饪时间档位"""
    LESS_THAN_10 = "<10"
    BETWEEN_10_20 = "10-20"
    MORE_THAN_20 = ">20"


@dataclass
class DishTaste:
    """口味数据结构"""
    sour: int = 0  # 酸味 0-5
    sweet: int = 0  # 甜味 0-5
    bitter: int = 0  # 苦味 0-5
    spicy: int = 0  # 辣味 0-5
    salty: int = 0  # 咸味 0-5
    style_tags: List[str] = None  # 风格标签，如 ["微辣", "重口"]
    
    def __post_init__(self):
        if self.style_tags is None:
            self.style_tags = []


@dataclass
class DishNutrition:
    """营养数据结构"""
    calorie_level: int = 3  # 热量档 1-5
    protein_level: int = 3  # 蛋白档 1-5
    carb_level: int = 3  # 碳水档 1-5
    fat_level: int = 3  # 脂肪档 1-5
    sugar_level: int = 2  # 含糖档 1-5
    oil_level: int = 3  # 油腻档 1-5
    processed_level: int = 3  # 加工度档 1-5
    satiety_level: int = 4  # 饱腹感 1-5
    heaviness: Heaviness = Heaviness.NORMAL  # 轻重感


@dataclass
class DishConvenience:
    """便利性数据结构"""
    serving_speed: int = 3  # 出餐速度 1-5
    eating_convenience: int = 4  # 吃起来方便程度 1-5
    good_for_takeaway: bool = True  # 是否适合外卖
    cook_difficulty: int = 3  # 自己做的复杂度 1-5
    cook_time_level: CookTimeLevel = CookTimeLevel.BETWEEN_10_20  # 烹饪时间档


@dataclass
class DishSafety:
    """安全性数据结构"""
    taste_base_score: int = 4  # 内部主观"好吃程度" 1-5
    risk_level: int = 2  # 踩雷风险 1-5 (1=几乎不踩雷)


@dataclass
class DishUserState:
    """用户状态数据结构"""
    in_usual_list: bool = False  # 是否在用户的"常吃清单"
    shown_this_session: bool = False  # 当前这一轮对话里是否已经推荐过


@dataclass
class Dish:
    """食物/菜品完整数据结构"""
    id: str
    name: str
    description: str = ""
    image_url: str = ""
    cuisine: str = ""  # 菜系，如 "中餐/川菜"
    category: str = ""  # 类别，如 "盖饭"
    suitable_meals: List[MealType] = None  # 适合的餐别
    suitable_scenes: List[SceneType] = None  # 适合的场景
    taste: DishTaste = None
    nutrition: DishNutrition = None
    convenience: DishConvenience = None
    safety: DishSafety = None
    user_state: DishUserState = None
    
    def __post_init__(self):
        if self.suitable_meals is None:
            self.suitable_meals = [MealType.LUNCH, MealType.DINNER]
        if self.suitable_scenes is None:
            self.suitable_scenes = [SceneType.DINE_IN, SceneType.TAKEAWAY]
        if self.taste is None:
            self.taste = DishTaste()
        if self.nutrition is None:
            self.nutrition = DishNutrition()
        if self.convenience is None:
            self.convenience = DishConvenience()
        if self.safety is None:
            self.safety = DishSafety()
        if self.user_state is None:
            self.user_state = DishUserState()
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        def enum_to_str(value):
            if isinstance(value, Enum):
                return value.value
            elif isinstance(value, list):
                return [enum_to_str(item) for item in value]
            return value
        
        def dataclass_to_dict(obj):
            if hasattr(obj, '__dataclass_fields__'):
                result = {}
                for field_name in obj.__dataclass_fields__:
                    field_value = getattr(obj, field_name)
                    if hasattr(field_value, '__dataclass_fields__'):
                        result[field_name] = dataclass_to_dict(field_value)
                    else:
                        result[field_name] = enum_to_str(field_value)
                return result
            return enum_to_str(obj)
        
        return dataclass_to_dict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Dish':
        """从字典格式创建Dish对象"""
        # 创建子对象
        taste_data = data.get('taste', {})
        taste = DishTaste(**taste_data)
        
        nutrition_data = data.get('nutrition', {})
        if 'heaviness' in nutrition_data:
            nutrition_data['heaviness'] = Heaviness(nutrition_data['heaviness'])
        nutrition = DishNutrition(**nutrition_data)
        
        convenience_data = data.get('convenience', {})
        if 'cook_time_level' in convenience_data:
            convenience_data['cook_time_level'] = CookTimeLevel(convenience_data['cook_time_level'])
        convenience = DishConvenience(**convenience_data)
        
        safety_data = data.get('safety', {})
        safety = DishSafety(**safety_data)
        
        user_state_data = data.get('user_state', {})
        user_state = DishUserState(**user_state_data)
        
        # 处理枚举类型
        suitable_meals = [MealType(meal) for meal in data.get('suitable_meals', ['lunch', 'dinner'])]
        suitable_scenes = [SceneType(scene) for scene in data.get('suitable_scenes', ['dine_in', 'takeaway'])]
        
        return cls(
            id=data['id'],
            name=data['name'],
            description=data.get('description', ''),
            image_url=data.get('image_url', ''),
            cuisine=data.get('cuisine', ''),
            category=data.get('category', ''),
            suitable_meals=suitable_meals,
            suitable_scenes=suitable_scenes,
            taste=taste,
            nutrition=nutrition,
            convenience=convenience,
            safety=safety,
            user_state=user_state
        )