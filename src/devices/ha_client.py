"""Home Assistant 客户端"""

import asyncio
import json
from typing import Dict, Any, Callable, Optional, List
from dataclasses import dataclass

import aiohttp
from src.core.logger import Logger

logger = Logger(__name__)


@dataclass
class HAEntity:
    """Home Assistant 实体"""
    entity_id: str
    state: str
    attributes: Dict[str, Any]
    last_changed: str


class HomeAssistantClient:
    """Home Assistant API 客户端"""

    def __init__(self, url: str, token: str, ws_url: str = None):
        self.url = url.rstrip("/")
        self.token = token
        self.ws_url = ws_url or self.url.replace("http", "ws") + "/api/websocket"
        self.session: Optional[aiohttp.ClientSession] = None
        self.ws: Optional[aiohttp.ClientWebSocketResponse] = None
        self._message_id = 0
        self._connected = False
        self._event_callbacks: Dict[str, List[Callable]] = {}

    async def connect(self) -> bool:
        """建立连接"""
        try:
            self.session = aiohttp.ClientSession()

            # 测试 REST API 连接
            async with self.session.get(
                f"{self.url}/api/",
                headers=self._get_headers()
            ) as response:
                if response.status != 200:
                    logger.error(f"HA API 连接失败: {response.status}")
                    return False

            logger.info("Home Assistant API 连接成功")

            # 连接 WebSocket
            if await self._connect_websocket():
                self._connected = True
                logger.info("Home Assistant WebSocket 连接成功")
                return True

            return False

        except Exception as e:
            logger.exception(f"连接 Home Assistant 失败: {e}")
            return False

    async def disconnect(self) -> None:
        """断开连接"""
        if self.ws:
            await self.ws.close()
            self.ws = None

        if self.session:
            await self.session.close()
            self.session = None

        self._connected = False
        logger.info("已断开 Home Assistant 连接")

    async def _connect_websocket(self) -> bool:
        """连接 WebSocket"""
        try:
            self.ws = await self.session.ws_connect(self.ws_url)

            # 接收认证消息
            auth_required = await self.ws.receive_json()
            if auth_required.get("type") != "auth_required":
                logger.error("WebSocket 认证流程异常")
                return False

            # 发送认证
            await self.ws.send_json({
                "type": "auth",
                "access_token": self.token
            })

            # 接收认证结果
            auth_result = await self.ws.receive_json()
            if auth_result.get("type") != "auth_ok":
                logger.error(f"WebSocket 认证失败: {auth_result}")
                return False

            # 启动消息处理循环
            asyncio.create_task(self._message_loop())

            return True

        except Exception as e:
            logger.exception(f"WebSocket 连接失败: {e}")
            return False

    async def _message_loop(self) -> None:
        """WebSocket 消息处理循环"""
        try:
            async for msg in self.ws:
                if msg.type == aiohttp.WSMsgType.TEXT:
                    data = json.loads(msg.data)
                    await self._handle_message(data)
                elif msg.type == aiohttp.WSMsgType.ERROR:
                    logger.error(f"WebSocket 错误: {self.ws.exception()}")
                    break
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.exception(f"WebSocket 消息处理异常: {e}")

    async def _handle_message(self, data: Dict[str, Any]) -> None:
        """处理 WebSocket 消息"""
        msg_type = data.get("type")

        if msg_type == "event":
            event_type = data.get("event", {}).get("event_type")
            if event_type in self._event_callbacks:
                for callback in self._event_callbacks[event_type]:
                    try:
                        await callback(data.get("event"))
                    except Exception as e:
                        logger.exception(f"事件回调失败: {e}")

    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

    def _next_id(self) -> int:
        """获取下一个消息 ID"""
        self._message_id += 1
        return self._message_id

    # ============== REST API 方法 ==============

    async def get_states(self) -> List[HAEntity]:
        """获取所有实体状态"""
        async with self.session.get(
            f"{self.url}/api/states",
            headers=self._get_headers()
        ) as response:
            if response.status == 200:
                data = await response.json()
                return [
                    HAEntity(
                        entity_id=e["entity_id"],
                        state=e["state"],
                        attributes=e.get("attributes", {}),
                        last_changed=e.get("last_changed", "")
                    )
                    for e in data
                ]
            return []

    async def get_state(self, entity_id: str) -> Optional[HAEntity]:
        """获取单个实体状态"""
        async with self.session.get(
            f"{self.url}/api/states/{entity_id}",
            headers=self._get_headers()
        ) as response:
            if response.status == 200:
                data = await response.json()
                return HAEntity(
                    entity_id=data["entity_id"],
                    state=data["state"],
                    attributes=data.get("attributes", {}),
                    last_changed=data.get("last_changed", "")
                )
            return None

    async def call_service(self, domain: str, service: str,
                          entity_id: str = None,
                          data: Dict[str, Any] = None) -> bool:
        """调用服务"""
        payload = data or {}
        if entity_id:
            payload["entity_id"] = entity_id

        async with self.session.post(
            f"{self.url}/api/services/{domain}/{service}",
            headers=self._get_headers(),
            json=payload
        ) as response:
            success = response.status == 200
            if not success:
                logger.error(f"服务调用失败: {domain}.{service} - {response.status}")
            return success

    # ============== 便捷方法 ==============

    async def turn_on(self, entity_id: str, data: Dict[str, Any] = None) -> bool:
        """打开设备"""
        return await self.call_service("homeassistant", "turn_on", entity_id, data)

    async def turn_off(self, entity_id: str) -> bool:
        """关闭设备"""
        return await self.call_service("homeassistant", "turn_off", entity_id)

    async def toggle(self, entity_id: str) -> bool:
        """切换设备状态"""
        return await self.call_service("homeassistant", "toggle", entity_id)

    async def set_light_brightness(self, entity_id: str, brightness: int) -> bool:
        """设置灯光亮度 (0-100)"""
        return await self.call_service("light", "turn_on", entity_id, {
            "brightness_pct": brightness
        })

    async def set_light_color_temp(self, entity_id: str, mireds: int) -> bool:
        """设置灯光色温 (mireds)"""
        return await self.call_service("light", "turn_on", entity_id, {
            "color_temp": mireds
        })

    async def set_light_color(self, entity_id: str,
                              color_name: str = None,
                              rgb_color: tuple = None,
                              hs_color: tuple = None) -> bool:
        """设置灯光颜色"""
        data = {}
        if color_name:
            data["color_name"] = color_name
        if rgb_color:
            data["rgb_color"] = list(rgb_color)
        if hs_color:
            data["hs_color"] = list(hs_color)
        return await self.call_service("light", "turn_on", entity_id, data)

    async def media_play(self, entity_id: str) -> bool:
        """媒体播放"""
        return await self.call_service("media_player", "media_play", entity_id)

    async def media_pause(self, entity_id: str) -> bool:
        """媒体暂停"""
        return await self.call_service("media_player", "media_pause", entity_id)

    async def media_stop(self, entity_id: str) -> bool:
        """媒体停止"""
        return await self.call_service("media_player", "media_stop", entity_id)

    async def volume_set(self, entity_id: str, volume: float) -> bool:
        """设置音量 (0-1)"""
        return await self.call_service("media_player", "volume_set", entity_id, {
            "volume_level": volume
        })

    async def set_temperature(self, entity_id: str, temperature: float) -> bool:
        """设置温度"""
        return await self.call_service("climate", "set_temperature", entity_id, {
            "temperature": temperature
        })

    async def set_hvac_mode(self, entity_id: str, mode: str) -> bool:
        """设置空调模式 (off, heat, cool, auto, dry, fan_only)"""
        return await self.call_service("climate", "set_hvac_mode", entity_id, {
            "hvac_mode": mode
        })

    # ============== WebSocket 方法 ==============

    async def subscribe_events(self, event_type: str, callback: Callable) -> None:
        """订阅事件"""
        if event_type not in self._event_callbacks:
            self._event_callbacks[event_type] = []
            # 发送订阅请求
            await self.ws.send_json({
                "id": self._next_id(),
                "type": "subscribe_events",
                "event_type": event_type
            })

        self._event_callbacks[event_type].append(callback)
        logger.debug(f"订阅事件: {event_type}")

    async def subscribe_state_changed(self, callback: Callable) -> None:
        """订阅状态变化事件"""
        await self.subscribe_events("state_changed", callback)