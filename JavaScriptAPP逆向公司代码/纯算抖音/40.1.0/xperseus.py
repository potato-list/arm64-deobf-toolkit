"""
xperseus.py — X-Perseus (40.1.0 新增算法) 纯算高层接口

原理:
  libmetasec_ml.so 的 sub_2E01B8 是 libsscronet.so 注册的 HTTP 签名回调,
  输入 (URL 字符串, 请求头描述串 "name\\r\\nvalue\\r\\n..."),
  内部经 VM 引擎 (命令 369) 一次生成全部七神参数, 返回 "\\r\\n" 头部缓冲:
    X-Neptune\\r\\n<val>\\r\\nX-Perseus\\r\\n<val>\\r\\nX-Medusa\\r\\n<val>\\r\\n
    X-Argus\\r\\n<val>\\r\\nX-Gorgon\\r\\n<val>\\r\\nX-Helios\\r\\n<val>\\r\\n
    X-Ladon\\r\\n<val>\\r\\nX-Khronos\\r\\n<ts>
  xperseus_emu.py 用 Unicorn 加载该 so 并真实执行 sub_2E01B8, 本模块
  封装成单例接口供 demo.py 调用。

用法:
    from xperseus import generate
    sigs = generate(signed_url, headers={"host": "aweme.snssdk.com",
                                         "user-agent": "..."})
    # sigs: {"x-perseus": ..., "x-medusa": ..., ..., "x-khronos": "1788191296"}

注意:
  - 引擎初始化 (ELF 加载 + JNI_OnLoad) 约 20-40 秒, 只执行一次, 单例复用。
  - 每次签名生成约 30 秒 (VM 字节码解释执行)。
"""
import os
import time
import threading

from xperseus_emu import parse_header_buffer

DEFAULT_SO = r"F:\so文件库合计\抖音\40.1.0\libmetasec_ml.so"

_emu = None
_emu_lock = threading.Lock()
_init_error = None


def _get_emu(so_path=None, verbose=False):
    """惰性单例: 初始化 MetasecEmu (一次约 20-40s), 失败信息缓存"""
    global _emu, _init_error
    if _emu is not None:
        return _emu
    with _emu_lock:
        if _emu is not None:
            return _emu
        from xperseus_emu import MetasecEmu
        path = so_path or DEFAULT_SO
        if not os.path.isfile(path):
            raise FileNotFoundError(
                "libmetasec_ml.so 不存在: %s (可用 so_path= 指定)" % path)
        t0 = time.time()
        emu = MetasecEmu(path, verbose=verbose)
        if verbose:
            print("[xperseus] 引擎初始化完成 %.1fs" % (time.time() - t0))
        _emu = emu
        return _emu


def headers_to_cronet_str(headers) -> str:
    """普通 dict 头部 -> cronet 请求头描述串 (name\\r\\nvalue 交替)"""
    if not headers:
        return ""
    parts = []
    for k, v in headers.items():
        parts.append(str(k))
        parts.append(str(v))
    return "\r\n".join(parts) + "\r\n"


def generate(url, headers=None, so_path=None, verbose=False, freeze_ts=None):
    """
    生成 X-Perseus 及全部七神签名。

    url:     已签名的完整请求 URL (含 query)
    headers: 请求头 dict, 如 {"host": ..., "user-agent": ...};
             至少提供 host / user-agent, 否则 VM 输入不完整。
    freeze_ts: 冻结墙钟时间戳 (秒)。传入 URL 中的 ts 可保证引擎生成的
               x-khronos 与请求参数时间戳完全一致 (推荐)。
    返回:    dict, 如 {"x-perseus": "...", "x-medusa": "...",
                      "x-argus": ..., "x-gorgon": ..., "x-helios": ...,
                      "x-ladon": ..., "x-khronos": "1788191296",
                      "x-neptune": ...}
    失败:    返回 {} (调用方应回退到纯算签名)。
    """
    emu = _get_emu(so_path=so_path, verbose=verbose)
    emu.freeze_ts = int(freeze_ts) if freeze_ts is not None else None
    t0 = time.time()
    cronet_headers = headers_to_cronet_str(headers)
    buf = emu.call_http_callback(url, cronet_headers)
    if not buf:
        if verbose:
            print("[xperseus] 引擎返回空缓冲 (url=%r)" % url[:80])
        return {}
    sigs = parse_header_buffer(buf)
    sigs = {k.lower(): v for k, v in sigs.items()}
    if verbose:
        print("[xperseus] 生成 %d 个签名头, 耗时 %.1fs"
              % (len(sigs), time.time() - t0))
    return sigs


if __name__ == "__main__":
    # 独立测试
    TEST_URL = ("https://aweme.snssdk.com/aweme/v1/general/search/single/"
                "?keyword=test&offset=0&count=10&search_source=normal_search"
                "&device_id=3839455012295091&iid=17978832456789&aid=1128"
                "&version_code=400900&device_type=LE2110&device_brand=OnePlus"
                "&ts=%d&_rticket=%d&cdid=12345678-1234-1234-1234-123456789012"
                % (int(time.time()), int(time.time() * 1000)))
    TEST_HEADERS = {
        "host": "aweme.snssdk.com",
        "user-agent": ("com.ss.android.ugc.aweme/400901 (Linux; U; Android 14;"
                       " zh_CN; LE2110; Build/RKQ1.211119.001;)"),
        "accept-encoding": "gzip",
        "sdk-version": "2",
        "aid": "1128",
        "accept": "application/json",
        "content-type": "application/x-www-form-urlencoded",
        "x-ss-dp": "1128",
        "pass-through": "x-gorgon|x-khronos|x-ladon|x-argus|x-gorgon",
    }
    sigs = generate(TEST_URL, TEST_HEADERS, verbose=True)
    for k, v in sigs.items():
        print("%s: %s" % (k, v[:96] + ("..." if len(v) > 96 else "")))
    print("ALL DONE" if sigs else "GENERATE FAILED")
