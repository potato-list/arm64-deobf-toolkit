"""巨量「不限提取」新接口（``/unlimited/getips``，``result_type=text`` + ``auth_info=1``）
的响应解析、账密记账与出口 URL 拼装。

2026-10-24 换接口时实测到的三点差异，全部在这里钉死（依据见 ``proxy_pool.py`` 配置区注释）：

① 单次固定 50 个：``sign`` 与整条 query 绑定，``num`` 改小改大都 401 → 单次量只能
   从 URL 的 ``num=`` 读出来，不能再 ``format(num=...)``；旧的 ``{num}`` 占位 URL 仍要能用。
② 正文是**纯文本行**，但**错误体仍是 JSON**（``{"code":401,...}``）→ 解析器必须先探 JSON，
   否则签名失效会被静默当成「取到 0 个 IP」，池子空转还看不出原因。
③ 每行 ``ip:port:用户名:密码``：池内主键归一成 ``ip:port``，账密单独记在 ``_PROXY_AUTH``，
   只在 :func:`proxy_pool.proxy_url` 拼出口 URL 时才带上 —— raw 会进日志 / 冷却记录 /
   minter verbose / 心跳 / 落库产物，密码绝不能跟着到处跑。
"""

from __future__ import annotations

import pytest

from iphone_duo_stock.engine import proxy_pool as pp


class _FakeResp:
    """``urllib.request.urlopen`` 的最小替身（只需支持 with + read）。"""

    def __init__(self, body: str) -> None:
        self._body = body.encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_FakeResp":
        return self

    def __exit__(self, *exc: object) -> bool:
        return False


def _stub_urlopen(monkeypatch: pytest.MonkeyPatch, bodies: list[str]) -> list[str]:
    """把 ``urlopen`` 换成按调用顺序发 ``bodies`` 的假实现，返回被请求过的 URL 列表。"""
    urls: list[str] = []

    def fake(url, timeout=None):  # noqa: ANN001, ANN202 - 贴合 stdlib 签名即可
        urls.append(str(url))
        return _FakeResp(bodies[min(len(urls) - 1, len(bodies) - 1)])

    monkeypatch.setattr(pp.urllib.request, "urlopen", fake)
    return urls


# ---------------------------------------------------------------- ② 文本 / JSON 双形态
def test_text_body_is_normalized_and_auth_registered() -> None:
    body = ("203.0.113.11:41001:13797321993:S5gm2vqC\n"
            "203.0.113.12:41002:13797321993:S5gm2vqC\n")
    raws, surplus = pp._parse_juliang_body(body)
    assert raws == ["203.0.113.11:41001", "203.0.113.12:41002"]
    assert surplus is None                                   # text 模式没有 surplus 字段
    assert pp.proxy_auth("203.0.113.11:41001") == ("13797321993", "S5gm2vqC")


def test_text_body_two_field_lines_still_work() -> None:
    """不带账密的 ``ip:port``（ip-pool / 旧接口）必须照常解析，且不会误记账密。"""
    raws, _ = pp._parse_juliang_body("203.0.113.21:41021\n203.0.113.22:41022\n")
    assert raws == ["203.0.113.21:41021", "203.0.113.22:41022"]
    assert pp.proxy_auth("203.0.113.21:41021") is None


def test_json_error_body_is_surfaced_not_silently_empty(monkeypatch, capsys) -> None:
    """签名失效（改任何参数都会这样）必须打出 code/msg，而不是安静地返回 0 个 IP。"""
    monkeypatch.setattr(pp, "QUIET", False)
    raws, surplus = pp._parse_juliang_body(
        '{"code":401,"msg":"签名校验失败，请参照开发文档修改或联系客服处理","data":null}')
    assert (raws, surplus) == ([], None)
    out = capsys.readouterr().out
    assert "API 错误" in out and "401" in out


def test_legacy_json_body_keeps_surplus() -> None:
    """旧 ``/company/dynamic`` 的 JSON 响应（含 surplus_quantity）仍要能解析。"""
    raws, surplus = pp._parse_juliang_body(
        '{"code":200,"msg":"ok","data":{"surplus_quantity":9330,'
        '"proxy_list":["203.0.113.31:80","203.0.113.32:81"]}}')
    assert raws == ["203.0.113.31:80", "203.0.113.32:81"]
    assert surplus == 9330


def test_json_dict_items_register_auth() -> None:
    raws, _ = pp._parse_juliang_body(
        '{"code":200,"data":{"proxy_list":[{"ip":"203.0.113.41","port":"82",'
        '"username":"u2","password":"p2"}]}}')
    assert raws == ["203.0.113.41:82"]
    assert pp.proxy_auth("203.0.113.41:82") == ("u2", "p2")


def test_empty_and_malformed_bodies() -> None:
    assert pp._parse_juliang_body("") == ([], None)
    assert pp._parse_juliang_body("   \n \n") == ([], None)
    raws, _ = pp._parse_juliang_body("oops\n203.0.113.51:notaport:u:p\n203.0.113.52:83:u:p\n")
    assert raws == ["203.0.113.52:83"]


