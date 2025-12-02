"""
Data Loader Module

Handles loading and managing dish data.
"""

import json
import os
from typing import List
from src.models import Dish
from src.utils import debug, info, error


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
        debug(f"开始加载菜品数据: {json_path}")
        
        if not os.path.exists(json_path):
            error(f"菜品数据文件不存在: {json_path}")
            raise FileNotFoundError(f"菜品数据文件不存在: {json_path}")
        
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                dishes_data = json.load(f)
                debug(f"成功读取JSON文件，包含 {len(dishes_data) if isinstance(dishes_data, list) else '未知数量'} 条记录")
        except json.JSONDecodeError as e:
            error(f"JSON文件解析失败: {e}")
            raise
        except Exception as e:
            error(f"读取文件失败: {e}")
            raise
        
        dishes = []
        failed_count = 0
        
        for i, dish_data in enumerate(dishes_data):
            try:
                dish = Dish.from_dict(dish_data)
                dishes.append(dish)
                debug(f"成功加载菜品 {i+1}: {dish.name}")
            except Exception as e:
                failed_count += 1
                error(f"加载菜品 {dish_data.get('id', 'unknown')} 失败: {e}")
                continue
        
        info(f"菜品数据加载完成: 成功 {len(dishes)} 个, 失败 {failed_count} 个")
        return dishes
    
    @staticmethod
    def get_default_dishes() -> List[Dish]:
        """获取默认菜品数据"""
        debug("获取默认菜品数据")
        
        # 获取data目录路径
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.join(current_dir, '..')  # 回到what2eat-core根目录
        data_dir = os.path.join(project_root, 'data')
        dishes_path = os.path.join(data_dir, 'dishes.json')
        
        debug(f"默认菜品数据路径: {dishes_path}")
        
        return DishLoader.load_dishes_from_json(dishes_path)