const soName = "libsscronet.so";
// 重点拦截 URL 规范化和重写的核心出口
const targetFuncAddrs = [
    0x5BB4E4, // CanonicalizeStandardURL (HTTP/HTTPS 处理出口)
    0x5B327C, // MaybeRewriteUrl (参数拼接/重写入口)
    0x5BDAB0,  // Canonicalize 分发器
    0x47db84
];

function isURL(str) {
    // 基础正则：匹配 http/https 开头，或者包含 .com/.cn 等常见域名特征
    const urlRegex = /^(https?|ftp|file):\/\/[^\s/$.?#].[^\s]*$/i;
    return urlRegex.test(str);
}

function hookOnlyURL() {
    const module = Process.findModuleByName(soName);
    if (!module) {
        console.error(`[-] 找不到模块: ${soName}`);
        return;
    }
    const baseAddr = module.base;

    targetFuncAddrs.forEach(offset => {
        const funcPtr = baseAddr.add(offset);
        Interceptor.attach(funcPtr, {
            onEnter: function(args) {
                // 在这些核心函数中，URL 通常在第一个参数 (args[0])
                // 或者在 a1 对象的偏移位置。
                for (let i = 0; i < 4; i++) { // 只检查前 4 个参数，减少干扰
                    try {
                        const p = args[i];
                        if (p.isNull()) continue;

                        // 尝试读取字符串
                        const str = p.readCString();

                        // 核心过滤逻辑：只有符合 URL 格式的才打印
                        if (str && str.length > 10 && isURL(str)) {
                            console.log(`\n[Found URL] Offset: 0x${offset.toString(16)} | Arg: ${i}`);
                            console.log(str);

                            // 如果你想要追踪这个 URL 关联的堆栈，取消注释下面这行
                            // console.log(Thread.backtrace(this.context, Backtracer.ACCURATE).map(DebugSymbol.fromAddress).join('\n'));
                        }
                    } catch (e) {
                        // 忽略非内存指针导致的异常
                    }
                }
            }
        });
    });
    console.log(`[*] URL 专用拦截器已启动，监听 ${targetFuncAddrs.length} 个核心位置...`);
}

// 延迟启动确保 libsscronet.so 加载完成
setTimeout(hookOnlyURL, 6000);
// frida -Uf com.ss.android.ugc.aweme -l 获取7神必要参数.js > dy.txt
// frida -Un 抖音 -l 获取6神必要参数.js



