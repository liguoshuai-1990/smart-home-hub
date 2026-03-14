# CrabHut 🦀 智能家居中控

> 一个运行在树莓派5上的离线语音智能家居控制系统

## 项目简介

CrabHut 是一个开源的智能家居中控系统，支持：
- 🎙️ **离线语音控制** - 无需联网，隐私安全
- 🏠 **Home Assistant 集成** - 强大的设备支持
- 💡 **多设备控制** - 灯光、投影仪、空调等
- 🔌 **良好扩展性** - 方便添加新设备

## 硬件支持

| 设备 | 状态 | 说明 |
|------|------|------|
| 华为智能灯 | 🔜 待确认 | HiLink 协议 / 蓝牙 Mesh |
| 极米 Z6X 投影仪 | 🔜 待确认 | ADB / HTTP API |
| 格力云佳空调 | ⏳ Phase 2 | 需红外模块 |
| TP-Link 监视器 | 🔜 待确认 | Tapo / Kasa 集成 |

## 快速开始

```bash
# 克隆项目
git clone https://github.com/your-repo/crabhut.git
cd crabhut

# 安装依赖
pip install -r requirements.txt

# 配置
cp config/settings.yaml.example config/settings.yaml
# 编辑 settings.yaml

# 运行
python src/main.py
```

## 项目结构

```
crabhut/
├── config/          # 配置文件
├── docs/            # 文档
├── scripts/         # 安装脚本
├── src/             # 源代码
│   ├── core/        # 核心模块
│   ├── voice/       # 语音处理
│   ├── devices/     # 设备控制
│   ├── nlu/         # 意图识别
│   └── web/         # Web API
└── tests/           # 测试
```

## 开发状态

- [x] 项目设计
- [ ] 基础框架
- [ ] Home Assistant 集成
- [ ] 语音识别
- [ ] 设备控制

## 文档

- [设计文档](docs/DESIGN.md)
- [硬件清单](docs/HARDWARE.md)
- [API 文档](docs/API.md)

## 许可证

MIT License

---

*用 🦀 和 ❤️ 打造*