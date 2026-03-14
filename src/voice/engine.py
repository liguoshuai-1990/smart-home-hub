"""语音引擎 - 整合 VAD、唤醒词、ASR、TTS"""

import asyncio
from typing import Callable, Optional
from pathlib import Path

from src.core.config import Config
from src.core.logger import Logger
from src.core.event_bus import EventBus, Events

logger = Logger(__name__)


class VoiceEngine:
    """语音引擎 - 统一管理语音处理流程"""

    def __init__(self, config: Config, event_bus: EventBus):
        self.config = config
        self.event_bus = event_bus
        self.asr = None
        self.tts = None
        self.wakeword = None
        self.vad = None
        self._listening = False
        self._audio_queue = asyncio.Queue()

    async def initialize(self) -> bool:
        """初始化语音引擎各组件"""
        try:
            # 初始化 VAD
            from .vad import VADEngine
            self.vad = VADEngine(self.config.voice.audio)
            logger.info("VAD 引擎初始化完成")

            # 初始化唤醒词检测
            from .wakeword import WakeWordDetector
            self.wakeword = WakeWordDetector(
                word=self.config.voice.wakeword.word,
                sensitivity=self.config.voice.wakeword.sensitivity
            )
            await self.wakeword.initialize()
            logger.info(f"唤醒词检测初始化完成：{self.config.voice.wakeword.word}")

            # 初始化 ASR
            from .asr import ASREngine
            self.asr = ASREngine(
                engine=self.config.voice.asr.engine,
                model=self.config.voice.asr.model,
                language=self.config.voice.asr.language
            )
            await self.asr.initialize()
            logger.info(f"ASR 引擎初始化完成：{self.config.voice.asr.engine}")

            # 初始化 TTS
            from .tts import TTSEngine
            self.tts = TTSEngine(
                engine=self.config.voice.tts.engine,
                voice=self.config.voice.tts.voice,
                speed=self.config.voice.tts.speed
            )
            await self.tts.initialize()
            logger.info(f"TTS 引擎初始化完成：{self.config.voice.tts.engine}")

            return True

        except Exception as e:
            logger.exception(f"语音引擎初始化失败：{e}")
            return False

    async def start_listening(self,
                             on_wakeword: Callable = None,
                             on_speech: Callable = None) -> None:
        """开始监听语音"""
        if self._listening:
            return

        self._listening = True
        logger.info("开始语音监听")

        try:
            # 启动音频采集
            asyncio.create_task(self._audio_capture_loop())

            # 启动语音处理循环
            await self._listening_loop(on_wakeword, on_speech)

        except Exception as e:
            logger.exception(f"语音监听异常：{e}")
        finally:
            self._listening = False

    async def stop_listening(self) -> None:
        """停止监听"""
        self._listening = False
        logger.info("停止语音监听")

    async def _audio_capture_loop(self) -> None:
        """音频采集循环"""
        try:
            async for chunk in self.vad.capture_audio():
                # VAD 检测
                is_speech = await self.vad.is_speech(chunk)

                if is_speech:
                    await self._audio_queue.put(chunk)
                else:
                    # 非语音时检测唤醒词
                    if self.wakeword:
                        detected = await self.wakeword.detect(chunk)
                        if detected:
                            await self.event_bus.publish(
                                Events.WAKEWORD_DETECTED,
                                source="voice_engine"
                            )
                            # 唤醒后进入语音收集模式
                            await self._collect_speech()

        except Exception as e:
            logger.exception(f"音频采集异常：{e}")

    async def _collect_speech(self) -> None:
        """收集语音片段"""
        speech_chunks = []
        silence_count = 0

        while self._listening and silence_count < 10:  # 10 个静音片段后结束
            try:
                chunk = await asyncio.wait_for(
                    self._audio_queue.get(),
                    timeout=0.5
                )
                speech_chunks.append(chunk)
                silence_count = 0
            except asyncio.TimeoutError:
                silence_count += 1

        if speech_chunks:
            # 合成音频并识别
            audio_data = b''.join(speech_chunks)
            text = await self.asr.recognize(audio_data)

            if text:
                await self.event_bus.publish(
                    Events.SPEECH_RECOGNIZED,
                    data={"text": text},
                    source="voice_engine"
                )

    async def _listening_loop(self,
                             on_wakeword: Callable = None,
                             on_speech: Callable = None) -> None:
        """监听循环"""
        while self._listening:
            await asyncio.sleep(0.1)

    async def speak(self, text: str) -> None:
        """语音合成并播放"""
        if not self.tts:
            logger.warning("TTS 未初始化")
            return

        try:
            logger.info(f"TTS: {text}")

            # 生成语音
            audio_data = await self.tts.synthesize(text)

            # 播放
            if audio_data:
                await self.tts.play(audio_data)

                await self.event_bus.publish(
                    Events.SPEAK_FINISHED,
                    data={"text": text},
                    source="voice_engine"
                )

        except Exception as e:
            logger.exception(f"TTS 播放失败：{e}")

    async def shutdown(self) -> None:
        """关闭语音引擎"""
        await self.stop_listening()

        if self.vad:
            await self.vad.shutdown()
        if self.wakeword:
            await self.wakeword.shutdown()
        if self.asr:
            await self.asr.shutdown()
        if self.tts:
            await self.tts.shutdown()

        logger.info("语音引擎已关闭")