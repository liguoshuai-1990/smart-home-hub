"""Web API - FastAPI"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Dict, Any, List, Optional

from src.core.logger import Logger

logger = Logger(__name__)


class CommandRequest(BaseModel):
    """命令请求"""
    intent: str
    slots: Dict[str, Any] = None


class DeviceStatus(BaseModel):
    """设备状态"""
    device_id: str
    name: str
    type: str
    status: str
    state: Dict[str, Any]


def create_app(crabhut_app=None) -> FastAPI:
    """创建 FastAPI 应用"""

    app = FastAPI(
        title="CrabHut API",
        description="智能家居中控系统 API",
        version="0.1.0"
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/")
    async def root():
        """根路径"""
        return {
            "name": "CrabHut",
            "version": "0.1.0",
            "status": "running"
        }

    @app.get("/health")
    async def health_check():
        """健康检查"""
        return {"status": "healthy"}

    @app.get("/api/devices")
    async def get_devices():
        """获取所有设备"""
        if not crabhut_app or not crabhut_app.device_manager:
            return {"devices": []}

        devices = []
        for device_id, device in crabhut_app.device_manager.devices.items():
            devices.append({
                "device_id": device.device_id,
                "name": device.name,
                "type": device.config.get("type", "unknown"),
                "status": device.status.value,
                "state": device.state.__dict__ if device.state else {}
            })

        return {"devices": devices}

    @app.get("/api/devices/{device_id}")
    async def get_device(device_id: str):
        """获取单个设备"""
        if not crabhut_app or not crabhut_app.device_manager:
            raise HTTPException(status_code=404, detail="设备管理器未初始化")

        device = crabhut_app.device_manager.get_device(device_id)
        if not device:
            raise HTTPException(status_code=404, detail="设备不存在")

        return {
            "device_id": device.device_id,
            "name": device.name,
            "type": device.config.get("type", "unknown"),
            "status": device.status.value,
            "state": device.state.__dict__ if device.state else {},
            "capabilities": [c.name for c in device.capabilities]
        }

    @app.post("/api/devices/{device_id}/command")
    async def device_command(device_id: str, request: CommandRequest):
        """发送设备命令"""
        if not crabhut_app or not crabhut_app.device_manager:
            raise HTTPException(status_code=404, detail="设备管理器未初始化")

        device = crabhut_app.device_manager.get_device(device_id)
        if not device:
            raise HTTPException(status_code=404, detail="设备不存在")

        try:
            success = await device.execute(request.intent, request.slots)
            return {
                "success": success,
                "device_id": device_id,
                "command": request.intent
            }
        except Exception as e:
            logger.exception(f"设备命令执行失败：{e}")
            raise HTTPException(status_code=500, detail=str(e))

    @app.post("/api/intent")
    async def parse_intent(text: str):
        """解析意图"""
        if not crabhut_app or not crabhut_app.intent_parser:
            raise HTTPException(status_code=404, detail="意图解析器未初始化")

        intent = crabhut_app.intent_parser.parse(text)
        if not intent:
            return {
                "intent": None,
                "text": text,
                "confidence": 0
            }

        return {
            "intent": intent.name,
            "slots": intent.slots,
            "confidence": intent.confidence,
            "text": text
        }

    @app.post("/api/execute")
    async def execute_command(request: CommandRequest):
        """执行命令"""
        if not crabhut_app or not crabhut_app.device_manager:
            raise HTTPException(status_code=404, detail="设备管理器未初始化")

        from src.devices.manager import Intent
        intent = Intent(
            name=request.intent,
            slots=request.slots or {}
        )

        response = await crabhut_app.device_manager.execute_intent(intent)

        return {
            "success": True,
            "intent": request.intent,
            "response": response
        }

    @app.get("/api/scenes")
    async def get_scenes():
        """获取场景列表"""
        if not crabhut_app or not crabhut_app.device_manager:
            return {"scenes": []}

        # 从设备配置中读取场景
        scenes = crabhut_app.device_manager._device_configs.get("scenes", {})
        return {
            "scenes": [
                {"id": k, "name": v.get("name", k), "description": v.get("description", "")}
                for k, v in scenes.items()
            ]
        }

    @app.post("/api/scenes/{scene_id}/activate")
    async def activate_scene(scene_id: str):
        """激活场景"""
        if not crabhut_app or not crabhut_app.device_manager:
            raise HTTPException(status_code=404, detail="设备管理器未初始化")

        from src.devices.manager import Intent
        intent = Intent(
            name="scene_activate",
            slots={"scene": scene_id}
        )

        response = await crabhut_app.device_manager.execute_intent(intent)

        return {
            "success": True,
            "scene": scene_id,
            "response": response
        }

    @app.get("/api/status")
    async def get_status():
        """获取系统状态"""
        return {
            "name": "CrabHut",
            "version": "0.1.0",
            "status": "running",
            "devices_count": len(crabhut_app.device_manager.devices) if crabhut_app and crabhut_app.device_manager else 0
        }

    return app