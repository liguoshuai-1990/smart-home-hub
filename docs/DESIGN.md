# 智能家居中控系统 - 设计文档

> 项目代号：**CrabHut** 🦀
> 创建日期：2026-02-17
> 目标平台：树莓派5 (4GB RAM)

---

## 一、项目概述

### 1.1 目标

构建一个语音控制的智能家居中控系统，支持：
- 🎙️ 本地语音识别（离线运行）
- 💡 智能灯光控制
- 📽️ 投影仪控制
- ❄️ 空调控制
- 📹 门外监视器集成
- 🏠 Home Assistant 集成作为设备管理层
- 🔌 良好的扩展性，方便后续添加新设备

### 1.2 约束条件

| 约束 | 说明 |
|------|------|
| 硬件成本 | 零额外花费，仅使用现有设备 |
| 运行环境 | 树莓派5 4G裸板（无红外模块确认） |
| 模型限制 | 仅开源/本地可运行模型 |
| 安全要求 | 暂不考虑认证加密（后续可加） |

---

## 二、硬件调研

### 2.1 控制器：树莓派5 (4GB)

**能力评估：**
- ✅ 性能足够运行轻量级语音识别
- ✅ 支持 Home Assistant (HAOS 或 Docker)
- ⚠️ 无红外发射模块（需要外接或通过其他方式）
- ⚠️ 无麦克风（需要外接 USB 麦克风或阵列）

**推荐补充配件（未来可购）：**
- USB 麦克风/麦克风阵列（语音输入）
- 红外发射模块（如没有，可考虑 IR HAT 或 Broadlink RM4）
- 扬声器（语音反馈）

### 2.2 华为智能灯

**协议分析：**
- 可能协议：Wi-Fi 直连 / 蓝牙 Mesh / Zigbee
- 华为生态：HiLink 协议

**Home Assistant 集成方案：**
| 方案 | 可行性 | 说明 |
|------|--------|------|
| HUAWEI HiLink 集成 | ✅ 高 | HA 官方/社区有 Huawei HiLink 集成 |
| 蓝牙 Mesh | ⚠️ 中 | 需要蓝牙网关，RPi5 有蓝牙 |
| Matter 协议 | ❓ 未知 | 较新款支持 |

**操作步骤：**
1. 在华为智能家居App 中确认灯具型号
2. 尝试 HA 的 Huawei HiLink 集成
3. 如果失败，考虑蓝牙直连或 Matter

### 2.3 极米 Z6X 投影仪

**协议分析：**
- 网络控制：支持（极米App可控制）
- 协议：HTTP API / ADB（安卓系统）

**Home Assistant 集成方案：**
| 方案 | 可行性 | 说明 |
|------|--------|------|
| Xiaomi Projector 集成 | ✅ 高 | 极米基于小米生态，社区有集成 |
| ADB 控制 | ✅ 高 | 投影仪通常可开启 ADB，支持开关机等 |
| HTTP API | ⚠️ 中 | 需抓包分析 |

**操作步骤：**
1. 在投影仪设置中开启网络ADB
2. 尝试 HA Xiaomi Projector 集成
3. 或使用 ADB 命令控制

### 2.4 格力云佳空调

**协议分析：**
- 老款空调通常不支持 Wi-Fi
- 控制方式：红外遥控

**控制方案：**
| 方案 | 可行性 | 说明 |
|------|--------|------|
| 红外发射模块 | ⚠️ 需硬件 | RPi5 无内置红外，需外接 |
| 格力智能模块 | ❓ 未知 | 部分型号可加装 Wi-Fi 模块 |
| Broadlink RM4 | ⚠️ 需购买 | 红外射频万能遥控器 |
| 保留扩展 | 🔜 | 先预留接口，待确认硬件后实现 |

**建议：** 先实现其他设备，空调控制作为 Phase 2，待确认红外模块或购入 Broadlink 后实现。

### 2.5 TP-Link 门外监视器

**协议分析：**
- TP-Link 智能设备通常使用 Tapo 或 Kasa 协议

**Home Assistant 集成方案：**
| 方案 | 可行性 | 说明 |
|------|--------|------|
| TP-Link Tapo 集成 | ✅ 高 | HA 原生支持 Tapo 系列 |
| TP-Link Kasa 集成 | ✅ 高 | HA 原生支持 Kasa 系列 |
| ONVIF | ⚠️ 中 | 如果支持 ONVIF 协议 |

