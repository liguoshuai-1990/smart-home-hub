"""意图解析器 - 基于规则和模糊匹配"""

import re
import yaml
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass

from src.core.config import Config
from src.core.logger import Logger

logger = Logger(__name__)


@dataclass
class Intent:
    """意图"""
    name: str
    slots: Dict[str, Any] = None
    confidence: float = 1.0
    text: str = ""

    def __post_init__(self):
        if self.slots is None:
            self.slots = {}


class IntentParser:
    """意图解析器"""

    def __init__(self, config: Config):
        self.config = config
        self.intents: Dict[str, Dict] = {}
        self._patterns: Dict[str, List[Tuple[re.Pattern, Dict]]] = {}
        self._initialized = False

    def load_intents(self, path: str = "config/intents.yaml") -> bool:
        """加载意图配置"""
        intent_path = Path(path)
        if not intent_path.exists():
            logger.warning(f"意图配置文件不存在：{path}")
            return False

        with open(intent_path, "r", encoding="utf-8") as f:
            self.intents = yaml.safe_load(f) or {}

        # 编译正则模式
        self._compile_patterns()

        self._initialized = True
        logger.info(f"加载 {len(self.intents)} 个意图")
        return True

    def _compile_patterns(self) -> None:
        """编译意图匹配模式"""
        for intent_name, intent_config in self.intents.items():
            if not intent_config.get("enabled", True):
                continue

            self._patterns[intent_name] = []
            examples = intent_config.get("examples", [])

            for example in examples:
                pattern, slot_names = self._example_to_pattern(example)
                if pattern:
                    self._patterns[intent_name].append((pattern, slot_names))

    def _example_to_pattern(self, example: str) -> Tuple[Optional[re.Pattern], Dict]:
        """将示例转换为正则模式"""
        slot_names = {}
        slot_index = 0

        # 替换插槽 {slot_name} 为捕获组
        def replace_slot(match):
            nonlocal slot_index
            slot_name = match.group(1)
            slot_names[slot_index] = slot_name
            slot_index += 1
            return r"(.+?)"

        pattern_text = re.sub(r'\{(\w+)\}', replace_slot, example)

        # 转义其他特殊字符
        pattern_text = re.escape(pattern_text)
        pattern_text = re.sub(r'\\\(\.\+\\\)', r'(.+?)', pattern_text)

        try:
            pattern = re.compile(pattern_text, re.IGNORECASE)
            return pattern, slot_names
        except re.error as e:
            logger.error(f"正则编译失败：{example} - {e}")
            return None, {}

    def parse(self, text: str) -> Optional[Intent]:
        """解析文本，识别意图"""
        if not self._initialized:
            self.load_intents()

        text = text.strip()
        if not text:
            return None

        logger.debug(f"解析文本：{text}")

        # 尝试匹配每个意图
        for intent_name, patterns in self._patterns.items():
            for pattern, slot_names in patterns:
                match = pattern.search(text)
                if match:
                    # 提取插槽值
                    slots = {}
                    for idx, slot_name in slot_names.items():
                        value = match.group(idx + 1)
                        slots[slot_name] = self._process_slot_value(slot_name, value)

                    logger.info(f"匹配意图：{intent_name}, 插槽：{slots}")
                    return Intent(
                        name=intent_name,
                        slots=slots,
                        confidence=0.9,
                        text=text
                    )

        # 简单关键词匹配（后备方案）
        intent = self._simple_match(text)
        if intent:
            return intent

        logger.warning(f"未匹配到意图：{text}")
        return None

    def _process_slot_value(self, slot_name: str, value: str) -> Any:
        """处理插槽值"""
        value = value.strip()

        # 数字类型
        if slot_name in ["percent", "temperature", "brightness"]:
            # 提取数字
            match = re.search(r'\d+', value)
            if match:
                return int(match.group())

        # 颜色温度映射
        if slot_name == "color_temp":
            color_map = {
                "暖": "warm",
                "黄": "warm",
                "中": "neutral",
                "自然": "neutral",
                "冷": "cool",
                "白": "cool"
            }
            for key, val in color_map.items():
                if key in value:
                    return val
            return "neutral"

        # 场景映射
        if slot_name == "scene":
            scene_map = {
                "观影": "movie_night",
                "电影": "movie_night",
                "晚安": "good_night",
                "睡觉": "good_night",
                "休息": "good_night",
                "离家": "leave_home",
                "出门": "leave_home"
            }
            for key, val in scene_map.items():
                if key in value:
                    return val
            return value

        return value

    def _simple_match(self, text: str) -> Optional[Intent]:
        """简单关键词匹配"""
        text_lower = text.lower()

        # 灯光
        if any(k in text_lower for k in ["开灯", "打开灯"]):
            return Intent(name="light_on", text=text)
        if any(k in text_lower for k in ["关灯", "关闭灯"]):
            return Intent(name="light_off", text=text)

        # 投影仪
        if any(k in text_lower for k in ["开投影", "打开投影"]):
            return Intent(name="projector_on", text=text)
        if any(k in text_lower for k in ["关投影", "关闭投影"]):
            return Intent(name="projector_off", text=text)

        # 空调
        if "开空调" in text_lower or "打开空调" in text_lower:
            return Intent(name="ac_on", text=text, slots={"enabled": False})
        if "关空调" in text_lower or "关闭空调" in text_lower:
            return Intent(name="ac_off", text=text, slots={"enabled": False})

        # 场景
        if "观影" in text_lower or "看电影" in text_lower:
            return Intent(name="scene_activate", text=text, slots={"scene": "movie_night"})
        if "晚安" in text_lower or "睡觉" in text_lower:
            return Intent(name="scene_activate", text=text, slots={"scene": "good_night"})

        # 问候
        if any(k in text_lower for k in ["你好", "在吗", "嘿螃蟹"]):
            return Intent(name="greeting", text=text)

        # 感谢
        if any(k in text_lower for k in ["谢谢", "感谢"]):
            return Intent(name="thanks", text=text)

        return None