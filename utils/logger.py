"""
日志工具模块

提供:
- 统一的日志记录器
- 控制台输出
- 可配置格式和级别

依赖:
- config.settings: 日志配置
"""

import logging
import sys
from config.settings import LOG_LEVEL, LOG_FORMAT


def get_logger(name: str) -> logging.Logger:
    """
    获取日志记录器
    
    每个模块使用独立的名字，便于区分日志来源
    
    使用示例:
        from utils.logger import get_logger
        logger = get_logger(__name__)
        logger.info("这是一条日志")
        
    输出:
        2026-04-15 23:30:00 - agents.spider_core - INFO - 这是一条日志
    
    Args:
        name: 日志记录器名称，通常使用 __name__
        
    Returns:
        配置好的 Logger 实例
    """
    # 获取或创建日志记录器
    # name 参数使每个模块有独立的日志来源
    logger = logging.getLogger(name)
    
    # 检查是否已经有处理器（避免重复添加）
    if not logger.handlers:
        # 创建控制台输出处理器
        handler = logging.StreamHandler(sys.stdout)
        
        # 设置日志格式
        handler.setFormatter(logging.Formatter(LOG_FORMAT))
        
        # 添加处理器
        logger.addHandler(handler)
        
        # 设置日志级别
        logger.setLevel(getattr(logging, LOG_LEVEL))
    
    return logger