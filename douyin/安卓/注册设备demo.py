# -*- coding: utf-8 -*-
"""
抖音设备注册 API 服务 (v40.5.0)
================================
将 DeviceRegistrar 封装为 HTTP 接口，供外部调用方远程注册新设备。

启动方式:
  python 注册设备demo.py
  (Linux 后台运行: nohup python 注册设备demo.py > api.log 2>&1 &)

鉴权方式:
  请求头携带  X-Api-Key: <你的密钥>
  密钥来源(二选一):
    1. 环境变量 API_SECRET_KEY (支持逗号分隔多个密钥, 分发给不同调用方)
    2. 未设置时自动随机生成一个强密钥, 启动时打印在控制台
"""

import os
import sys
import secrets
from pathlib import Path

# ========== 【重点】必须放在所有网络导入之前 ==========
for _k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
           "http_proxy", "https_proxy", "all_proxy"):
    os.environ.pop(_k, None)
os.environ["NO_PROXY"] = "*"
# ======================================================

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# 确保任意目录启动都能找到项目模块
sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
import uvicorn

from client import DouyinClient
from fingerprints import list_available_models

app = FastAPI(title="抖音设备注册API", version="1.0")

# ===================== 密钥配置 =====================
# 优先读环境变量 API_SECRET_KEY，支持逗号分隔多个密钥
# 例:  set API_SECRET_KEY=key111111,key222222  (Linux 用 export)
# 不设置则自动生成随机密钥并在启动时打印
_env_keys = os.environ.get("API_SECRET_KEY", "").strip()
if _env_keys:
    VALID_KEYS = {k.strip() for k in _env_keys.split(",") if k.strip()}
else:
    VALID_KEYS = {secrets.token_hex(16)}  # 32位随机密钥
# ====================================================

HOST = os.environ.get("API_HOST", "0.0.0.0")
PORT = int(os.environ.get("API_PORT", "8000"))


class RegisterReq(BaseModel):
    model_name: str = "huawei_mate60"     # 硬件模板, 见 GET /models
    app_version: str = "douyin_v40"       # APP 版本预设
    save_name: str | None = None          # 自定义设备保存名(可选)
    random_suffix: bool = True            # 同名设备追加随机后缀, 防止覆盖


def check_key(x_api_key: str | None) -> None:
    if not x_api_key or x_api_key not in VALID_KEYS:
        raise HTTPException(status_code=401, detail="API Key 错误，拒绝访问")


@app.get("/")
def root():
    """健康检查 + 密钥提示"""
    return {
        "code": 0,
        "msg": "抖音设备注册API 运行中",
        "endpoints": ["GET /models", "POST /register_device"],
        "auth": "请求头 X-Api-Key"
    }


@app.get("/models")
def get_models(x_api_key: str | None = Header(default=None)):
    """列出所有可用的设备硬件模板"""
    check_key(x_api_key)
    return {"code": 0, "msg": "success", "data": list_available_models()}


@app.post("/register_device")
def register_device(
    req: RegisterReq,
    x_api_key: str | None = Header(default=None)
):
    """注册一台全新设备, 返回设备凭证"""
    check_key(x_api_key)

    try:
        client = DouyinClient(timeout=30)
        new_device = client.register_device(
            model_name=req.model_name,
            app_version=req.app_version,
            save_name=req.save_name,
            random_suffix=req.random_suffix
        )
        return {
            "code": 0,
            "msg": "success",
            "data": new_device
        }
    except Exception as e:
        return {
            "code": -1,
            "msg": f"register failed: {str(e)}",
            "data": None
        }


if __name__ == "__main__":
    print("=" * 60)
    print("抖音设备注册API 启动")
    print(f"监听地址: http://{HOST}:{PORT}")
    print(f"接口文档: http://127.0.0.1:{PORT}/docs")
    print("-" * 60)
    print("调用方密钥 (发给调用方, 请求头 X-Api-Key):")
    for k in VALID_KEYS:
        print(f"  {k}")
    print("=" * 60)

    # ✅ 直接传入app实例，不写文件名字符串，不会报模块导入错误
    uvicorn.run(app, host=HOST, port=PORT)
