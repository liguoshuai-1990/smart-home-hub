# 快速开始指南 🦀

## 项目已完成内容

### ✅ Phase 1: 项目初始化 (已完成)

- [x] 项目目录结构
- [x] 设计文档 (DESIGN.md)
- [x] 硬件清单 (HARDWARE.md)
- [x] 配置文件
  - [x] settings.yaml - 系统配置
  - [x] devices.yaml - 设备配置
  - [x] intents.yaml - 意图定义
- [x] 核心代码框架
  - [x] main.py - 主程序入口
  - [x] core/ - 配置、日志、事件总线
  - [x] devices/ - 设备管理、HA 客户端
  - [x] voice/ - 语音处理 (VAD、唤醒词、ASR、TTS)
  - [x] nlu/ - 意图解析
  - [x] web/ - REST API
  - [x] utils/ - 工具函数
- [x] 测试框架
- [x] 安装脚本

---

## 下一步行动

### 1️⃣ 安装 Home Assistant (必须先完成)

```bash
# 运行安装脚本
cd /home/zrlgs/.openclaw/workspace/smart-home-hub
bash scripts/install-ha.sh
```

等待 Home Assistant 启动后：
1. 访问 http://raspberrypi.local:8123
2. 创建账户
3. 集成设备：
   - TP-Link Tapo/Kasa (门外监视器)
   - Huawei HiLink (华为灯)
   - Xiaomi Projector (极米投影仪)
4. 获取长期访问令牌：
   - 个人资料 → 长期访问令牌 → 创建令牌

### 2️⃣ 确认硬件信息

请帅帅确认以下信息：

- [ ] 树莓派 5 是否有红外发射模块？
- [ ] 是否有 USB 麦克风？
- [ ] 是否有音箱/扬声器？
- [ ] 华为灯的具体型号？
- [ ] TP-Link 监视器的具体型号 (Tapo 还是 Kasa)?

### 3️⃣ 配置项目

编辑 `config/settings.yaml`:

```yaml
home_assistant:
  url: "http://raspberrypi.local:8123"
  token: "你的长期访问令牌"
  websocket_url: "ws://raspberrypi.local:8123/api/websocket"
```

编辑 `config/devices.yaml`:

```yaml
lights:
  main_light:
    name: "主灯"
    entity_id: "light.living_room"  # 从 HA 获取
    room: "客厅"

projectors:
  main_projector:
    name: "投影仪"
    entity_id: "media_player.projector"
    host: "192.168.1.xxx"  # 投影仪 IP

cameras:
  door_camera:
    name: "门外监视器"
    entity_id: "camera.door"
```

### 4️⃣ 安装依赖

```bash
cd /home/zrlgs/.openclaw/workspace/smart-home-hub
bash scripts/setup.sh
```

### 5️⃣ 运行测试

```bash
source venv/bin/activate
pytest tests/
```

### 6️⃣ 启动系统

```bash
source venv/bin/activate
python src/main.py
```

---

## 当前状态

| 模块 | 状态 | 说明 |
|------|------|------|
| Home Assistant | ⏳ 待安装 | 需要先安装配置 |
| 设备接入 | ⏳ 待配置 | 需要 HA 实体 ID |
| 语音识别 | 📦 框架完成 | 需要安装 whisper/vosk |
| 语音合成 | 📦 框架完成 | 需要安装 piper |
| 唤醒词 | 📦 框架完成 | 需要训练模型 |
| 意图识别 | ✅ 完成 | 支持基础意图 |
| Web API | ✅ 完成 | 可测试 |

---

## 硬件建议 (零成本方案)

### 麦克风
- **现有方案**: 使用手机作为网络麦克风 (需额外开发)
- **推荐**: USB 麦克风 (~¥20)

### 扬声器
- **现有方案**: 树莓派 3.5mm 音频输出 + 小音箱
- **推荐**: USB 音箱 (~¥30)

### 红外模块 (空调控制)
- **方案 1**: 树莓派红外 HAT (~¥15)
- **方案 2**: Broadlink RM4 mini (~¥80)
- **方案 3**: 放弃空调控制，仅用灯光和投影

---

## 开发优先级

### Phase 2 (1-2 周)
1. 安装配置 Home Assistant
2. 接入 TP-Link 监视器 (最容易)
3. 接入华为灯
4. 测试 Web API 控制

### Phase 3 (2-3 周)
1. 安装语音识别 (Whisper.cpp)
2. 安装语音合成 (Piper)
3. 实现基础语音控制链路

### Phase 4 (3-4 周)
1. 接入投影仪
2. 实现场景模式
3. 优化体验

### Phase 5 (可选)
1. 红外模块 + 空调控制
2. Web 管理界面
3. 移动端 App

---

## 常见问题

### Q: 没有麦克风能用吗？
A: 可以！先用 Web API 或命令行测试，后续再加麦克风。

### Q: 语音识别准确吗？
A: Whisper 中文识别率很高，但树莓派 5 需要 2-3 秒响应时间。

### Q: 必须用 Home Assistant 吗？
A: 不是必须，但 HA 能简化设备接入，推荐先用 HA。

### Q: 能在笔记本上先开发吗？
A: 可以！除了语音采集，其他功能都能在笔记本上开发测试。

---

## 联系帅帅

需要确认的事项：
1. ✅ 硬件清单确认
2. ✅ Home Assistant 安装
3. ✅ 设备实体 ID 收集

有任何问题随时问我！🦀

---

*最后更新：2026-02-17*