"""日志工具"""
import sys
from pathlib import Path
from loguru import logger
from typing import Optional

from src.config.settings import settings


def setup_logging(log_file: Optional[Path] = None, level: str = "INFO"):
    """设置日志配置"""
    # 移除默认处理器
    logger.remove()
    
    # 添加控制台输出
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=level,
        colorize=True
    )
    
    # 添加文件输出
    if log_file:
        logger.add(
            log_file,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
            level=level,
            rotation="10 MB",
            retention="7 days",
            compression="zip"
        )
    
    return logger


def get_logger(name: str):
    """获取日志器"""
    return logger.bind(name=name)


# 初始化日志
setup_logging(settings.log_file, settings.log_level)

