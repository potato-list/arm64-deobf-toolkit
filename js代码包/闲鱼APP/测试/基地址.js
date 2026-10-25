Java.perform(() => {
    const moduleName = "libsgmainso-6.7.251102.so";
    const funcOffset = 0x57EC4;

    let module = Process.findModuleByName(moduleName);
    if (!module) {
        console.log(`[*] Waiting for ${moduleName} to load...`);
        const interval = setInterval(() => {
            module = Process.findModuleByName(moduleName);
            if (module) {
                clearInterval(interval);
                hookFunction(module);
            }
        }, 200);
        return;
    } else {
        hookFunction(module);
    }

    function hookFunction(module) {
        const funcAddr = module.base.add(funcOffset);
        console.log(`[*] Hooking sub_57EC4 at ${funcAddr} (decryptor function)`);

        Interceptor.attach(funcAddr, {
            onEnter(args) {
                this.a2 = args[1].toInt32();      // output length
                this.a3 = args[2];                // input encrypted data
                this.a4 = args[3];                // key
                this.a5 = args[4].toUInt32();     // key length
                this.a6 = args[5].toInt32();      // xor byte

                // 可选：打印调用栈（帮助定位是谁在调用）
                console.log("Call stack:\n" + Thread.backtrace(this.context, Backtracer.ACCURATE)
                    .map(DebugSymbol.fromAddress).join('\n'));
            },

            onLeave(retval) {
                const a2 = this.a2;
                const resultPtr = retval;

                if (a2 <= 0 || resultPtr.isNull()) {
                    console.log("[-] Invalid result");
                    return;
                }

                let buffer, resultStr;
                try {
                    buffer = resultPtr.readByteArray(a2);
                    resultStr = resultPtr.readUtf8String();
                } catch (e) {
                    // Non-UTF8 or invalid memory
                    resultStr = "<non-utf8>";
                }

                // ==============================
                // 情况 1: 解密出的是 header 名（如 "x-mini-wua"）
                // ==============================
                if (resultStr === "x-mini-wua") {
                    console.log("\n" + "=".repeat(60));
                    console.log("[!] >>> DECRYPTED HEADER NAME: 'x-mini-wua' <<<");
                    console.log("=".repeat(60));

                    let a3Hex = "", a4Hex = "";
                    try {
                        const a3Buf = this.a3.readByteArray(a2);
                        a3Hex = hexdump(a3Buf, { header: false, length: a2 });
                    } catch (e) {}

                    try {
                        const a4Buf = this.a4.readByteArray(this.a5);
                        a4Hex = hexdump(a4Buf, { header: false, length: this.a5 });
                    } catch (e) {}

                    console.log(`  Output (name): "${resultStr}"`);
                    console.log(`  Input a3 (encrypted name, len=${a2}):`);
                    console.log(a3Hex || "    <invalid>");
                    console.log(`  Key a4 (len=${this.a5}):`);
                    console.log(a4Hex || "    <invalid>");
                    console.log(`  a5 (key len): ${this.a5}`);
                    console.log(`  a6 (xor byte): 0x${this.a6.toString(16).padStart(2, '0')} (${this.a6})`);
                    console.log("=".repeat(60) + "\n");
                }

                // ==============================
                // 情况 2: 可能是 WUA 值（或其他动态 token）
                // 判断标准：长度合理 + 看似 Base64
                // ==============================
                else if (
                    a2 >= 30 && a2 <= 200 &&
                    resultStr !== "<non-utf8>" &&
                    /^[A-Za-z0-9+/=]+$/.test(resultStr.trim())
                ) {
                    // 进一步排除纯数字或无效 Base64
                    const trimmed = resultStr.trim();
                    if (trimmed.length < 20) return;

                    console.log("\n" + "-".repeat(60));
                    console.log("[+] POSSIBLE WUA VALUE DETECTED!");
                    console.log("-".repeat(60));
                    console.log(`  Length: ${a2}`);
                    console.log(`  Value : ${trimmed}`);
                    console.log("-".repeat(60) + "\n");

                    // 可选：保存到全局变量或发送到本地服务器
                    // send({ type: 'wua_candidate', value: trimmed });
                }

                // ==============================
                // 其他情况：可选调试输出（建议注释掉，避免刷屏）
                // ==============================
                /*
                else {
                    console.log(`[Debug] Other output (len=${a2}): ${resultStr}`);
                }
                */
            }
        });
    }
});