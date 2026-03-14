#!/bin/bash
# Home Assistant Docker 安装脚本

set -e

echo "🏠 Home Assistant Docker 安装"
echo "=============================="

# 检查 Docker
if ! command -v docker &> /dev/null; then
    echo "错误：Docker 未安装"
    echo "请先安装 Docker: curl -fsSL https://get.docker.com | sh"
    exit 1
fi

# 创建 HA 目录
HA_DIR="$HOME/homeassistant"
mkdir -p "$HA_DIR/config"

echo "Home Assistant 将安装到：$HA_DIR"

# 创建 docker-compose.yml
cat > "$HA_DIR/docker-compose.yml" << 'EOF'
version: '3'
services:
  homeassistant:
    container_name: homeassistant
    image: ghcr.io/home-assistant/home-assistant:stable
    volumes:
      - ./config:/config
      - /etc/localtime:/etc/localtime:ro
    restart: unless-stopped
    network_mode: host
    privileged: true
EOF

# 启动 HA
echo "启动 Home Assistant..."
cd "$HA_DIR"
docker-compose up -d

echo ""
echo "✅ Home Assistant 安装完成！"
echo ""
echo "访问地址：http://$(hostname).local:8123"
echo "首次启动需要几分钟..."
echo ""
echo "获取长期访问令牌后，更新 CrabHut 的 config/settings.yaml"