# ---------------------------------------------------------------- ③ 归一 / 出口 URL
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("203.0.113.61:84", "203.0.113.61:84"),
        ("  203.0.113.62:85  ", "203.0.113.62:85"),
        ("203.0.113.63:86:u3:p3", "203.0.113.63:86"),
        ("", ""),
        (None, ""),
        ("nope", ""),
        ("203.0.113.64:port:u:p", ""),
        ("203.0.113.65:87:u:p:extra", ""),
    ],
)
def test_normalize_raw(raw, expected) -> None:
    assert pp.normalize_raw(raw) == expected
    if expected and raw and raw.count(":") == 3:
        assert pp.proxy_auth(expected) == ("u3", "p3")


def test_proxy_url_adds_credentials_only_when_known() -> None:
    pp.normalize_raw("203.0.113.71:91:u4:p4")
    assert pp.proxy_url("203.0.113.71:91") == "http://u4:p4@203.0.113.71:91"
    assert pp.proxy_url("203.0.113.72:92") == "http://203.0.113.72:92"   # 无账密 → 白名单
    assert pp.proxy_url("") == ""
    # 也容忍调用方直接把接口原行传进来
    assert pp.proxy_url("203.0.113.73:93:u5:p5") == "http://u5:p5@203.0.113.73:93"


def test_proxy_url_percent_encodes_credentials() -> None:
    pp._register_auth("203.0.113.74:94", "user@corp", "p@ss:word/x")
    url = pp.proxy_url("203.0.113.74:94")
    assert url.startswith("http://") and url.endswith("@203.0.113.74:94")
    assert "user%40corp" in url and "p%40ss%3Aword%2Fx" in url


def test_make_proxy_uses_same_url_for_both_schemes() -> None:
    pp.normalize_raw("203.0.113.75:95:u6:p6")
    assert pp.make_proxy("203.0.113.75:95") == {
        "http": "http://u6:p6@203.0.113.75:95",
        "https": "http://u6:p6@203.0.113.75:95",
    }


def test_dedup_normalizes_and_drops_malformed() -> None:
    out = pp._dedup(["203.0.113.81:96:u7:p7", "203.0.113.81:96", "203.0.113.82:97",
                     "", "junk", "203.0.113.83:x:u:p"])
    assert out == ["203.0.113.81:96", "203.0.113.82:97"]


# ---------------------------------------------------------------- ① 单次量 / 调用次数
def test_per_call_is_read_from_signed_url() -> None:
    assert pp._juliang_num_in_url("http://x/getips?auth_info=1&num=50&pt=1") == 50
    assert pp._juliang_num_in_url("http://x/getips?num=18&filter=1") == 18
    assert pp._juliang_num_in_url("http://x/getips?pt=1", default=7) == 7
    # 仓库里默认的这条就是新接口：不带 {num} 占位、单次 50
    assert pp.JULIANG_LEGACY_TEMPLATE is False
    assert pp.JULIANG_PER_CALL == pp._juliang_num_in_url(pp.JULIANG_API_URL)


def test_fetch_juliang_uses_single_call_and_keeps_url_verbatim(monkeypatch) -> None:
    """新接口签死整条 query：既不能 format，也不该为了 want<50 多发请求。"""
    monkeypatch.setattr(pp, "QUIET", True)
    body = "\n".join(f"203.0.113.{i}:4{i:04d}:u8:p8" for i in range(100, 150))
    urls = _stub_urlopen(monkeypatch, [body])
    monkeypatch.setattr(pp, "JULIANG_API_URL", pp.JULIANG_API_URL)   # 保持原样
    monkeypatch.setattr(pp, "JULIANG_LEGACY_TEMPLATE", False)
    monkeypatch.setattr(pp, "JULIANG_PER_CALL", 50)

    got = pp._fetch_juliang(6)
    assert len(urls) == 1                                            # 一次调用就够
    assert urls[0] == pp.JULIANG_API_URL                             # URL 原样、无 {num} 残留
    assert len(got) == 6                                             # 只留缺口量（同批同龄，多留无益）
    assert all(raw.count(":") == 1 for raw in got)                   # 池内主键不含账密
    assert pp.proxy_auth(got[0]) == ("u8", "p8")


def test_fetch_juliang_legacy_template_still_fans_out(monkeypatch) -> None:
    """旧的 ``{num}`` 占位 URL（单次 2 个）仍走「并发多签」老路径，不能因为改造而失效。"""
    monkeypatch.setattr(pp, "QUIET", True)
    urls = _stub_urlopen(monkeypatch, ['{"code":200,"data":{"surplus_quantity":9330,'
                                       '"proxy_list":["203.0.113.91:80","203.0.113.92:80"]}}'])
    monkeypatch.setattr(pp, "JULIANG_API_URL",
                        "http://example.invalid/getips?num={num}&result_type=json")
    monkeypatch.setattr(pp, "JULIANG_LEGACY_TEMPLATE", True)
    monkeypatch.setattr(pp, "JULIANG_PER_CALL", 2)

    got = pp._fetch_juliang(6)
    assert len(urls) == 3                                            # ceil(6/2)
    assert all(u.endswith("num=2&result_type=json") for u in urls)
    assert got == ["203.0.113.91:80", "203.0.113.92:80"]             # 三次响应相同 → 去重后 2 个