**操作步骤：**
1. 确认设备具体型号
2. 在 TP-Link App 中确认设备系列（Tapo/Kasa）
3. 使用对应 HA 集成

---

## 三、系统架构

### 3.1 整体架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                        CrabHut 智能家居中控                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────────────┐  │
│  │  语音前端   │───▶│  意图识别   │───▶│   设备控制器        │  │
│  │             │    │             │    │                     │  │
│  │ • 唤醒词    │    │ • NLU引擎   │    │ • 灯光控制          │  │
│  │ • ASR      │    │ • 意图分类   │    │ • 投影仪控制        │  │
│  │ • VAD      │    │ • 插槽提取   │    │ • 空调控制(扩展)    │  │
│  └─────────────┘    └─────────────┘    │ • 监视器控制        │  │
│         ▲                               └──────────┬──────────┘  │
│         │                                          │             │
│         │                                          ▼             │
│  ┌──────┴──────┐                       ┌─────────────────────┐  │
│  │  语音反馈   │                       │   Home Assistant    │  │
│  │             │                       │                     │  │
│  │ • TTS引擎   │◀──────────────────────│ • 设备抽象层        │  │
│  │ • 音频播放  │                       │ • 自动化引擎        │  │
│  └─────────────┘                       │ • 状态管理          │  │
│                                        └─────────────────────┘  │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 技术栈选型

| 层级 | 组件 | 选型 | 理由 |
|------|------|------|------|
| **设备管理层** | Home Assistant | Home Assistant OS / Docker | 成熟的智能家居平台，设备支持广泛 |
| **语音识别** | ASR | Whisper.cpp (量化版) 或 Vosk | 开源、可离线、RPi5性能适配 |
| **唤醒词** | Wake Word | Porcupine 或 OpenWakeWord | 轻量级、低功耗 |
| **语音合成** | TTS | Piper 或 Coqui TTS | 开源、离线、质量好 |
| **意图识别** | NLU | Rasa NLU 或 简单规则引擎 | 本地运行 |
| **后端服务** | API | Python FastAPI | 轻量、异步支持好 |
| **前端界面** | Web | Vue 3 / React | 可选，用于可视化管理 |
| **消息队列** | 内部通信 | Redis 或 内存队列 | 解耦各模块 |

### 3.3 目录结构

```
smart-home-hub/
├── config/
│   ├── settings.yaml          # 主配置文件
│   ├── devices.yaml           # 设备配置
│   └── intents.yaml           # 意图定义
├── docs/
│   ├── DESIGN.md              # 本设计文档
│   ├── HARDWARE.md            # 硬件清单与状态
│   └── API.md                 # API 文档
├── scripts/
│   ├── setup.sh               # 系统安装脚本
│   ├── install-ha.sh          # Home Assistant 安装
│   └── start.sh               # 启动脚本
├── src/
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py          # 配置管理
│   │   ├── event_bus.py       # 事件总线
│   │   └── logger.py          # 日志系统
│   ├── voice/
│   │   ├── __init__.py
│   │   ├── asr.py             # 语音识别引擎
│   │   ├── tts.py             # 语音合成引擎
│   │   ├── wakeword.py        # 唤醒词检测
│   │   └── vad.py             # 语音活动检测
│   ├── devices/
│   │   ├── __init__.py
│   │   ├── base.py            # 设备基类
│   │   ├── light.py           # 灯光设备
│   │   ├── projector.py       # 投影仪设备
│   │   ├── ac.py              # 空调设备(扩展)
│   │   ├── camera.py          # 监视器设备
│   │   └── ha_client.py       # Home Assistant 客户端
│   ├── nlu/
│   │   ├── __init__.py
│   │   ├── intent_parser.py   # 意图解析
│   │   └── slot_extractor.py  # 插槽提取
│   ├── web/
│   │   ├── __init__.py
│   │   ├── api.py             # REST API
│   │   └── websocket.py       # WebSocket 实时通信
│   ├── utils/
│   │   ├── __init__.py
│   │   └── helpers.py         # 工具函数
│   └── main.py                # 主程序入口
├── tests/
│   ├── test_voice.py
│   ├── test_devices.py
│   └── test_nlu.py
├── requirements.txt
├── pyproject.toml
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## 四、核心模块设计

### 4.1 语音处理流水线

```
┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
│  麦克风  │───▶│   VAD    │───▶│ WakeWord │───▶│   ASR    │───▶│   NLU    │
│  音频流  │    │ 语音检测 │    │ 唤醒检测 │    │ 语音转文 │    │ 意图识别 │
└──────────┘    └──────────┘    └──────────┘    └──────────┘    └──────────┘
                                                                      │
                                                                      ▼
┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
│  扬声器  │◀───│   TTS    │◀───│  响应生成 │◀───│ 设备控制 │◀───│ 意图执行 │
│  播放    │    │ 文转语音 │    │          │    │          │    │          │
└──────────┘    └──────────┘    └──────────┘    └──────────┘    └──────────┘
```

**处理流程：**
1. **VAD (语音活动检测)**：持续监听麦克风，检测人声
2. **唤醒词检测**：检测到特定词汇（如"嘿，螃蟹"）后激活
3. **ASR (自动语音识别)**：将语音转为文本
4. **NLU (自然语言理解)**：解析意图和参数
5. **意图执行**：调用对应设备控制器
6. **TTS (文本转语音)**：将结果转为语音反馈

### 4.2 意图系统设计

#### 支持的意图类型

```yaml
intents:
  # 灯光控制
  light_on:
    examples:
      - "开灯"
      - "打开灯"
      - "把灯打开"
    slots:
      - name: room
        type: room_type
        optional: true
  
  light_off:
    examples:
      - "关灯"
      - "把灯关掉"
    slots:
      - name: room
        type: room_type
        optional: true
  
  light_color:
    examples:
      - "把灯调成{color}"
      - "灯的颜色改成{color}"
    slots:
      - name: color
        type: color_type
        required: true
  
  light_brightness:
    examples:
      - "灯光调亮一点"
      - "把灯调暗"
      - "灯光调到{percent}%"
    slots:
      - name: brightness
        type: percentage
        optional: true
      - name: direction
        type: direction_type  # up/down
        optional: true

  # 投影仪控制
  projector_on:
    examples:
      - "打开投影"
      - "开投影仪"
  
  projector_off:
    examples:
      - "关闭投影"
      - "关掉投影仪"
  
  projector_input:
    examples:
      - "投影切换到{input}"
    slots:
      - name: input
        type: input_type  # HDMI/USB/网络

  # 空调控制 (扩展)
  ac_on:
    examples:
      - "开空调"
      - "打开空调"
  
  ac_off:
    examples:
      - "关空调"
  
  ac_temperature:
    examples:
      - "空调调到{temperature}度"
      - "把温度设成{temperature}度"
    slots:
      - name: temperature
        type: temperature
        required: true

  # 场景控制
  scene_activate:
    examples:
      - "打开{scene}模式"
      - "切换到{scene}模式"
    slots:
      - name: scene
        type: scene_type
        required: true

  # 查询
  query_temperature:
    examples:
      - "现在多少度"
      - "室内温度是多少"
  
  query_device_status:
    examples:
      - "灯开着吗"
      - "空调状态"
      - "{device}的状态"
```

### 4.3 设备控制器抽象

```python
# 设备基类设计
class BaseDevice(ABC):
    """所有设备的基类"""
    
    def __init__(self, device_id: str, name: str, config: dict):
        self.device_id = device_id
        self.name = name
        self.config = config
        self.status = DeviceStatus.OFFLINE
    
    @abstractmethod
    async def connect(self) -> bool:
        """连接设备"""
        pass
    
    @abstractmethod
    async def disconnect(self) -> None:
        """断开连接"""
        pass
    
    @abstractmethod
    async def get_status(self) -> DeviceStatus:
        """获取设备状态"""
        pass
    
    @abstractmethod
    async def execute(self, command: str, params: dict = None) -> bool:
        """执行命令"""
        pass
    
    @abstractmethod
    async def discover_capabilities(self) -> List[str]:
        """发现设备能力"""
        pass


class LightDevice(BaseDevice):
    """灯光设备"""
    
    async def turn_on(self, brightness: int = 100, color: str = None) -> bool:
        pass
    
    async def turn_off(self) -> bool:
        pass
    
    async def set_brightness(self, value: int) -> bool:
        pass
    
    async def set_color(self, color: str) -> bool:
        pass
    
    async def set_color_temp(self, temp: int) -> bool:
        pass


