# 字节跳动 / 抖音 iOS 端六神签名与设备注册 (v40.5.0)

本项目针对字节跳动 / 抖音 iOS 平台打造了工业级签名计算、设备注册与业务请求客户端 SDK，支持完整的苹果设备硬件指纹、网关设备注册、冷启动通行证捕获、以及 iOS 专属的“六神”签名算法。

---

## 一、 核心文件架构

| 文件 / 模块 | 说明 |
| :--- | :--- |
| **`demo_ios_showcase.py`** | **全要素展示与实战联调主脚本**：一键打印 iOS 硬件指纹、冷启动凭据、六神签名具体数值，支持 `--register` 实时向网关注册新真机，并联调 5 大核心线上业务接口 |
| **`ios_client.py`** | **iOS 客户端 SDK (`IOSDouyinClient`)**：工业级封装，集成设备指纹对齐、动态新设备注册、六神验签流水线、Cookie 自动装配与高层业务 API |
| **`ios_device_registrar.py`** | **iOS 设备注册与冷启动激活引擎 (`IOSDeviceRegistrar`)**：组装 `ss_app_log` 载荷，通过 `TTEncrypt v5` 协议向 `log.snssdk.com` 注册真机换取 `device_id` / `install_id`，并向防沉迷网关发起 `cold_boot` 握手拦截 160 位 `odin_tt` |
| **`ios_hardware_templates.py`** | **苹果真实机型硬件模版库**：内置 iPhone 15 Pro, iPhone 14 Pro, iPhone 13, iPhone 12, iPhone 11 等机型的标准分辨率、DPI、屏幕缩放比与动态 UDID/CDID/IDFV 生成器 |
| **`ttencrypt_v5.py`** | **自包含 TTEncrypt v5 加密协议**：专有 S-Box AES 变体加密，带 6 字节魔数标记 `746305100000` |
| **`devices/`** | **设备持久化凭据库**：每台成功注册并激活的 iPhone 以独立 JSON 文件格式隔离落盘存储（如 `default.json`, `iphone_15_pro.json`） |
| **`demo.py`** | 基础测试脚本，已对齐 `v40.5.0`，已修复 Windows 控制台 UTF-8 编码与 Emoji 输出问题 |
| **`Encrypt.py`** | iOS 签名编排核心类，已对齐 `v40.5.0`，调度底层 Gorgon/Helios/Medusa 算法 |
| **`xGorgonEncrypt.py`** | iOS 8404 变长流密码算法实现，集成 `encrypt_gorgon_v8404` 与 `compute_xssstub_md5` |
| **`xHeliosEncrypt.py`** | iOS 34 轮非线性 Feistel 分组混淆算法 |
| **`xMedusaEncrypt.py`** | iOS 运行环境、越狱检测与 Protobuf 序列化双重加固密文 |
| **`dyEncrypt_proto.py`** | Google Protobuf 消息结构定义 |

---

## 二、 核心算法与指纹要素 (v40.5.0)

### 1. iOS 设备与环境指纹
* **支持机型**：iPhone 15 Pro (`iPhone15,2`), iPhone 14 Pro, iPhone 13, iPhone 12, iPhone 11
* **系统环境**：iOS 17.4 / 16.5 / 16.0 / 15.4 (API 18)
* **屏幕规格**：1179*2556 (DPI 460, Scale 3.0) 等
* **客户端识别**：`openudid` / `cdid` / `idfv` / `idfa` / `device_id` / `install_id`
* **网络与内核**：Cronet / TTNet iOS，User-Agent: `Aweme 40.5.0 rv:400500 (iPhone; iOS 17.4; zh_CN) Cronet`
* **应用渠道**：App Store (`aid=1128`, `version_code=40.5.0`, `build_number=400500`)

### 2. 网关冷启动下发凭证
* **`odin_tt`**：160 位十六进制长效会话通行证，由字节跳动风控网关下发并维持合法会话
* **`x-tt-dt`**：硬件设备令牌（Device Token，125 字符）
* **`store-region`**：`cn-sd` (store-region-src: `did`)

### 3. iOS 六神安全算法具体实现
1. **`X-Gorgon`**：8404 版本变长流加密，结合 Khronos、请求 URL 与 POST Payload MD5 组合异或计算
2. **`X-Khronos`**：当前秒级 Unix 时间戳，参与防重放时间窗口对齐
3. **`X-Helios`**：iOS 34 轮非线性 Feistel 分组混淆散列（绑定 `aid=1128`）
4. **`X-Medusa`**：包含 iOS 运行环境、多维设备特征及 Protobuf 序列化的综合防刷密文（约 690+ 字符）
5. **`X-Argus`**：iOS 移动端安全 SDK 动态证书校验码
6. **`X-Ladon`**：iOS 平台设备许可证校验 Token
7. **`X-SS-STUB`**：POST 请求载荷的 32 位大写 MD5 校验哈希（GET 请求无 Body 时不包含）

---

## 三、 快速运行与测试

进入 `IOS` 目录：

### 1. 运行当前默认激活设备的全要素展示与业务接口测试
```bash
cd f:\lsdb\IOS
python demo_ios_showcase.py
```

### 2. 实时向字节跳动网关注册全新真机并立即联调
```bash
# 注册全新 iPhone 15 Pro
python demo_ios_showcase.py --register --model iphone_15_pro

# 注册全新 iPhone 14 Pro
python demo_ios_showcase.py --register --model iphone_14_pro
```

---

## 四、 Python 代码调用示例

```python
from ios_client import IOSDouyinClient

# 1. 实例化 iOS 客户端（自动从 devices/ 载入默认已激活设备或自动注册）
client = IOSDouyinClient()

# 2. 如果需要，随时注册一台全新 iPhone 真机
# new_dev = client.register_device(model_name="iphone_15_pro", save_name="my_new_iphone")

# 3. 查询作品详情 (POST /aweme/v1/aweme/detail/)
aweme = client.get_aweme_detail(aweme_id="7512447087637417251")
detail = aweme.get("aweme_detail", {})
print("视频文案:", detail.get("desc"))
print("发布作者:", detail.get("author", {}).get("nickname"))
print("点赞数量:", detail.get("statistics", {}).get("digg_count"))

# 4. 获取全网实时热搜榜单 (GET /aweme/v1/hot/search/list/)
hot_data = client.get_hot_search()
for item in hot_data.get("data", {}).get("word_list", [])[:5]:
    print(f"热搜: {item.get('word')} | 热度: {item.get('hot_value')}")

# 5. 实时搜索联想自动补全 (GET /aweme/v1/search/sug/)
sug_data = client.search_suggest(keyword="特斯拉")
for item in sug_data.get("sug_list", [])[:3]:
    print("联想推荐:", item.get("content"))

# 6. 获取视频评论列表 (GET /aweme/v1/comment/list/)
comments = client.get_comments(aweme_id="7512447087637417251", count=10)
print("评论接口状态:", comments.get("status_code"))

# 7. 底层自由签署任意 API 接口
signed = client.sign_request(
    method="GET",
    url="https://aweme.snssdk.com/aweme/v1/feed/",
    params={"type": "0", "count": "6"}
)
print("生成的六神签名:", signed["signatures"])
print("组装后的 Headers:", signed["header"])
```
