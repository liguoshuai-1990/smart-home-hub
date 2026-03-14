"""意图解析器测试"""

import pytest
from src.core.config import Config
from src.nlu.parser import IntentParser


@pytest.fixture
def parser():
    """创建解析器"""
    config = Config()
    parser = IntentParser(config)
    parser.load_intents("config/intents.yaml")
    return parser


class TestIntentParser:
    """意图解析器测试"""

    def test_light_on_simple(self, parser):
        """测试简单开灯"""
        intent = parser.parse("开灯")
        assert intent is not None
        assert intent.name == "light_on"

    def test_light_on_with_room(self, parser):
        """测试带房间的开灯"""
        intent = parser.parse("打开客厅的灯")
        assert intent is not None
        assert intent.name == "light_on"

    def test_light_off(self, parser):
        """测试关灯"""
        intent = parser.parse("关灯")
        assert intent is not None
        assert intent.name == "light_off"

    def test_projector_on(self, parser):
        """测试开投影"""
        intent = parser.parse("打开投影仪")
        assert intent is not None
        assert intent.name == "projector_on"

    def test_projector_off(self, parser):
        """测试关投影"""
        intent = parser.parse("关闭投影")
        assert intent is not None
        assert intent.name == "projector_off"

    def test_brightness_set(self, parser):
        """测试设置亮度"""
        intent = parser.parse("灯光调到 50%")
        assert intent is not None
        assert intent.name == "light_brightness_set"
        assert intent.slots.get("percent") == 50

    def test_scene_activate(self, parser):
        """测试场景激活"""
        intent = parser.parse("打开观影模式")
        assert intent is not None
        assert intent.name == "scene_activate"
        assert intent.slots.get("scene") == "movie_night"

    def test_greeting(self, parser):
        """测试问候"""
        intent = parser.parse("你好")
        assert intent is not None
        assert intent.name == "greeting"

    def test_unknown_intent(self, parser):
        """测试未知意图"""
        intent = parser.parse("今天天气怎么样")
        assert intent is None