def test_fetch_juliang_swallows_transport_error(monkeypatch, capsys) -> None:
    monkeypatch.setattr(pp, "QUIET", False)

    def boom(url, timeout=None):  # noqa: ANN001, ANN202
        raise OSError("network down")

    monkeypatch.setattr(pp.urllib.request, "urlopen", boom)
    assert pp._fetch_juliang(4) == []
    assert "拉取异常" in capsys.readouterr().out


def test_password_never_reaches_pool_state_or_logs(monkeypatch, capsys) -> None:
    """raw 会进日志/心跳/落库产物 → 密码只能活在 _PROXY_AUTH 与出口 URL 里。"""
    monkeypatch.setattr(pp, "QUIET", False)
    body = "203.0.113.95:41995:13797321993:SuperSecret9\n"
    _stub_urlopen(monkeypatch, [body])
    monkeypatch.setattr(pp, "JULIANG_LEGACY_TEMPLATE", False)
    monkeypatch.setattr(pp, "JULIANG_PER_CALL", 50)

    pool = pp.ProxyPool(enabled=False)
    pool._src["203.0.113.95:41995"] = "juliang"
    pool._born["203.0.113.95:41995"] = 0.0
    pool._avail.append("203.0.113.95:41995")
    pool.penalize("203.0.113.95:41995", 60.0, "测试冷却")     # 这条会 _log(raw)
    pp._fetch_juliang(4)

    blob = capsys.readouterr().out + repr(pool.snapshot())
    assert "SuperSecret9" not in blob
    assert pp.proxy_url("203.0.113.95:41995") == "http://13797321993:SuperSecret9@203.0.113.95:41995"


def test_ip_ttl_still_applies_to_juliang() -> None:
    """新接口同样是 pt=1 秒拨（实测 65s 全死）→ TTL 主动淘汰必须继续对 juliang 生效。"""
    assert "juliang" in pp.IP_TTL_APPLIES_TO
    assert 0 < pp.IP_TTL <= 60


# ---------------------------------------------------------------- 429 瞬时限频重试
def test_fetch_juliang_retries_on_429_without_cooldown(monkeypatch) -> None:
    """用户指示：巨量 429（请求频率超出限制）等 0.5s 直接重取一批即可，不需要任何冷却。"""
    monkeypatch.setattr(pp, "QUIET", True)
    monkeypatch.setattr(pp, "JULIANG_LEGACY_TEMPLATE", False)
    monkeypatch.setattr(pp, "JULIANG_PER_CALL", 50)
    monkeypatch.setattr(pp, "JULIANG_429_RETRY_WAIT", 0.0)   # 测试里别真睡
    sleeps: list[float] = []
    monkeypatch.setattr(pp.time, "sleep", lambda s: sleeps.append(s))
    bodies = [
        '{"code":429,"msg":"请求频率超出限制，请减少单次提取数量或降低请求频率","data":null}',
        "\n".join(f"203.0.113.{i}:4{i:04d}:u9:p9" for i in range(160, 165)),
    ]
    urls = _stub_urlopen(monkeypatch, bodies)
    got = pp._fetch_juliang(5)
    assert len(urls) == 2                       # 429 后立即重取一次
    assert len(got) == 5                        # 第二次拿到 IP
    assert sleeps == [0.0]                      # 只等了 retry_wait，没有额外冷却
    assert pp._juliang_is_429(bodies[0]) is True
    assert pp._juliang_is_429(bodies[1]) is False


def test_fetch_juliang_gives_up_after_max_429(monkeypatch) -> None:
    """持续 429 时重试到上限就放弃（不无限循环），交回上层兜底/下一轮。"""
    monkeypatch.setattr(pp, "QUIET", True)
    monkeypatch.setattr(pp, "JULIANG_LEGACY_TEMPLATE", False)
    monkeypatch.setattr(pp, "JULIANG_PER_CALL", 50)
    monkeypatch.setattr(pp, "JULIANG_429_RETRY_WAIT", 0.0)
    monkeypatch.setattr(pp, "JULIANG_429_MAX_RETRY", 2)
    monkeypatch.setattr(pp.time, "sleep", lambda s: None)
    urls = _stub_urlopen(
        monkeypatch, ['{"code":429,"msg":"请求频率超出限制","data":null}'])
    assert pp._fetch_juliang(5) == []
    assert len(urls) == 3                       # 初次 + 2 次重试
