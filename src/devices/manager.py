"""设备管理器"""

import asyncio
import yaml
from pathlib import Path
from typing import Dict, List, Any, Optional, Type

from src.core.config import Config
from src.core.logger import Logger
from src.core.event_bus import EventBus, Events
from .base import BaseDevice, DeviceStatus, LightDevice, ProjectorDevice, ACDevice, CameraDevice
from .ha_client import HomeAssistantClient

logger = Logger(__name__)


@dataclass
class Intent:
    """意图"""
    name: str
    slots: Dict[str, Any] = None
    confidence: float = 1.0
    text: str = ""


class DeviceManager:
    """设备管理器"""

    # 设备类型映射
    DEVICE_CLASSES: Dict[str, Type[BaseDevice]] = {
        "light": LightDevice,
        "projector": ProjectorDevice,
        "ac": ACDevice,
        "camera": CameraDevice,
    }

    def __init__(self, config: Config, event_bus: EventBus):
        self.config = config
        self.event_bus = event_bus
        self.ha_client: Optional[HomeAssistantClient] = None
        self.devices: Dict[str, BaseDevice] = {}
        self._device_configs: Dict[str, Any] = {}

    async def initialize(self) -> None:
        """初始化设备管理器"""
        # 加载设备配置
        await self._load_devices_config()

        # 连接 Home Assistant
        if self.config.home_assistant.token:
            self.ha_client = HomeAssistantClient(
                url=self.config.home_assistant.url,
                token=self.config.home_assistant.token,
                ws_url=self.config.home_assistant.websocket_url
            )

            if await self.ha_client.connect():
                logger.info("Home Assistant 连接成功")

                # 订阅状态变化
                await self.ha_client.subscribe_state_changed(
                    self._on_ha_state_changed
                )
            else:
                logger.warning("Home Assistant 连接失败，设备控制受限")

        # 初始化设备
        await self._initialize_devices()

        # 发布启动事件
        await self.event_bus.publish(Events.SYSTEM_STARTED, source="device_manager")

    async def shutdown(self) -> None:
        """关闭设备管理器"""
        for device in self.devices.values():
            try:
                await device.disconnect()
            except Exception as e:
                logger.error(f"断开设备 {device.name} 失败: {e}")

        if self.ha_client:
            await self.ha_client.disconnect()

        logger.info("设备管理器已关闭")

    async def _load_devices_config(self) -> None:
        """加载设备配置"""
        config_path = Path("config/devices.yaml")
        if not config_path.exists():
            logger.warning("设备配置文件不存在")
            return

        with open(config_path, "r", encoding="utf-8") as f:
            self._device_configs = yaml.safe_load(f) or {}

        logger.info(f"加载设备配置: {len(self._flatten_configs())} 个设备")

    def _flatten_configs(self) -> Dict[str, Dict]:
        """扁平化设备配置"""
        configs = {}
        for category, devices in self._device_configs.items():
            if isinstance(devices, dict):
                for device_id, device_config in devices.items():
                    configs[device_id] = {
                        **device_config,
                        "category": category
                    }
        return configs

    async def _initialize_devices(self) -> None:
        """初始化所有设备"""
        for device_id, config in self._flatten_configs().items():
            if not config.get("enabled", True):
                continue

            device_type = config.get("type", "unknown")
            device_name = config.get("name", device_id)

            # 创建设备实例 (使用 HA 设备或本地设备)
            device = await self._create_device(device_id, device_name, config)
            if device:
                self.devices[device_id] = device
                logger.info(f"设备已加载: {device_name} ({device_type})")

    async def _create_device(self, device_id: str, name: str,
                            config: Dict[str, Any]) -> Optional[BaseDevice]:
        """创建设备实例"""
        # 如果有 HA entity_id，创建 HA 设备
        if config.get("entity_id") and self.ha_client:
            return await self._create_ha_device(device_id, name, config)

        # 否则返回 None (暂不支持非 HA 设备)
        logger.warning(f"设备 {name} 没有 Home Assistant 配置，跳过")
        return None

    async def _create_ha_device(self, device_id: str, name: str,
                                config: Dict[str, Any]) -> Optional[BaseDevice]:
        """创建 Home Assistant 设备"""
        entity_id = config.get("entity_id", "")
        device_type = config.get("type", "light")

        # 创建对应的设备类
        device_class = self.DEVICE_CLASSES.get(device_type, BaseDevice)

        # 创建 HA 设备实例
        device = HADeviceBridge(
            device_id=device_id,
            name=name,
            config=config,
            ha_client=self.ha_client,
            entity_id=entity_id,
            device_type=device_type
        )

        # 尝试连接
        if await device.connect():
            return device

        return None

    async def _on_ha_state_changed(self, event: Dict) -> None:
        """处理 HA 状态变化"""
        entity_id = event.get("data", {}).get("entity_id")
        new_state = event.get("data", {}).get("new_state", {})

        # 查找对应设备
        for device in self.devices.values():
            if isinstance(device, HADeviceBridge) and device.entity_id == entity_id:
                device.update_state_from_ha(new_state)
                await self.event_bus.publish(
                    Events.DEVICE_STATE_CHANGED,
                    data={"device_id": device.device_id, "state": new_state},
                    source="device_manager"
                )
                break

    def get_device(self, device_id: str) -> Optional[BaseDevice]:
        """获取设备"""
        return self.devices.get(device_id)

    def get_devices_by_type(self, device_type: str) -> List[BaseDevice]:
        """按类型获取设备"""
        return [
            d for d in self.devices.values()
            if d.config.get("type") == device_type
        ]

    def get_devices_by_room(self, room: str) -> List[BaseDevice]:
        """按房间获取设备"""
        return [
            d for d in self.devices.values()
            if d.config.get("room") == room
        ]

    async def execute_intent(self, intent: Intent) -> str:
        """执行意图"""
        intent_name = intent.name
        slots = intent.slots or {}

        try:
            if intent_name == "light_on":
                return await self._handle_light_on(slots)
            elif intent_name == "light_off":
                return await self._handle_light_off(slots)
            elif intent_name == "light_brightness_up":
                return await self._handle_brightness_up(slots)
            elif intent_name == "light_brightness_down":
                return await self._handle_brightness_down(slots)
            elif intent_name == "light_brightness_set":
                return await self._handle_brightness_set(slots)
            elif intent_name == "light_color_temp":
                return await self._handle_color_temp(slots)
            elif intent_name == "projector_on":
                return await self._handle_projector_on(slots)
            elif intent_name == "projector_off":
                return await self._handle_projector_off(slots)
            elif intent_name == "projector_volume_up":
                return await self._handle_volume_up(slots)
            elif intent_name == "projector_volume_down":
                return await self._handle_volume_down(slots)
            elif intent_name == "ac_on":
                return await self._handle_ac_on(slots)
            elif intent_name == "ac_off":
                return await self._handle_ac_off(slots)
            elif intent_name == "ac_temperature":
                return await self._handle_ac_temperature(slots)
            elif intent_name == "scene_activate":
                return await self._handle_scene(slots)
            elif intent_name == "query_temperature":
                return await self._handle_query_temperature(slots)
            elif intent_name == "query_device_status":
                return await self._handle_query_status(slots)
            elif intent_name == "greeting":
                return "你好！我是大螃蟹，有什么可以帮你的？"
            elif intent_name == "thanks":
                return "不客气！"
            elif intent_name == "cancel":
                return "好的"
            else:
                return "抱歉，这个功能我还没学会"

        except Exception as e:
            logger.exception(f"执行意图失败: {intent_name}")
            return f"执行出错了: {str(e)}"

    # ============== 意图处理方法 ==============

    async def _handle_light_on(self, slots: Dict) -> str:
        """处理开灯"""
        room = slots.get("room")
        devices = self.get_devices_by_type("light")

        if room:
            devices = [d for d in devices if d.config.get("room") == room]

        if not devices:
            return "没有找到灯"

        success_count = 0
        for device in devices:
            if await device.turn_on():
                success_count += 1

        if success_count == len(devices):
            return "灯已打开"
        elif success_count > 0:
            return f"打开了 {success_count} 盏灯"
        else:
            return "开灯失败"

    async def _handle_light_off(self, slots: Dict) -> str:
        """处理关灯"""
        room = slots.get("room")
        devices = self.get_devices_by_type("light")

        if room:
            devices = [d for d in devices if d.config.get("room") == room]

        if not devices:
            return "没有找到灯"

        success_count = 0
        for device in devices:
            if await device.turn_off():
                success_count += 1

        if success_count == len(devices):
            return "灯已关闭"
        elif success_count > 0:
            return f"关闭了 {success_count} 盏灯"
        else:
            return "关灯失败"

    async def _handle_brightness_up(self, slots: Dict) -> str:
        """处理调亮"""
        # 实现亮度增加...
        return "灯光已调亮"

    async def _handle_brightness_down(self, slots: Dict) -> str:
        """处理调暗"""
        return "灯光已调暗"

    async def _handle_brightness_set(self, slots: Dict) -> str:
        """处理设置亮度"""
        percent = slots.get("percent", 50)
        # 实现亮度设置...
        return f"亮度已设置为 {percent}%"

    async def _handle_color_temp(self, slots: Dict) -> str:
        """处理色温"""
        temp = slots.get("color_temp", "neutral")
        temp_names = {"warm": "暖色", "neutral": "中性", "cool": "冷色"}
        return f"已调整为{temp_names.get(temp, temp)}光"

    async def _handle_projector_on(self, slots: Dict) -> str:
        """处理打开投影"""
        devices = self.get_devices_by_type("projector")
        if not devices:
            return "没有找到投影仪"

        for device in devices:
            if await device.turn_on():
                return "投影仪已打开"

        return "打开投影仪失败"

    async def _handle_projector_off(self, slots: Dict) -> str:
        """处理关闭投影"""
        devices = self.get_devices_by_type("projector")
        if not devices:
            return "没有找到投影仪"

        for device in devices:
            if await device.turn_off():
                return "投影仪已关闭"

        return "关闭投影仪失败"

    async def _handle_volume_up(self, slots: Dict) -> str:
        """处理音量增加"""
        return "音量已增加"

    async def _handle_volume_down(self, slots: Dict) -> str:
        """处理音量减少"""
        return "音量已减少"

    async def _handle_ac_on(self, slots: Dict) -> str:
        """处理开空调"""
        devices = self.get_devices_by_type("ac")
        if not devices:
            return "没有找到空调"

        for device in devices:
            if await device.turn_on():
                return "空调已打开"

        return "打开空调失败"

    async def _handle_ac_off(self, slots: Dict) -> str:
        """处理关空调"""
        devices = self.get_devices_by_type("ac")
        if not devices:
            return "没有找到空调"

        for device in devices:
            if await device.turn_off():
                return "空调已关闭"

        return "关闭空调失败"

    async def _handle_ac_temperature(self, slots: Dict) -> str:
        """处理设置温度"""
        temp = slots.get("temperature", 26)
        devices = self.get_devices_by_type("ac")

        for device in devices:
            await device.set_temperature(temp)

        return f"已设置温度为 {temp} 度"

    async def _handle_scene(self, slots: Dict) -> str:
        """处理场景"""
        scene = slots.get("scene", "")
        scene_names = {
            "movie_night": "观影模式",
            "good_night": "晚安模式",
            "leave_home": "离家模式"
        }
        # 实现场景执行...
        return f"已激活{scene_names.get(scene, scene)}"

    async def _handle_query_temperature(self, slots: Dict) -> str:
        """处理温度查询"""
        # 实现温度查询...
        return "当前室内温度 25 度"

    async def _handle_query_status(self, slots: Dict) -> str:
        """处理状态查询"""
        # 实现状态查询...
        return "灯已打开，投影仪已关闭"


