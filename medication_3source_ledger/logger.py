"""
日志模块 - 出院带药三源一致性Ledger
提供统一的日志记录功能，支持文件和控制台输出
"""

import os
import sys
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional


def get_logger(name: str, level: Optional[int] = None) -> logging.Logger:
    """
    获取配置好的 logger 实例

    Args:
        name: logger 名称，通常使用模块名 __name__
        level: 日志级别，默认为 logging.INFO

    Returns:
        配置好的 logger 实例
    """
    if level is None:
        level = logging.INFO

    logger = logging.getLogger(name)

    # 如果 logger 已经有 handler，说明已经被配置过，直接返回
    if logger.handlers:
        return logger

    logger.setLevel(level)

    # 日志格式：时间戳 + level + message
    formatter = logging.Formatter(
        fmt="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # 控制台 handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 文件 handler - logs/medication_ledger_{date}.log
    log_dir = Path(__file__).parent.parent / "logs"
    log_dir.mkdir(exist_ok=True)

    log_filename = f"medication_ledger_{datetime.now().strftime('%Y%m%d')}.log"
    log_filepath = log_dir / log_filename

    file_handler = logging.FileHandler(log_filepath, encoding="utf-8")
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger