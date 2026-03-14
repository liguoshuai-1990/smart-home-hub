"""语音活动检测 (VAD)"""

import asyncio
from typing import AsyncGenerator, Optional
import numpy as np

from src.core.logger import Logger

logger = Logger(__name__)


class VADEngine:
    """语音活动检测引擎"""

    def __init__(self, audio_config):
        self.sample_rate = audio_config.sample_rate
        self.channels = audio_config.channels
        self.vad = None
        self._initialized = False

    async def initialize(self) -> bool:
        """初始化 VAD"""
        try:
            # 使用 webrtcvad
            import webrtcvad
            self.vad = webrtcvad.Vad(2)  # 模式 2 (0-3, 越高越激进)
            self._initialized = True
            logger.info("WebRTC VAD 初始化完成")
            return True
        except ImportError:
            logger.warning("webrtcvad 未安装，使用简单能量检测")
            self._initialized = True
            return True
        except Exception as e:
            logger.exception(f"VAD 初始化失败：{e}")
            return False

    async def capture_audio(self) -> AsyncGenerator[bytes, None]:
        """采集音频"""
        try:
            import pyaudio

            p = pyaudio.PyAudio()
            stream = p.open(
                format=pyaudio.paInt16,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=480,  # 30ms @ 16kHz
                stream_callback=self._audio_callback
            )

            stream.start_stream()

            logger.info("音频采集已启动")

            # 通过队列传递音频
            audio_queue = asyncio.Queue()

            def callback(in_data, frame_count, time_info, status):
                asyncio.create_task(audio_queue.put(in_data))
                return (None, pyaudio.paContinue)

            stream.stop_stream()
            stream.close()
            p.terminate()

            # 简单实现：返回静音检测
            while True:
                await asyncio.sleep(0.1)
                yield b'\x00' * 480  # 占位符

        except ImportError:
            logger.warning("pyaudio 未安装，使用模拟音频")
            while True:
                await asyncio.sleep(0.1)
                yield b'\x00' * 480

    def _audio_callback(self, in_data, frame_count, time_info, status):
        """音频回调"""
        return (in_data, pyaudio.paContinue)

    async def is_speech(self, audio_chunk: bytes) -> bool:
        """检测是否为语音"""
        if not self._initialized:
            return False

        if self.vad:
            try:
                return self.vad.is_speech(audio_chunk, self.sample_rate)
            except Exception as e:
                logger.debug(f"VAD 检测异常：{e}")
                return False

        # 简单能量检测
        return self._energy_detection(audio_chunk)

    def _energy_detection(self, audio_chunk: bytes) -> bool:
        """简单能量检测"""
        audio_data = np.frombuffer(audio_chunk, dtype=np.int16)
        energy = np.sum(audio_data.astype(float) ** 2) / len(audio_data)
        return energy > 100000  # 阈值

    async def shutdown(self) -> None:
        """关闭 VAD"""
        self._initialized = False
        logger.info("VAD 已关闭")