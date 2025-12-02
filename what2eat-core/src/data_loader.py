"""
Data Loader Module

Handles loading and managing dish data.
"""

import json
import os
from typing import List
from src.models import Dish


class DishLoader:
    """菜品数据加载器"""
    
    @staticmethod
    def load_dishes_from_json(json_path: str) -> List[Dish]:
        """
        从JSON文件加载菜品数据
        
        Args:
            json_path: JSON文件路径
            
        Returns:
            菜品对象列表
        """
        if not os.path.exists(json_path):
            raise FileNotFoundError(f"菜品数据文件不存在: {json_path}")
        
        with open(json_path, 'r', encoding='utf-8') as f:
            dishes_data = json.load(f)
        
        dishes = []
        for dish_data in dishes_data:
            try:
                dish = Dish.from_dict(dish_data)
                dishes.append(dish)
            except Exception as e:
                print(f"加载菜品 {dish_data.get('id', 'unknown')} 失败: {e}")
                continue
        
        return dishes
    
    @staticmethod
    def get_default_dishes() -> List[Dish]:
        """获取默认菜品数据"""
        # 获取data目录路径
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.join(current_dir, '..')  # 回到what2eat-core根目录
        data_dir = os.path.join(project_root, 'data')
        dishes_path = os.path.join(data_dir, 'dishes.json')
        
        return DishLoader.load_dishes_from_json(dishes_path)