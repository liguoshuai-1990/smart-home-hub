"""文本转语音 (TTS)"""

import asyncio
from typing import Optional
from pathlib import Path

from src.core.logger import Logger

logger = Logger(__name__)


class TTSEngine:
    """语音合成引擎"""

    def __init__(self, engine: str = "piper",
                 voice: str = "zh_CN-huayan-medium",
                 speed: float = 1.0):
        self.engine_name = engine
        self.voice = voice
        self.speed = speed
        self._engine = None
        self._initialized = False

    async def initialize(self) -> bool:
        """初始化 TTS 引擎"""
        try:
            if self.engine_name == "piper":
                await self._init_piper()
            elif self.engine_name == "coqui":
                await self._init_coqui()
            else:
                logger.warning(f"未知的 TTS 引擎：{self.engine_name}")
                return False

            return True

        except Exception as e:
            logger.exception(f"TTS 初始化失败：{e}")
            return False

    async def _init_piper(self) -> None:
        """初始化 Piper TTS"""
        try:
            # Piper 需要预装
            import subprocess

            # 检查 piper 是否可用
            result = subprocess.run(
                ["piper", "--help"],
                capture_output=True,
                timeout=5
            )

            if result.returncode == 0:
                self._engine = "piper"
                logger.info(f"Piper TTS 初始化完成：{self.voice}")
                self._initialized = True
            else:
                raise RuntimeError("Piper 不可用")

        except (ImportError, FileNotFoundError, subprocess.TimeoutExpired):
            logger.warning("Piper 未安装，尝试 Coqui TTS")
            await self._init_coqui()

    async def _init_coqui(self) -> None:
        """初始化 Coqui TTS"""
        try:
            from TTS.api import TTS
            self._engine = TTS(model_name="tts_models/zh-CN/baker/tacotron2-DDC-GST")
            logger.info("Coqui TTS 初始化完成")
            self._initialized = True
        except ImportError:
            logger.error("Coqui TTS 未安装")
            self._initialized = False

    async def synthesize(self, text: str) -> Optional[bytes]:
        """合成语音"""
        if not self._initialized:
            logger.warning("TTS 未初始化")
            return None

        try:
            if self._engine == "piper":
                return await self._synthesize_piper(text)
            elif hasattr(self._engine, 'tts'):
                return await self._synthesize_coqui(text)

        except Exception as e:
            logger.exception(f"TTS 合成失败：{e}")

        return None

    async def _synthesize_piper(self, text: str) -> Optional[bytes]:
        """使用 Piper 合成"""
        import subprocess
        import tempfile

        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                output_file = f.name

            # 调用 piper 命令
            cmd = [
                "piper",
                "-m", f"models/{self.voice}.onnx",
                "-f", output_file,
                "--length-scale", str(1.0 / self.speed)
            ]

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate(input=text.encode())

            if process.returncode == 0:
                # 读取生成的音频
                with open(output_file, "rb") as f:
                    audio_data = f.read()

                Path(output_file).unlink()  # 删除临时文件
                return audio_data
            else:
                logger.error(f"Piper 合成失败：{stderr.decode()}")
                return None

        except Exception as e:
            logger.exception(f"Piper 合成异常：{e}")
            return None

    async def _synthesize_coqui(self, text: str) -> Optional[bytes]:
        """使用 Coqui 合成"""
        import tempfile
        from pathlib import Path

        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                output_file = f.name

            self._engine.tts_to_file(text=text, file_path=output_file)

            with open(output_file, "rb") as f:
                audio_data = f.read()

            Path(output_file).unlink()
            return audio_data

        except Exception as e:
            logger.exception(f"Coqui 合成异常：{e}")
            return None

    async def play(self, audio_data: bytes) -> None:
        """播放音频"""
        try:
            import pyaudio

            p = pyaudio.PyAudio()
            stream = p.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=22050,
                output=True
            )

            stream.write(audio_data)
            stream.stop_stream()
            stream.close()
            p.terminate()

        except ImportError:
            logger.warning("pyaudio 未安装，无法播放音频")
        except Exception as e:
            logger.exception(f"音频播放失败：{e}")

    async def shutdown(self) -> None:
        """关闭 TTS"""
        self._initialized = False
        logger.info("TTS 已关闭")