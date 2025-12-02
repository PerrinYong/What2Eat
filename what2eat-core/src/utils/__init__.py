"""
Logger Utility

提供统一的日志管理功能，支持Debug、Info、Error三个级别
"""

import os
import sys
import datetime
from enum import Enum
from typing import Any


class LogLevel(Enum):
    """日志级别枚举"""
    DEBUG = 0
    INFO = 1
    ERROR = 2


class LogUtil:
    """日志工具单例类"""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(LogUtil, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self.debug_mode = False  # 默认关闭Debug模式
        self.log_to_file = False  # 是否输出到文件
        self.log_file_path = ""
        self.show_timestamp = True  # 是否显示时间戳
        self.show_level = True  # 是否显示级别
        
        # 从环境变量读取配置
        self._load_config_from_env()
        
        self._initialized = True
    
    def _load_config_from_env(self):
        """从环境变量加载配置"""
        # 检查DEBUG环境变量
        debug_env = os.getenv('WHAT2EAT_DEBUG', 'false').lower()
        self.debug_mode = debug_env in ('true', '1', 'yes', 'on')
        
        # 检查日志文件配置
        log_file = os.getenv('WHAT2EAT_LOG_FILE', '')
        if log_file:
            self.log_to_file = True
            self.log_file_path = log_file
    
    def set_debug_mode(self, enabled: bool):
        """设置是否启用Debug模式"""
        self.debug_mode = enabled
    
    def set_log_file(self, file_path: str):
        """设置日志文件路径"""
        self.log_to_file = True
        self.log_file_path = file_path
    
    def _should_log(self, level: LogLevel) -> bool:
        """判断是否应该输出日志"""
        if level == LogLevel.DEBUG:
            return self.debug_mode
        return True  # INFO和ERROR总是输出
    
    def _format_message(self, level: LogLevel, message: str, *args: Any) -> str:
        """格式化日志消息"""
        # 格式化消息内容
        if args:
            try:
                formatted_msg = message.format(*args)
            except (IndexError, KeyError, ValueError):
                formatted_msg = f"{message} {args}"
        else:
            formatted_msg = message
        
        # 添加时间戳
        timestamp = ""
        if self.show_timestamp:
            now = datetime.datetime.now()
            timestamp = now.strftime("[%Y-%m-%d %H:%M:%S.%f")[:-3] + "] "
        
        # 添加级别标识
        level_prefix = ""
        if self.show_level:
            level_map = {
                LogLevel.DEBUG: "[DEBUG] ",
                LogLevel.INFO: "[INFO]  ",
                LogLevel.ERROR: "[ERROR] "
            }
            level_prefix = level_map[level]
        
        return f"{timestamp}{level_prefix}{formatted_msg}"
    
    def _output_log(self, formatted_message: str, level: LogLevel):
        """输出日志到控制台和/或文件"""
        # 输出到控制台
        if level == LogLevel.ERROR:
            print(formatted_message, file=sys.stderr)
        else:
            print(formatted_message)
        
        # 输出到文件
        if self.log_to_file and self.log_file_path:
            try:
                # 确保日志目录存在
                os.makedirs(os.path.dirname(self.log_file_path), exist_ok=True)
                with open(self.log_file_path, 'a', encoding='utf-8') as f:
                    f.write(formatted_message + "\\n")
            except Exception as e:
                # 如果写文件失败，输出到stderr但不抛异常
                print(f"[ERROR] Failed to write log to file: {e}", file=sys.stderr)
    
    def debug(self, message: str, *args: Any):
        """输出Debug级别日志"""
        if self._should_log(LogLevel.DEBUG):
            formatted_msg = self._format_message(LogLevel.DEBUG, message, *args)
            self._output_log(formatted_msg, LogLevel.DEBUG)
    
    def info(self, message: str, *args: Any):
        """输出Info级别日志"""
        if self._should_log(LogLevel.INFO):
            formatted_msg = self._format_message(LogLevel.INFO, message, *args)
            self._output_log(formatted_msg, LogLevel.INFO)
    
    def error(self, message: str, *args: Any):
        """输出Error级别日志"""
        if self._should_log(LogLevel.ERROR):
            formatted_msg = self._format_message(LogLevel.ERROR, message, *args)
            self._output_log(formatted_msg, LogLevel.ERROR)


# 提供全局实例方便使用
logger = LogUtil()


# 提供便捷函数
def debug(message: str, *args: Any):
    """Debug级别日志"""
    logger.debug(message, *args)


def info(message: str, *args: Any):
    """Info级别日志"""
    logger.info(message, *args)


def error(message: str, *args: Any):
    """Error级别日志"""
    logger.error(message, *args)


def set_debug_mode(enabled: bool):
    """设置Debug模式"""
    logger.set_debug_mode(enabled)


def set_log_file(file_path: str):
    """设置日志文件"""
    logger.set_log_file(file_path)