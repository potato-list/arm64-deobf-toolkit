import sys
from pathlib import Path

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# 将本文件所在的项目根目录注入 sys.path，保证无论从哪个目录启动都能正确导入 client/core/algorithms
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from client import DouyinClient

client = DouyinClient()

# 示例：注册小米 14 设备（开启 random_suffix=True 避免相同品牌/机型文件覆盖）
new_device = client.register_device(
    model_name="xiaomi_14",
    app_version="douyin_v40",
    random_suffix=True
)

print(f"新设备注册完成: 名称={new_device.get('device_name')} | DID={new_device.get('device_id')} | IID={new_device.get('install_id')} | Token={(new_device.get('device_token', ''))}位 | odin_tt={(new_device.get('odin_tt', ''))}位")