# 需要导入 dataclass
from dataclasses import dataclass


class HADeviceBridge(BaseDevice):
    """Home Assistant 设备桥接"""

    def __init__(self, device_id: str, name: str, config: Dict[str, Any],
                 ha_client: HomeAssistantClient, entity_id: str, device_type: str):
        self.ha_client = ha_client
        self.entity_id = entity_id
        self._device_type = device_type
        super().__init__(device_id, name, config)

    async def connect(self) -> bool:
        """连接设备（从 HA 获取状态）"""
        try:
            state = await self.ha_client.get_state(self.entity_id)
            if state:
                self.status = DeviceStatus.ONLINE
                self.update_state_from_ha({
                    "state": state.state,
                    "attributes": state.attributes
                })
                return True
        except Exception as e:
            logger.error(f"连接设备 {self.name} 失败: {e}")

        self.status = DeviceStatus.OFFLINE
        return False

    async def disconnect(self) -> None:
        """断开连接"""
        self.status = DeviceStatus.OFFLINE

    async def get_status(self) -> DeviceStatus:
        """获取状态"""
        return self.status

    async def execute(self, command: str, params: Dict[str, Any] = None) -> bool:
        """执行命令"""
        if not self.is_online:
            logger.warning(f"设备 {self.name} 离线")
            return False

        # 根据设备类型执行不同命令
        if self._device_type == "light":
            return await self._execute_light(command, params)
        elif self._device_type == "projector":
            return await self._execute_projector(command, params)
        elif self._device_type == "ac":
            return await self._execute_ac(command, params)

        return False

    async def _execute_light(self, command: str, params: Dict = None) -> bool:
        """执行灯光命令"""
        params = params or {}

        if command == "turn_on":
            data = {}
            if "brightness" in params:
                data["brightness_pct"] = params["brightness"]
            if "color_temp" in params:
                data["color_temp"] = params["color_temp"]
            if "color" in params:
                data["color_name"] = params["color"]
            return await self.ha_client.turn_on(self.entity_id, data if data else None)

        elif command == "turn_off":
            return await self.ha_client.turn_off(self.entity_id)

        elif command == "set_brightness":
            return await self.ha_client.set_light_brightness(
                self.entity_id, params.get("brightness", 100)
            )

        elif command == "set_color_temp":
            return await self.ha_client.set_light_color_temp(
                self.entity_id, params.get("mireds", 300)
            )

        elif command == "set_color":
            return await self.ha_client.set_light_color(
                self.entity_id, color_name=params.get("color")
            )

        return False

    async def _execute_projector(self, command: str, params: Dict = None) -> bool:
        """执行投影仪命令"""
        if command == "turn_on":
            return await self.ha_client.turn_on(self.entity_id)
        elif command == "turn_off":
            return await self.ha_client.turn_off(self.entity_id)
        elif command == "volume_up":
            # 通过 media_player 控制
            return await self.ha_client.call_service(
                "media_player", "volume_up", self.entity_id
            )
        elif command == "volume_down":
            return await self.ha_client.call_service(
                "media_player", "volume_down", self.entity_id
            )
        return False

    async def _execute_ac(self, command: str, params: Dict = None) -> bool:
        """执行空调命令"""
        params = params or {}

        if command == "turn_on":
            return await self.ha_client.turn_on(self.entity_id)
        elif command == "turn_off":
            return await self.ha_client.turn_off(self.entity_id)
        elif command == "set_temperature":
            return await self.ha_client.set_temperature(
                self.entity_id, params.get("temperature", 26)
            )
        elif command == "set_mode":
            return await self.ha_client.set_hvac_mode(
                self.entity_id, params.get("mode", "cool")
            )
        return False

    async def discover_capabilities(self) -> List:
        """发现设备能力"""
        # 从 HA 获取支持的特性
        state = await self.ha_client.get_state(self.entity_id)
        if state:
            supported_features = state.attributes.get("supported_features", 0)
            # 解析 supported_features...
            return []
        return []

    def update_state_from_ha(self, ha_state: Dict) -> None:
        """从 HA 状态更新"""
        state = ha_state.get("state", "")
        attrs = ha_state.get("attributes", {})

        self.state.is_on = state not in ["off", "unavailable"]
        self.state.brightness = attrs.get("brightness", 100)
        self.state.color_temp = attrs.get("color_temp", 4000)
        self.state.temperature = attrs.get("temperature")
        self.state.mode = attrs.get("hvac_mode") or attrs.get("mode")
        self.state.volume = attrs.get("volume_level", 50) * 100 if "volume_level" in attrs else None
        self.state.extra = attrs

        self.status = DeviceStatus.ONLINE if state != "unavailable" else DeviceStatus.OFFLINE
        self.last_updated = None  # 需要从时间戳解析

    # 实现基类的抽象方法
    async def turn_on(self, brightness=None, color_temp=None, color=None) -> bool:
        params = {}
        if brightness:
            params["brightness"] = brightness
        if color_temp:
            params["color_temp"] = color_temp
        if color:
            params["color"] = color
        return await self.execute("turn_on", params if params else None)

    async def turn_off(self) -> bool:
        return await self.execute("turn_off")

    async def set_brightness(self, value: int) -> bool:
        return await self.execute("set_brightness", {"brightness": value})

    async def set_color_temp(self, value: int) -> bool:
        return await self.execute("set_color_temp", {"mireds": value})

    async def set_color(self, color: str) -> bool:
        return await self.execute("set_color", {"color": color})

    async def set_input(self, input_type: str) -> bool:
        return await self.execute("set_input", {"input": input_type})

    async def set_volume(self, level: int) -> bool:
        return await self.execute("set_volume", {"volume": level})

    async def volume_up(self) -> bool:
        return await self.execute("volume_up")

    async def volume_down(self) -> bool:
        return await self.execute("volume_down")

    async def set_temperature(self, temp: int) -> bool:
        return await self.execute("set_temperature", {"temperature": temp})

    async def set_mode(self, mode: str) -> bool:
        return await self.execute("set_mode", {"mode": mode})

    async def get_snapshot(self) -> bytes:
        raise NotImplementedError("Camera snapshot not implemented")

    async def start_stream(self) -> str:
        raise NotImplementedError("Camera stream not implemented")

    async def stop_stream(self) -> bool:
        raise NotImplementedError("Camera stream not implemented")