class ProjectorDevice(BaseDevice):
    """投影仪设备"""
    
    async def turn_on(self) -> bool:
        pass
    
    async def turn_off(self) -> bool:
        pass
    
    async def set_input(self, input_type: str) -> bool:
        pass
    
    async def set_volume(self, level: int) -> bool:
        pass


class ACDevice(BaseDevice):
    """空调设备 (扩展)"""
    
    async def turn_on(self) -> bool:
        pass
    
    async def turn_off(self) -> bool:
        pass
    
    async def set_temperature(self, temp: int) -> bool:
        pass
    
    async def set_mode(self, mode: str) -> bool:  # cool/heat/fan/auto
        pass
```

### 4.4 Home Assistant 集成

```python
# HA 客户端设计
class HomeAssistantClient:
    """Home Assistant API 客户端"""
    
    def __init__(self, url: str, token: str):
        self.url = url
        self.token = token
        self.ws = None
    
    async def connect(self) -> bool:
        """建立 WebSocket 连接"""
        pass
    
    async def call_service(self, domain: str, service: str, 
                          entity_id: str, data: dict = None) -> bool:
        """调用 HA 服务"""
        pass
    
    async def get_state(self, entity_id: str) -> dict:
        """获取实体状态"""
        pass
    
    async def subscribe_events(self, callback: Callable):
        """订阅状态变化事件"""
        pass
    
    # 便捷方法
    async def turn_on(self, entity_id: str) -> bool:
        return await self.call_service("homeassistant", "turn_on", entity_id)
    
    async def turn_off(self, entity_id: str) -> bool:
        return await self.call_service("homeassistant", "turn_off", entity_id)
    
    async def set_light_brightness(self, entity_id: str, brightness: int) -> bool:
        return await self.call_service("light", "turn_on", entity_id, 
                                       {"brightness_pct": brightness})
    
    async def set_light_color(self, entity_id: str, 
                             color_name: str = None,
                             rgb_color: tuple = None) -> bool:
        data = {}
        if color_name:
            data["color_name"] = color_name
        if rgb_color:
            data["rgb_color"] = list(rgb_color)
        return await self.call_service("light", "turn_on", entity_id, data)
```

---

## 五、开发计划

### Phase 1: 基础设施搭建 (第1-2周)

**目标：** 搭建项目骨架和 Home Assistant 环境

- [ ] 创建项目结构
- [ ] 安装配置 Home Assistant (Docker 方式)
- [ ] 接入第一个设备（TP-Link 监视器 或 华为灯）
- [ ] 实现基础 API 框架
- [ ] 配置管理和日志系统

**交付物：**
- 可运行的 HA 环境
- 至少一个设备可控制
- 基础 API 可用

### Phase 2: 语音系统核心 (第3-4周)

**目标：** 实现离线语音识别和合成

- [ ] 麦克风音频采集
- [ ] VAD 语音活动检测
- [ ] 唤醒词检测 (Porcupine/OpenWakeWord)
- [ ] ASR 语音识别 (Whisper.cpp/Vosk)
- [ ] TTS 语音合成 (Piper)
- [ ] 音频播放

**交付物：**
- 可唤醒的语音系统
- 识别中文语音指令
- 可语音反馈结果

### Phase 3: 意图识别与设备控制 (第5-6周)

**目标：** 实现完整的语音控制链路

- [ ] 意图解析器
- [ ] 插槽提取
- [ ] 设备控制器实现
  - [ ] 华为灯控制
  - [ ] 极米投影仪控制
- [ ] HA 服务调用
- [ ] 多设备协调控制

**交付物：**
- 完整的"开灯"->"好的"链路
- 多设备语音控制

### Phase 4: 扩展与优化 (第7-8周)

**目标：** 扩展设备和优化体验

- [ ] 空调控制（如有红外模块）
- [ ] 场景模式（观影模式、睡眠模式等）
- [ ] Web 管理界面
- [ ] 性能优化
- [ ] 错误处理和日志
- [ ] 文档完善

**交付物：**
- 完整可用的智能家居中控
- 管理界面
- 完整文档

---

## 六、扩展性设计

### 6.1 设备扩展

新增设备只需：
1. 创建继承 `BaseDevice` 的设备类
2. 在 `devices.yaml` 添加配置
3. 在 `intents.yaml` 添加相关意图

```yaml
# devices.yaml 示例
devices:
  living_room_light:
    type: light
    name: 客厅灯
    provider: huawei_hilink
    entity_id: light.living_room
    
  projector:
    type: projector
    name: 投影仪
    provider: xiaomi_projector
    host: 192.168.1.100
    
  # 未来扩展示例
  bedroom_light:
    type: light
    name: 卧室灯
    provider: yeelight
    entity_id: light.bedroom
    
  robot_vacuum:
    type: vacuum
    name: 扫地机器人
    provider: roborock
    entity_id: vacuum.robot
