"""事件总线模块"""

import asyncio
from typing import Callable, Any, Dict, Set
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime

from src.core.logger import Logger

logger = Logger(__name__)


@dataclass
class Event:
    """事件"""
    name: str
    data: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    source: str = ""


class EventBus:
    """事件总线 - 用于组件间通信"""

    def __init__(self):
        self._subscribers: Dict[str, Set[Callable]] = defaultdict(set)
        self._event_queue: asyncio.Queue = asyncio.Queue()
        self._running = False

    def subscribe(self, event_name: str, callback: Callable) -> None:
        """订阅事件"""
        self._subscribers[event_name].add(callback)
        logger.debug(f"订阅事件: {event_name} -> {callback.__name__}")

    def unsubscribe(self, event_name: str, callback: Callable) -> None:
        """取消订阅"""
        self._subscribers[event_name].discard(callback)

    async def publish(self, event_name: str, data: Dict[str, Any] = None,
                     source: str = "") -> None:
        """发布事件"""
        event = Event(
            name=event_name,
            data=data or {},
            source=source
        )
        await self._event_queue.put(event)
        logger.debug(f"发布事件: {event_name}")

    async def start(self) -> None:
        """启动事件处理循环"""
        self._running = True
        while self._running:
            try:
                event = await asyncio.wait_for(
                    self._event_queue.get(),
                    timeout=1.0
                )
                await self._process_event(event)
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.exception(f"处理事件失败: {e}")

    async def stop(self) -> None:
        """停止事件处理"""
        self._running = False

    async def _process_event(self, event: Event) -> None:
        """处理单个事件"""
        callbacks = self._subscribers.get(event.name, set())
        for callback in callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(event)
                else:
                    callback(event)
            except Exception as e:
                logger.exception(f"事件回调失败 {callback.__name__}: {e}")


# 预定义事件类型
class Events:
    """事件类型常量"""
    # 语音事件
    WAKEWORD_DETECTED = "wakeword_detected"
    SPEECH_RECOGNIZED = "speech_recognized"
    SPEAK_STARTED = "speak_started"
    SPEAK_FINISHED = "speak_finished"

    # 设备事件
    DEVICE_CONNECTED = "device_connected"
    DEVICE_DISCONNECTED = "device_disconnected"
    DEVICE_STATE_CHANGED = "device_state_changed"
    DEVICE_COMMAND_EXECUTED = "device_command_executed"

    # 意图事件
    INTENT_PARSED = "intent_parsed"
    INTENT_EXECUTED = "intent_executed"
    INTENT_FAILED = "intent_failed"

    # 系统事件
    SYSTEM_STARTED = "system_started"
    SYSTEM_SHUTDOWN = "system_shutdown"
    ERROR_OCCURRED = "error_occurred"