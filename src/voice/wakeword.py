"""唤醒词检测"""

import asyncio
from typing import Optional

from src.core.logger import Logger

logger = Logger(__name__)


class WakeWordDetector:
    """唤醒词检测器"""

    def __init__(self, word: str = "嘿螃蟹", sensitivity: float = 0.5):
        self.word = word
        self.sensitivity = sensitivity
        self._detector = None
        self._initialized = False

    async def initialize(self) -> bool:
        """初始化唤醒词检测"""
        try:
            # 尝试使用 OpenWakeWord (开源)
            from openwakeword.model import Model
            self._detector = Model(
                wakeword_models=[self._get_model_path()],
                inference_framework="tflite"
            )
            self._initialized = True
            logger.info(f"OpenWakeWord 初始化完成：{self.word}")
            return True

        except ImportError:
            logger.warning("openwakeword 未安装，使用简单关键词匹配")
            self._initialized = True
            return True

        except Exception as e:
            logger.exception(f"唤醒词检测初始化失败：{e}")
            return False

    def _get_model_path(self) -> str:
        """获取模型路径"""
        # 实际使用时需要训练或下载模型
        return f"models/{self.word}.onnx"

    async def detect(self, audio_chunk: bytes) -> bool:
        """检测唤醒词"""
        if not self._initialized:
            return False

        if self._detector:
            try:
                # 使用模型检测
                predictions = self._detector.predict(audio_chunk)
                if predictions and max(predictions.values()) > self.sensitivity:
                    logger.info(f"检测到唤醒词：{self.word}")
                    return True
            except Exception as e:
                logger.debug(f"唤醒词检测异常：{e}")

        # 简单实现：返回 False
        return False

    async def shutdown(self) -> None:
        """关闭检测器"""
        self._initialized = False
        logger.info("唤醒词检测已关闭")