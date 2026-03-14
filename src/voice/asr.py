"""自动语音识别 (ASR)"""

import asyncio
from typing import Optional
from pathlib import Path

from src.core.logger import Logger

logger = Logger(__name__)


class ASREngine:
    """语音识别引擎"""

    def __init__(self, engine: str = "whisper",
                 model: str = "small",
                 language: str = "zh"):
        self.engine_name = engine
        self.model_name = model
        self.language = language
        self._model = None
        self._initialized = False

    async def initialize(self) -> bool:
        """初始化 ASR 引擎"""
        try:
            if self.engine_name == "whisper":
                await self._init_whisper()
            elif self.engine_name == "vosk":
                await self._init_vosk()
            else:
                logger.warning(f"未知的 ASR 引擎：{self.engine_name}")
                return False

            return True

        except Exception as e:
            logger.exception(f"ASR 初始化失败：{e}")
            return False

    async def _init_whisper(self) -> None:
        """初始化 Whisper"""
        try:
            # 使用 whisper.cpp (更快)
            import whisper
            self._model = whisper.load_model(self.model_name)
            logger.info(f"Whisper {self.model_name} 模型加载完成")
            self._initialized = True
        except ImportError:
            logger.warning("whisper 未安装，尝试 vosk")
            await self._init_vosk()

    async def _init_vosk(self) -> None:
        """初始化 Vosk"""
        try:
            from vosk import Model, KaldiRecognizer
            model_path = Path("models/vosk-model-small-cn")

            if not model_path.exists():
                logger.warning("Vosk 模型不存在，需要下载")
                self._initialized = False
                return

            self._model = Model(str(model_path))
            self._recognizer = KaldiRecognizer(self._model, 16000)
            logger.info("Vosk 模型加载完成")
            self._initialized = True
        except ImportError:
            logger.error("vosk 未安装")
            self._initialized = False

    async def recognize(self, audio_data: bytes) -> Optional[str]:
        """识别语音"""
        if not self._initialized:
            logger.warning("ASR 未初始化")
            return None

        try:
            if self.engine_name == "whisper" and self._model:
                return await self._recognize_whisper(audio_data)
            elif self.engine_name == "vosk" and self._recognizer:
                return await self._recognize_vosk(audio_data)

        except Exception as e:
            logger.exception(f"语音识别失败：{e}")

        return None

    async def _recognize_whisper(self, audio_data: bytes) -> Optional[str]:
        """使用 Whisper 识别"""
        import numpy as np
        import whisper

        # 转换音频为 float32
        audio = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0

        # 识别
        result = self._model.transcribe(
            audio,
            language=self.language,
            fp16=False  # CPU 模式
        )

        text = result.get("text", "").strip()
        logger.info(f"Whisper 识别结果：{text}")
        return text if text else None

    async def _recognize_vosk(self, audio_data: bytes) -> Optional[str]:
        """使用 Vosk 识别"""
        import json

        if self._recognizer.AcceptWaveform(audio_data):
            result = json.loads(self._recognizer.Result())
            text = result.get("text", "").strip()
            logger.info(f"Vosk 识别结果：{text}")
            return text if text else None

        return None

    async def shutdown(self) -> None:
        """关闭 ASR"""
        self._initialized = False
        logger.info("ASR 已关闭")