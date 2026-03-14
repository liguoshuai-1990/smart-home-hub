#!/bin/bash
# CrabHut 安装脚本

set -e

echo "🦀 CrabHut 安装脚本"
echo "=================="

# 检查 Python 版本
echo "检查 Python 版本..."
python3 --version || {
    echo "错误：需要 Python 3.11+"
    exit 1
}

# 创建虚拟环境
echo "创建虚拟环境..."
python3 -m venv venv
source venv/bin/activate

# 升级 pip
echo "升级 pip..."
pip install --upgrade pip

# 安装依赖
echo "安装依赖..."
pip install -r requirements.txt

# 创建必要目录
echo "创建目录..."
mkdir -p logs models config

# 创建配置示例
if [ ! -f config/settings.yaml ]; then
    echo "创建配置文件..."
    cp config/settings.yaml.example config/settings.yaml 2>/dev/null || true
fi

echo ""
echo "✅ 安装完成！"
echo ""
echo "下一步:"
echo "1. 编辑 config/settings.yaml 配置 Home Assistant 等信息"
echo "2. 安装 Home Assistant (参考 docs/DESIGN.md)"
echo "3. 运行：source venv/bin/activate && python src/main.py"
echo ""