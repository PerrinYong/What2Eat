"""
Decision Utility Functions

Common utility functions for dimension-based decision making.
"""

from typing import Any


def get_nested_attr(obj: Any, path: str, default: Any = None) -> Any:
    """
    从对象中获取嵌套属性值
    
    Args:
        obj: 目标对象
        path: 属性路径，如 'taste.spicy' 或 'nutrition.oil_level'
        default: 默认值
        
    Returns:
        属性值或默认值
        
    Examples:
        get_nested_attr(dish, 'taste.spicy', 0)  # 获取 dish.taste.spicy
        get_nested_attr(dish, 'nutrition.oil_level', 3)  # 获取 dish.nutrition.oil_level
    """
    if obj is None or not path:
        return default
    
    current = obj
    for part in path.split("."):
        if current is None:
            return default
        
        if isinstance(current, dict):
            current = current.get(part)
        else:
            current = getattr(current, part, None)
    
    return default if current is None else current


def clamp(value: float, min_val: float = 0.0, max_val: float = 100.0) -> float:
    """
    将值限制在指定范围内
    
    Args:
        value: 要限制的值
        min_val: 最小值
        max_val: 最大值
        
    Returns:
        限制后的值
    """
    return max(min_val, min(max_val, value))


def normalize_to_range(value: float, from_min: float, from_max: float, 
                      to_min: float = 0.0, to_max: float = 1.0) -> float:
    """
    将值从一个范围标准化到另一个范围
    
    Args:
        value: 要标准化的值
        from_min: 原始范围最小值
        from_max: 原始范围最大值
        to_min: 目标范围最小值
        to_max: 目标范围最大值
        
    Returns:
        标准化后的值
    """
    if from_max == from_min:
        return (to_min + to_max) / 2.0
    
    # 先归一化到 [0,1]
    normalized = (value - from_min) / (from_max - from_min)
    normalized = max(0.0, min(1.0, normalized))
    
    # 再映射到目标范围
    return to_min + normalized * (to_max - to_min)