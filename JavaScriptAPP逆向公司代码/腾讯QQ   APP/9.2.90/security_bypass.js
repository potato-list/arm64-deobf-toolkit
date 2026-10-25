/**
 * 腾讯 QQ / 图灵盾 libjavacrypto.so 物理直接内存无痕透视脚本
 * 修复Frida Module全局API不存在报错，全版本兼容
 */
function runJniBufferExtractor() {
    console.log("[*] ----------------------------------------------------");
    console.log("[*] 正在绕过参数与句柄混淆，直接对 JNI 物理缓冲区执行深度透视...");
    console.log("[*] ----------------------------------------------------");

    const soName = "libjavacrypto.so";
    let targetFuncAddr = null;
    let mod = null;

    try {
        // 标准API获取模块对象，替代全局Module
        mod = Process.getModuleByName(soName);
        // 尝试两种标准JNI函数名
        targetFuncAddr = mod.findExportByName("Java_com_android_org_conscrypt_NativeCrypto_EVP_1DigestUpdateDirect");
        if (!targetFuncAddr || targetFuncAddr.isNull()) {
            targetFuncAddr = mod.findExportByName("Java_com_org_conscrypt_NativeCrypto_EVP_1DigestUpdateDirect");
        }
        // 兜底遍历本SO全部符号匹配关键字
        if (!targetFuncAddr || targetFuncAddr.isNull()) {
            const symbols = mod.enumerateExports();
            for (const sym of symbols) {
                if (sym.name.includes("EVP_DigestUpdateDirect")) {
                    targetFuncAddr = sym.address;
                    break;
                }
            }
        }
    } catch (err) {
        // 模块未加载会进入这里，稍后重试
        targetFuncAddr = null;
    }

    if (targetFuncAddr && !targetFuncAddr.isNull()) {
        console.log("[+] 成功锁死密码学跨界咽喉点地址: " + targetFuncAddr);

        Interceptor.attach(targetFuncAddr, {
            onEnter: function (args) {
                try {
                    // JNI标准参数布局
                    // args[0] = JNIEnv*
                    // args[1] = jclass
                    // args[2] = ctxObject
                    // args[3] = bufferObject direct buffer
                    // args[4] = length
                    const env = args[0];
                    const bufferObj = args[3];
                    const dataLen = args[4].toInt32();

                    if (bufferObj.isNull() || dataLen <= 0 || dataLen > 5000) return;

                    // 读取JNIEnv虚表，获取GetDirectBufferAddress
                    const envPtr = ptr(env).readPointer();
                    // AArch64 JNIEnv vtable 偏移 184 * 8 = 1472
                    const funcAddress = envPtr.add(1472).readPointer();
                    const nativeGetAddress = new NativeFunction(funcAddress, 'pointer', ['pointer', 'pointer']);
                    const realMemoryAddress = nativeGetAddress(env, bufferObj);

                    if (!realMemoryAddress.isNull()) {
                        const mem = Memory.readByteArray(realMemoryAddress, dataLen);
                        if (!mem) return;

                        const view = new Uint8Array(mem);
                        let ascii = "";
                        for (let j = 0; j < view.length; j++) {
                            const b = view[j];
                            ascii += (b >= 32 && b <= 126) ? String.fromCharCode(b) : ".";
                        }
                        const lowerAscii = ascii.toLowerCase();

                        // 特征匹配打印内存
                        if (
                            ascii.includes("176FF") ||
                            ascii.includes("DFG#") ||
                            lowerAscii.includes("samsung") ||
                            dataLen === 21 || dataLen === 32 || dataLen === 7
                        ) {
                            console.log(`\n================== [🔒 ⚙️ 跨界内存穿透成功] ==================`);
                            console.log(`投喂长度: ${dataLen} 字节`);
                            console.log(`文本明文预览: "${ascii}"`);
                            console.log(`\n[+] 真实物理内存 Hexdump 大图:`);
                            console.log(hexdump(mem, { header: true, ansi: true }));
                            console.log(`========================================================================\n`);
                        }
                    }
                } catch (err) {}
            }
        });
        console.log("[+] 跨界内存透视网已架设在 libjavacrypto.so 上，等待指纹流现形...");
    } else {
        console.log(`[-] ${soName} 未加载或未找到目标EVP_DigestUpdateDirect符号，5秒后重试`);
        setTimeout(runJniBufferExtractor, 5000);
    }
}

setImmediate(runJniBufferExtractor);
