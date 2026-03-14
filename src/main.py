#!/usr/bin/env python3
"""
CrabHut - 智能家居中控系统
主程序入口
"""

import asyncio
import signal
import sys
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.panel import Panel

from src.core.config import Config
from src.core.logger import Logger
from src.core.event_bus import EventBus
from src.devices.manager import DeviceManager
from src.voice.engine import VoiceEngine
from src.nlu.parser import IntentParser
from src.web.api import create_app

console = Console()
logger = Logger(__name__)


class CrabHut:
    """CrabHut 主应用"""

    def __init__(self, config_path: str = "config/settings.yaml"):
        self.config_path = config_path
        self.config: Optional[Config] = None
        self.event_bus: Optional[EventBus] = None
        self.device_manager: Optional[DeviceManager] = None
        self.voice_engine: Optional[VoiceEngine] = None
        self.intent_parser: Optional[IntentParser] = None
        self.running = False

    async def initialize(self) -> bool:
        """初始化所有组件"""
        try:
            # 加载配置
            console.print("[bold blue]🦀 CrabHut 启动中...[/bold blue]")
            self.config = Config.load(self.config_path)
            logger.info(f"配置加载完成: {self.config.system.name}")

            # 初始化事件总线
            self.event_bus = EventBus()
            logger.info("事件总线初始化完成")

            # 初始化设备管理器
            self.device_manager = DeviceManager(self.config, self.event_bus)
            await self.device_manager.initialize()
            logger.info("设备管理器初始化完成")

            # 初始化意图解析器
            self.intent_parser = IntentParser(self.config)
            logger.info("意图解析器初始化完成")

            # 初始化语音引擎
            self.voice_engine = VoiceEngine(self.config, self.event_bus)
            await self.voice_engine.initialize()
            logger.info("语音引擎初始化完成")

            return True

        except Exception as e:
            console.print(f"[bold red]初始化失败: {e}[/bold red]")
            logger.exception("初始化失败")
            return False

    async def run(self) -> None:
        """运行主循环"""
        if not await self.initialize():
            return

        self.running = True

        # 显示启动面板
        console.print(Panel.fit(
            "[bold green]🦀 CrabHut 已启动[/bold green]\n\n"
            f"语音唤醒词: [bold]{self.config.voice.wakeword.word}[/bold]\n"
            f"Web API: http://{self.config.web.host}:{self.config.web.port}\n\n"
            "[dim]按 Ctrl+C 退出[/dim]",
            title="智能家居中控",
            border_style="blue"
        ))

        # 启动语音监听
        asyncio.create_task(self.voice_engine.start_listening(
            on_wakeword=self._on_wakeword,
            on_speech=self._on_speech
        ))

        # 启动 Web API
        app = create_app(self)
        import uvicorn
        config = uvicorn.Config(
            app,
            host=self.config.web.host,
            port=self.config.web.port,
            log_level="warning"
        )
        server = uvicorn.Server(config)
        asyncio.create_task(server.serve())

        # 等待退出信号
        while self.running:
            await asyncio.sleep(1)

    async def _on_wakeword(self) -> None:
        """唤醒词检测回调"""
        logger.info("检测到唤醒词")
        # 播放提示音或语音
        await self.voice_engine.speak("我在")

    async def _on_speech(self, text: str) -> None:
        """语音识别回调"""
        logger.info(f"识别到语音: {text}")
        console.print(f"[bold cyan]>>>[/bold cyan] {text}")

        try:
            # 解析意图
            intent = self.intent_parser.parse(text)
            logger.info(f"解析意图: {intent}")

            if intent:
                # 执行意图
                response = await self.device_manager.execute_intent(intent)
            else:
                response = "抱歉，我不太明白你的意思"

            # 语音反馈
            console.print(f"[bold green]<<<[/bold green] {response}")
            await self.voice_engine.speak(response)

        except Exception as e:
            logger.exception("处理语音命令失败")
            await self.voice_engine.speak("执行出错了，请重试")

    async def shutdown(self) -> None:
        """关闭所有组件"""
        console.print("\n[yellow]正在关闭...[/yellow]")
        self.running = False

        if self.voice_engine:
            await self.voice_engine.shutdown()
        if self.device_manager:
            await self.device_manager.shutdown()

        console.print("[green]再见！🦀[/green]")

    def handle_signal(self, sig, frame) -> None:
        """处理信号"""
        asyncio.create_task(self.shutdown())


async def main():
    """主入口"""
    app = CrabHut()

    # 注册信号处理
    signal.signal(signal.SIGINT, app.handle_signal)
    signal.signal(signal.SIGTERM, app.handle_signal)

    await app.run()


if __name__ == "__main__":
    asyncio.run(main())