const SO_NAME = "libmetasec_ml.so";
const OFFSET = 0x358e14;

function setupHook() {
    let mod;
    try {
        mod = Module.getBaseAddress(SO_NAME);
    } catch(e) {
        mod = null;
    }

    if (!mod) {
        console.log(`[*] ${SO_NAME}尚未加载，500ms后重试...`);
        setTimeout(setupHook, 500);
        return;
    }
    const targetPtr = mod.add(OFFSET);
    console.log(`[+] SO基址: ${mod} | Hook目标: ${targetPtr}`);

    try {
        Interceptor.attach(targetPtr, {
            onEnter(args) {
                // console.log("arg0:", args[0], "arg1:", args[1]);
            },
            onLeave(retval) {
                if(retval.isNull()) return;
                try {
                    let str = null;
                    try {
                        str = retval.readCString();
                    } catch(e) {}

                    if(str && str.length === 48) {
                        console.log("\n[✅] X‑Gorgon =", str);
                        console.log("前缀8位:", str.slice(0,8));
                        return;
                    }
                    const buf = retval.readByteArray(128);
                    if(buf) {
                        console.log("\n[📦] Raw dump:\n" + hexdump(buf, {length:128}));
                    }
                } catch (e) {
                    console.log("[!] onLeave err:", e.message);
                }
            }
        });
        console.log("[+] Hook挂载成功，请操作APP触发网络请求");
    } catch(err) {
        console.log("[!] attach失败：", err.message);
    }
}

setTimeout(setupHook, 500);
console.log("[*] Frida脚本已加载，等待libmetasec_ml.so");
