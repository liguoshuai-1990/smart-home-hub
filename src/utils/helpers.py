"""工具函数"""

import asyncio
from typing import Any, Dict, List, Optional
from pathlib import Path
import json

from src.core.logger import Logger

logger = Logger(__name__)


def load_json(path: str) -> Optional[Dict]:
    """加载 JSON 文件"""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"加载 JSON 失败：{path} - {e}")
        return None


def save_json(path: str, data: Dict) -> bool:
    """保存 JSON 文件"""
    try:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        logger.error(f"保存 JSON 失败：{path} - {e}")
        return False


def rgb_to_hex(r: int, g: int, b: int) -> str:
    """RGB 转十六进制颜色"""
    return f"#{r:02x}{g:02x}{b:02x}"


def hex_to_rgb(hex_color: str) -> tuple:
    """十六进制颜色转 RGB"""
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def mired_to_kelvin(mireds: int) -> int:
    """Mireds 转开尔文"""
    return int(1000000 / mireds)


def kelvin_to_mired(kelvin: int) -> int:
    """开尔文转 Mireds"""
    return int(1000000 / kelvin)


def clamp(value: float, min_val: float, max_val: float) -> float:
    """限制值范围"""
    return max(min_val, min(max_val, value))


def percentage_to_brightness(percent: int) -> int:
    """百分比转亮度 (0-255)"""
    return int(clamp(percent, 0, 100) / 100 * 255)


def brightness_to_percentage(brightness: int) -> int:
    """亮度转百分比"""
    return int(clamp(brightness, 0, 255) / 255 * 100)


async def retry_async(func, max_retries: int = 3, delay: float = 1.0,
                     exceptions: tuple = (Exception,)) -> Any:
    """异步重试"""
    last_exception = None

    for attempt in range(max_retries):
        try:
            return await func()
        except exceptions as e:
            last_exception = e
            if attempt < max_retries - 1:
                logger.warning(f"重试 {attempt + 1}/{max_retries}: {e}")
                await asyncio.sleep(delay)

    if last_exception:
        raise last_exception


def format_time(seconds: int) -> str:
    """格式化时间"""
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)

    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    elif minutes > 0:
        return f"{minutes}:{seconds:02d}"
    else:
        return f"{seconds}秒"


def parse_time(time_str: str) -> int:
    """解析时间字符串为秒数"""
    parts = time_str.split(":")

    if len(parts) == 3:
        h, m, s = map(int, parts)
        return h * 3600 + m * 60 + s
    elif len(parts) == 2:
        m, s = map(int, parts)
        return m * 60 + s
    else:
        return int(time_str)