// ==================== 配置区 ====================
const soName = "libmetasec_ml.so";

// 监控的核心函数偏移列表
const targetFuncAddrs = [
0x2E66B4, // 1. 底层风控指纹生成与状态矩阵组装
    0x17700C, // 2. 网络签名参数处理入口
    // 0x2E6694, // 3. 内存状态机动态寻址与状态回写函数
    // 0x358e14  // 4. 常量解密与请求头派生出口
];

// ==================== 辅助解析函数 ====================
function parseUrlQuery(url) {
    var params = {};
    if (!url || url.indexOf("?") === -1) return params;
    var queryString = url.split("?")[1];
    var pairs = queryString.split("&");
    for (var i = 0; i < pairs.length; i++) {
        var pair = pairs[i].split("=");
        if (pair.length === 2) {
            params[decodeURIComponent(pair[0])] = decodeURIComponent(pair[1].replace(/\+/g, " "));
        }
    }
    return params;
}

function safeReadString(ptr) {
    if (!ptr || ptr.isNull()) return null;
    try {
        var str = ptr.readCString();
        if (str && str.length > 0) return str;
    } catch (e) {}
    return null;
}

// 格式化风控明文 JSON 为中文语义版
function formatSecurityJson(rawJsonStr) {
    try {
        var raw = JSON.parse(rawJsonStr);
        return {
            "【摄像头与传感器物理位掩码】cmr": raw.cmr,
            "【摄像头底层驱动扩展特征】cmr2": raw.cmr2,
            "【设备底层硬件摘要哈希】un_h": raw.un_h,
            "【网络代理与VPN检测】vpn": raw.vpn === 0 ? "未挂代理/直连(0)" : "检测到代理/VPN(1)",
            "【系统完整性与Root/沙盒状态】sts": raw.sts + " (59=命中Root/调试/挂载异常)",
            "【内核特征校验摘要】kd": raw.kd,
            "【Framework框架完整性摘要】fkd": raw.fkd,
            "【进程与父进程UID校验】pd": raw.pd,
            "【多开/分身状态】do": raw.do === 1 ? "主空间单开(1)" : "多开分身异常(" + raw.do + ")",
            "【开机与启动生命周期时序】lp": raw.lp,
            "【反Hook与内存扫描特征矩阵】fl": raw.fl,
            "【安全环境就绪状态】tk": raw.tk
        };
    } catch (e) {
        return rawJsonStr;
    }
}

// ==================== 核心 Hook 采集 ====================
function hookAllSecurityFingerprints() {
    const soModule = Process.findModuleByName(soName);
    if (!soModule) {
        console.error("[-] 未找到模块：" + soName);
        return;
    }

    const baseAddr = soModule.base;
    console.log(`[+] 成功加载 ${soName}，基址: ${baseAddr}`);

    targetFuncAddrs.forEach(offset => {
        const funcPtr = baseAddr.add(offset);
        console.log(`[*] 注册 Hook 偏移: 0x${offset.toString(16)} -> ${funcPtr}`);

        Interceptor.attach(funcPtr, {
            onEnter: function (args) {
                var collectedFingerprint = {};
                var currentHookOffset = "0x" + offset.toString(16);
                var generatedHeaders = {};

                for (let i = 0; i < 20; i++) {
                    var str = safeReadString(args[i]);
                    if (!str) continue;

                    // 1. 捕获核心风控状态明文 JSON
                    if (str.indexOf('"cmr"') !== -1 && str.indexOf('"fl"') !== -1) {
                        collectedFingerprint["【风控系统状态明文体检报告】"] = formatSecurityJson(str);
                    }

                    // 2. 捕获 URL 并在其中提取硬件与环境指纹
                    if (str.startsWith("http://") || str.startsWith("https://")) {
                        var query = parseUrlQuery(str);
                        if (query.device_type || query.device_id || query.iid) {
                            collectedFingerprint["【网络请求URL硬件明文指纹】"] = {
                                "设备型号 (device_type)": query.device_type,
                                "设备品牌 (device_brand)": query.device_brand,
                                "CPU芯片型号 (cpu_model)": query.cpu_model,
                                "SOC平台 (soc_platform)": query.soc_platform,
                                "是否支持64位 (cpu_support64)": query.cpu_support64,
                                "指令集架构 (host_abi)": query.host_abi,
                                "屏幕物理分辨率 (resolution)": query.resolution,
                                "屏幕像素密度 (dpi)": query.dpi,
                                "安卓系统版本 (os_version)": query.os_version,
                                "系统API级别 (os_api)": query.os_api,
                                "设备标识ID (device_id)": query.device_id,
                                "安装ID (iid)": query.iid,
                                "设备关联UUID (cdid)": query.cdid,
                                "网络类型 (ac)": query.ac,
                                "渠道标识 (channel)": query.channel,
                                "时间戳 (ts / _rticket)": query.ts || query._rticket
                            };
                        }
                    }

                    // 3. 捕获派生生成的请求头 Token 与安全参数（严格匹配有效可见字符串）
                    const headerMap = {
                        "X-Perseus": "X-Perseus (设备强加密Token)",
                        "X-Gorgon": "X-Gorgon (请求签名)",
                        "X-Khronos": "X-Khronos (时间戳)",
                        "X-Argus": "X-Argus (环境安全参数)",
                        "X-Ladon": "X-Ladon (反作弊Token)",
                        "X-Helios": "X-Helios",
                        "X-Medusa": "X-Medusa"
                    };

                    if (headerMap[str]) {
                        var val = safeReadString(args[3]) || safeReadString(args[i + 1]);
                        // 过滤长度过短或包含控制乱码的脏数据
                        if (val && val.length >= 8 && /^[\x20-\x7E]+$/.test(val)) {
                            generatedHeaders[headerMap[str]] = val;
                        }
                    }
                }

                if (Object.keys(generatedHeaders).length > 0) {
                    collectedFingerprint["【已生成的安全请求头Token】"] = generatedHeaders;
                }

                // 只有当实际解析出有效字段时才输出
                if (Object.keys(collectedFingerprint).length > 0) {
                    console.log("\n" + "=".repeat(28) + ` [捕获设备指纹与签名数据 @ ${currentHookOffset}] ` + "=".repeat(28));
                    console.log(JSON.stringify(collectedFingerprint, null, 4));
                    console.log("=".repeat(86) + "\n");
                }
            },
            onLeave: function(retVal) {
                if (offset === 0x358e14 && !retVal.isNull()) {
                    var retStr = safeReadString(retVal);
                    if (retStr && retStr.length > 20 && !retStr.startsWith("http") && /^[\x20-\x7E]+$/.test(retStr)) {
                        // console.log(`[0x358e14 解密生成成品] -> "${retStr}"`);
                    }
                }
            }
        });
    });

    console.log(`[*] 全量指纹与签名生成监控已就绪...`);
}

// ==================== 启动 ====================
setImmediate(function () {
    setTimeout(hookAllSecurityFingerprints, 2500);
});

// frida -Uf  com.ss.android.ugc.aweme -l 输出指纹.js
