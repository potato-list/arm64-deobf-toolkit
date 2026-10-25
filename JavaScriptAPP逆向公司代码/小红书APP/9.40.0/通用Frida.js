const SO_NAME = "libxyass.so";
const SUB_28820_OFF = 0x2879C;
const HOOK_DELAY_MS = 3000; // so 加载后再等一会，避免启动期 hook 崩溃

function waitModule(name, timeoutMs) {
    return new Promise((resolve, reject) => {
        const t0 = Date.now();
        const timer = setInterval(() => {
            const m = Process.findModuleByName(name);
            if (m) {
                clearInterval(timer);
                resolve(m);
                return;
            }
            if (Date.now() - t0 > timeoutMs) {
                clearInterval(timer);
                reject(new Error("timeout waiting " + name));
            }
        }, 200);
    });
}

function thumbAddr(base, offset) {
    return base.add(offset).or(1);
}

function readStdString(ptr) {
    if (!ptr || ptr.isNull()) return null;
    try {
        const tag = ptr.readU8();
        if (tag & 1) {
            const len = ptr.add(4).readU32();
            if (len > 0x100000) return null;
            const dataPtr = ptr.add(8).readPointer();
            if (dataPtr.isNull() || len === 0) return "";
            return dataPtr.readUtf8String(len);
        }
        const len = tag >>> 1;
        if (len > 23) return null;
        if (len === 0) return "";
        return ptr.add(1).readUtf8String(len);
    } catch (e) {
        return null;
    }
}

function hookSub28820(base) {
    const addr = thumbAddr(base, SUB_28820_OFF);
    // console.log(addr.toString())
    // console.log(SUB_28820_OFF.toString())
    // console.log("[*] Hook sub_28820 @", addr, "(off 0x" + SUB_28820_OFF.toString(16) + ", Thumb|1)");
    // console.log("[*] Hook sub_28820 @", addr, "(off 0x" + SUB_28820_OFF.toString.length + ", Thumb|1)");
    Interceptor.attach(addr, {
        onEnter(args) {
            this.outStr = args[0];
            // console.log(readStdString(this.outStr))
            this.src = args[6];
            this.n = args[7].toUInt32();
            // 先只记指针，重活放到 onLeave，减少 onEnter 里崩溃概率
        },
        onLeave() {
            try {
                const out = readStdString(this.outStr);
                console.log("输出sheid",out)
                console.log("输出sheid",out.length)
                if (out !== null && out.length > 0) {
                    // console.log("\n[sub_28820] out(len=" + out.length + "):", out.slice(0, 220));
                }
                const n = this.n;
                if (!this.src.isNull() && n > 0 && n < 4096) {
                    // console.log("[sub_28820] src(" + n + "):\n" + hexdump(this.src, { length: Math.min(n, 64) }));
                }
            } catch (e) {
                // console.log("[sub_28820] onLeave err:", e);
            }
        }
    });
}

async function main() {
    const mod = await waitModule(SO_NAME, 30000);
    console.log("[+] " + SO_NAME + " base=" + mod.base);
    console.log("[*] 等待 " + HOOK_DELAY_MS + "ms 后再注入（避开启动早期）...");
    await new Promise(r => setTimeout(r, HOOK_DELAY_MS));
    hookSub28820(mod.base);
    console.log("[*] hooks ready，请操作 App 触发网络请求");
}

setImmediate(main);


// frida -Uf com.xingin.xhs -l 完整加密.js
