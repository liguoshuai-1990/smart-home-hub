"""设备基类"""

from abc import ABC, abstractmethod
from enum import Enum
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

from src.core.logger import Logger

logger = Logger(__name__)


class DeviceStatus(Enum):
    """设备状态"""
    OFFLINE = "offline"
    ONLINE = "online"
    BUSY = "busy"
    ERROR = "error"


class DeviceType(Enum):
    """设备类型"""
    LIGHT = "light"
    PROJECTOR = "projector"
    AC = "ac"
    CAMERA = "camera"
    SPEAKER = "speaker"
    SENSOR = "sensor"
    VACUUM = "vacuum"
    UNKNOWN = "unknown"


@dataclass
class DeviceCapability:
    """设备能力"""
    name: str
    params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DeviceState:
    """设备状态"""
    is_on: bool = False
    brightness: int = 100
    color_temp: int = 4000
    temperature: Optional[int] = None
    mode: Optional[str] = None
    volume: Optional[int] = None
    extra: Dict[str, Any] = field(default_factory=dict)


class BaseDevice(ABC):
    """所有设备的基类"""

    def __init__(self, device_id: str, name: str, config: Dict[str, Any]):
        self.device_id = device_id
        self.name = name
        self.config = config
        self.status = DeviceStatus.OFFLINE
        self.state = DeviceState()
        self.capabilities: List[DeviceCapability] = []
        self.last_updated: Optional[datetime] = None

        logger.info(f"初始化设备: {name} ({device_id})")

    @abstractmethod
    async def connect(self) -> bool:
        """连接设备

        Returns:
            连接是否成功
        """
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """断开连接"""
        pass

    @abstractmethod
    async def get_status(self) -> DeviceStatus:
        """获取设备状态

        Returns:
            当前设备状态
        """
        pass

    @abstractmethod
    async def execute(self, command: str, params: Dict[str, Any] = None) -> bool:
        """执行命令

        Args:
            command: 命令名称
            params: 命令参数

        Returns:
            执行是否成功
        """
        pass

    @abstractmethod
    async def discover_capabilities(self) -> List[DeviceCapability]:
        """发现设备能力

        Returns:
            设备支持的能力列表
        """
        pass

    @property
    def is_online(self) -> bool:
        """设备是否在线"""
        return self.status in [DeviceStatus.ONLINE, DeviceStatus.BUSY]

    def update_state(self, **kwargs) -> None:
        """更新设备状态"""
        for key, value in kwargs.items():
            if hasattr(self.state, key):
                setattr(self.state, key, value)
        self.last_updated = datetime.now()
        logger.debug(f"设备 {self.name} 状态更新: {kwargs}")

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "device_id": self.device_id,
            "name": self.name,
            "status": self.status.value,
            "state": {
                "is_on": self.state.is_on,
                "brightness": self.state.brightness,
                "color_temp": self.state.color_temp,
                "temperature": self.state.temperature,
                "mode": self.state.mode,
                "volume": self.state.volume,
                "extra": self.state.extra
            },
            "capabilities": [c.name for c in self.capabilities],
            "last_updated": self.last_updated.isoformat() if self.last_updated else None
        }


class LightDevice(BaseDevice):
    """灯光设备"""

    def __init__(self, device_id: str, name: str, config: Dict[str, Any]):
        super().__init__(device_id, name, config)
        self.device_type = DeviceType.LIGHT

    @abstractmethod
    async def turn_on(self, brightness: int = None,
                     color_temp: int = None,
                     color: str = None) -> bool:
        """开灯"""
        pass

    @abstractmethod
    async def turn_off(self) -> bool:
        """关灯"""
        pass

    @abstractmethod
    async def set_brightness(self, value: int) -> bool:
        """设置亮度 (1-100)"""
        pass

    @abstractmethod
    async def set_color_temp(self, value: int) -> bool:
        """设置色温 (单位: K)"""
        pass

    @abstractmethod
    async def set_color(self, color: str) -> bool:
        """设置颜色"""
        pass


class ProjectorDevice(BaseDevice):
    """投影仪设备"""

    def __init__(self, device_id: str, name: str, config: Dict[str, Any]):
        super().__init__(device_id, name, config)
        self.device_type = DeviceType.PROJECTOR
        self.state.volume = 50  # 默认音量

    @abstractmethod
    async def turn_on(self) -> bool:
        """开机"""
        pass

    @abstractmethod
    async def turn_off(self) -> bool:
        """关机"""
        pass

    @abstractmethod
    async def set_input(self, input_type: str) -> bool:
        """设置输入源 (hdmi1, hdmi2, usb, network)"""
        pass

    @abstractmethod
    async def set_volume(self, level: int) -> bool:
        """设置音量 (0-100)"""
        pass

    @abstractmethod
    async def volume_up(self) -> bool:
        """音量增加"""
        pass

    @abstractmethod
    async def volume_down(self) -> bool:
        """音量减少"""
        pass


class ACDevice(BaseDevice):
    """空调设备"""

    def __init__(self, device_id: str, name: str, config: Dict[str, Any]):
        super().__init__(device_id, name, config)
        self.device_type = DeviceType.AC
        self.state.temperature = 26  # 默认温度
        self.state.mode = "cool"  # 默认模式

    @abstractmethod
    async def turn_on(self) -> bool:
        """开机"""
        pass

    @abstractmethod
    async def turn_off(self) -> bool:
        """关机"""
        pass

    @abstractmethod
    async def set_temperature(self, temp: int) -> bool:
        """设置温度 (16-30)"""
        pass

    @abstractmethod
    async def set_mode(self, mode: str) -> bool:
        """设置模式 (cool, heat, fan, auto, dry)"""
        pass


class CameraDevice(BaseDevice):
    """摄像头设备"""

    def __init__(self, device_id: str, name: str, config: Dict[str, Any]):
        super().__init__(device_id, name, config)
        self.device_type = DeviceType.CAMERA

    @abstractmethod
    async def get_snapshot(self) -> bytes:
        """获取快照"""
        pass

    @abstractmethod
    async def start_stream(self) -> str:
        """开始推流，返回流地址"""
        pass

    @abstractmethod
    async def stop_stream(self) -> bool:
        """停止推流"""
        pass