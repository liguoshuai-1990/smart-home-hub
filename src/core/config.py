"""配置管理模块"""

import yaml
from pathlib import Path
from typing import Any, Optional
from pydantic import BaseModel, Field


class SystemConfig(BaseModel):
    """系统配置"""
    name: str = "CrabHut"
    version: str = "0.1.0"
    log_level: str = "INFO"
    language: str = "zh-CN"


class WakeWordConfig(BaseModel):
    """唤醒词配置"""
    enabled: bool = True
    word: str = "嘿螃蟹"
    sensitivity: float = 0.5


class ASRConfig(BaseModel):
    """语音识别配置"""
    engine: str = "whisper"
    model: str = "small"
    language: str = "zh"


class TTSConfig(BaseModel):
    """语音合成配置"""
    engine: str = "piper"
    voice: str = "zh_CN-huayan-medium"
    speed: float = 1.0


class AudioConfig(BaseModel):
    """音频配置"""
    input_device: str = ""
    output_device: str = ""
    sample_rate: int = 16000
    channels: int = 1


class VoiceConfig(BaseModel):
    """语音配置"""
    wakeword: WakeWordConfig = Field(default_factory=WakeWordConfig)
    asr: ASRConfig = Field(default_factory=ASRConfig)
    tts: TTSConfig = Field(default_factory=TTSConfig)
    audio: AudioConfig = Field(default_factory=AudioConfig)


class NLUConfig(BaseModel):
    """自然语言理解配置"""
    engine: str = "rule"
    confidence_threshold: float = 0.6
    fuzzy_match: bool = True


class WebConfig(BaseModel):
    """Web API 配置"""
    host: str = "0.0.0.0"
    port: int = 8080
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])


class LoggingConfig(BaseModel):
    """日志配置"""
    file: str = "logs/crabhut.log"
    max_size: str = "10MB"
    backup_count: int = 5
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"


class HomeAssistantConfig(BaseModel):
    """Home Assistant 配置"""
    url: str = "http://homeassistant.local:8123"
    token: str = ""
    websocket_url: str = "ws://homeassistant.local:8123/api/websocket"


class Config(BaseModel):
    """主配置"""
    system: SystemConfig = Field(default_factory=SystemConfig)
    home_assistant: HomeAssistantConfig = Field(default_factory=HomeAssistantConfig)
    voice: VoiceConfig = Field(default_factory=VoiceConfig)
    nlu: NLUConfig = Field(default_factory=NLUConfig)
    web: WebConfig = Field(default_factory=WebConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)

    @classmethod
    def load(cls, path: str = "config/settings.yaml") -> "Config":
        """从 YAML 文件加载配置"""
        config_path = Path(path)
        if not config_path.exists():
            return cls()

        with open(config_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        return cls(**data)

    def save(self, path: str = "config/settings.yaml") -> None:
        """保存配置到 YAML 文件"""
        config_path = Path(path)
        config_path.parent.mkdir(parents=True, exist_ok=True)

        with open(config_path, "w", encoding="utf-8") as f:
            yaml.dump(self.model_dump(), f, allow_unicode=True, default_flow_style=False)