"""
Data Loader Module

Handles loading and managing dish data.
"""

import json
import os
from typing import List, Optional, Dict, Any, Callable
from src.models import Dish, UserContext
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
    
    @staticmethod
    def create_service_provider(api_client: Optional[Callable[[UserContext], List[Dict[str, Any]]]] = None) -> Callable[[UserContext], List[Dish]]:
        """
        创建服务提供者回调函数
        
        Args:
            api_client: API客户端回调，接收UserContext返回菜品原始数据列表
            
        Returns:
            菜品提供者函数
        """
        def dish_provider(user_context: UserContext) -> List[Dish]:
            """菜品数据提供者"""
            debug(f"从服务获取菜品数据，用户模式: {user_context.mode.value}")
            
            try:
                if api_client:
                    # 使用自定义API客户端
                    debug("使用自定义API客户端获取数据")
                    dishes_data = api_client(user_context)
                else:
                    # 使用默认本地数据（模拟服务调用）
                    debug("使用默认本地数据模拟服务调用")
                    dishes_data = DishLoader._simulate_api_call(user_context)
                
                # 将原始数据转换为Dish对象
                dishes = []
                for dish_data in dishes_data:
                    try:
                        dish = Dish.from_dict(dish_data)
                        dishes.append(dish)
                    except Exception as e:
                        error(f"转换菜品数据失败: {e}")
                        continue
                
                info(f"从服务获取菜品完成: {len(dishes)} 道菜品")
                return dishes
                
            except Exception as e:
                error(f"服务获取菜品数据失败: {e}")
                # 降级为本地默认数据
                return DishLoader.get_default_dishes()
        
        return dish_provider
    
    @staticmethod
    def _simulate_api_call(user_context: UserContext) -> List[Dict[str, Any]]:
        """模拟服务API调用，返回过滤后的菜品原始数据"""
        debug("模拟服务API调用")
        
        # 先加载本地数据
        dishes = DishLoader.get_default_dishes()
        
        # TODO: 这里可以根据user_context进行服务端预过滤
        # 例如：根据用户地理位置、餐厅可用性等过滤
        
        # 转换为原始数据格式（模拟API返回）
        dishes_data = []
        for dish in dishes:
            # 这里可以添加一些服务端特有的字段
            dish_dict = {
                "id": dish.id,
                "name": dish.name,
                "description": dish.description,
                "cuisine": dish.cuisine,
                "category": dish.category,
                # TODO: 添加其他需要的字段
            }
            dishes_data.append(dish_dict)
        
        debug(f"模拟服务返回 {len(dishes_data)} 道菜品数据")
        return dishes_data