```

### 6.2 场景扩展

```yaml
# scenes.yaml 示例
scenes:
  movie_night:
    name: 观影模式
    actions:
      - device: living_room_light
        action: turn_off
      - device: projector
        action: turn_on
      - device: projector
        action: set_input
        params:
          input: hdmi1
  
  good_night:
    name: 晚安模式
    actions:
      - device: all_lights
        action: turn_off
      - device: projector
        action: turn_off
      - device: ac
        action: set_temperature
        params:
          temperature: 26
          mode: cool
  
  leave_home:
    name: 离家模式
    actions:
      - device: all_lights
        action: turn_off
      - device: projector
        action: turn_off
      - device: ac
        action: turn_off
```

### 6.3 预留接口

```python
# 为未来设备预留的基类
class SensorDevice(BaseDevice):
    """传感器设备"""
    async def get_reading(self) -> Any:
        pass

class CameraDevice(BaseDevice):
    """摄像头设备"""
    async def get_snapshot(self) -> bytes:
        pass
    
    async def start_stream(self) -> str:
        pass

class VacuumDevice(BaseDevice):
    """扫地机器人"""
    async def start_clean(self) -> bool:
        pass
    
    async def stop_clean(self) -> bool:
        pass
    
    async def return_home(self) -> bool:
        pass

class SpeakerDevice(BaseDevice):
    """智能音箱"""
    async def play(self, url: str = None) -> bool:
        pass
    
    async def pause(self) -> bool:
        pass
    
    async def set_volume(self, level: int) -> bool:
        pass
```

---

## 七、运行要求

### 7.1 硬件要求

| 组件 | 最低要求 | 推荐配置 |
|------|----------|----------|
| 树莓派 | RPi 5 4GB | RPi 5 8GB |
| 存储 | 32GB SD卡 | 64GB SSD |
| 麦克风 | USB 麦克风 | ReSpeaker 2-Mics HAT |
| 扬声器 | 3.5mm 音箱 | USB 音箱 |

### 7.2 软件要求

```
- 操作系统: Raspberry Pi OS (64-bit) 或 Ubuntu
- Python: 3.11+
- Docker: 24.0+ (用于 Home Assistant)
- Home Assistant: 2024.x 或更高
```

### 7.3 性能预估

| 模块 | 内存占用 | CPU占用 |
|------|----------|---------|
| Home Assistant | ~500MB | 低 |
| Whisper.cpp (small) | ~500MB | 中 |
| Porcupine 唤醒词 | ~50MB | 极低 |
| Piper TTS | ~100MB | 低 |
| 业务逻辑 | ~100MB | 低 |
| **总计** | **~1.3GB** | **中等** |

> 💡 4GB 内存足够运行，8GB 更宽裕

---

## 八、风险与对策

| 风险 | 可能性 | 影响 | 对策 |
|------|--------|------|------|
| 华为灯协议不支持 | 中 | 高 | 尝试蓝牙直连或购买智能窗帘/开关替代 |
| 投影仪无法网络控制 | 低 | 中 | 使用红外发射模块物理控制 |
| 无红外模块控制空调 | 高 | 中 | Phase 2 购买 Broadlink 或放弃空调控制 |
| 语音识别准确率低 | 中 | 中 | 优化模型、增加训练数据 |
| 性能不足 | 低 | 中 | 使用轻量级模型、量化 |

---

## 九、下一步行动

1. **确认硬件状态**
   - 树莓派5 是否有麦克风/扬声器/红外模块
   - 华为灯具体型号

2. **安装 Home Assistant**
   - 选择安装方式 (HAOS / Docker)
   - 运行安装脚本

3. **接入第一个设备**
   - 最可能成功的是 TP-Link 监视器

4. **开始编码**
   - 从基础框架开始

---

*文档版本: 1.0*
*最后更新: 2026-02-17*