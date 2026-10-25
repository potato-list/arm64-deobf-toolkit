# -*- coding: utf-8 -*-
"""
抖音设备注册测试 HTTP API
========================
基于 注册设备demo.py 的 register_device 能力封装为 REST API，供第三方测试调用。

依赖: fastapi, uvicorn, tiktok_signer, requests, pycryptodome

启动:
    & "E:/python/python.exe" "注册设备API.py" --host 127.0.0.1 --port 8000

远程让外部访问（可选）:
    & "E:/python/python.exe" "注册设备API.py" --host 0.0.0.0 --port 8000
    或配合 ngrok:  ngrok http 8000

接口:
    GET  /health          服务健康检查
    POST /api/register    注册一台全新设备（核心，对应 注册设备demo.py 的逻辑）
    GET  /api/devices     列出已注册设备（fingerprints/devices/ 下）
"""

import sys
import argparse
import json
from pathlib import Path
from typing import Optional

# 注入项目根路径，保证无论从哪个目录启动都能导入 client/core/algorithms
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from client import DouyinClient

try:
    from fastapi import FastAPI, HTTPException
    from pydantic import BaseModel, Field
    import uvicorn
except ImportError as e:
    print("[!] 缺少 Web 依赖，请先安装: pip install fastapi uvicorn")
    raise

app = FastAPI(
    title="抖音设备注册测试 API",
    description="基于 注册设备demo.py 的 register_device 能力封装。用于设备注册测试。",
    version="1.0.0",
)

_client: Optional[DouyinClient] = None


def get_client() -> DouyinClient:
    """懒初始化 DouyinClient，复用连接池/会话，避免每次请求重复初始化。"""
    global _client
    if _client is None:
        _client = DouyinClient()
    return _client


class RegisterRequest(BaseModel):
    """对应 register_device() 的参数。"""
    model_name: str = Field(
        "xiaomi_14",
        description="机型模板: xiaomi_14 / huawei_mate60 / pixel_4 等",
    )
    app_version: str = Field(
        "douyin_v40",
        description="应用版本预设",
    )
    random_suffix: bool = Field(
        True,
        description="True 则追加4位随机hex后缀, 避免覆盖同机型文件; False 则按机型名保存",
    )
    save_name: Optional[str] = Field(
        None,
        description="自定义保存文件名(不带.json); 传了则优先使用",
    )


@app.get("/health")
def health():
    """服务健康检查。"""
    return {
        "status": "ok",
        "service": "douyin-device-register-api",
        "version": app.version,
    }


@app.post("/api/register")
def register_device(req: RegisterRequest):
    """
    注册一台全新设备（核心接口）。
    对应 demo: client.register_device(model_name, app_version, random_suffix=True)
    """
    try:
        dev = get_client().register_device(
            model_name=req.model_name,
            app_version=req.app_version,
            save_name=req.save_name,
            random_suffix=req.random_suffix,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"设备注册失败: {e}")

    return {
        "code": 0,
        "msg": "设备注册成功",
        "data": {
            "device_name": dev.get("device_name"),
            "device_id": dev.get("device_id"),
            "install_id": dev.get("install_id"),
            "device_token_len": len(dev.get("device_token", "")),
            "device_token": dev.get("device_token", ""),
            "odin_tt_len": len(dev.get("odin_tt", "")),
            "odin_tt": dev.get("odin_tt", ""),
        },
    }


@app.get("/api/devices")
def list_devices():
    """列出 fingerprints/devices/ 下已注册的全部设备。"""
    dev_dir = PROJECT_ROOT / "fingerprints" / "devices"
    result = []
    if dev_dir.exists():
        for f in sorted(dev_dir.glob("*.json")):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            result.append({
                "file": f.name,
                "device_name": data.get("device_name", f.stem),
                "device_id": data.get("device_id"),
                "install_id": data.get("install_id"),
                "device_token_len": len(data.get("device_token", "")),
                "odin_tt_len": len(data.get("odin_tt", "")),
            })
    return {"code": 0, "msg": "ok", "count": len(result), "data": result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="抖音设备注册测试 API")
    parser.add_argument("--host", default="127.0.0.1",
                        help="监听地址(默认127.0.0.1; 外部访问用0.0.0.0)")
    parser.add_argument("--port", type=int, default=8000,
                        help="监听端口(默认8000)")
    args = parser.parse_args()
    print(f"[+] 抖音设备注册测试 API 启动于 http://{args.host}:{args.port}  (文档: /docs)")
    uvicorn.run(app, host=args.host, port=args.port)
