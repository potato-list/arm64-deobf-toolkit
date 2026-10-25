const so = Process.findModuleByName("libsgmainso-6.8.260403.so");
const qword_61C420 = so.base.add(0x159180);

console.log("[+] 监控 metasec 函数指针：", qword_61C420);

setInterval(() => {
    try {
        const func = qword_61C420.readPointer();
        if (func.isNull()) return;

        const mod = Process.findModuleByAddress(func);
        if (!mod) return;

        console.log("\n[✅ 找到 metasec 加密函数]");
        console.log("SO:", mod.name);
        console.log("基址:", mod.base);
        console.log("函数地址:", func);
        console.log("偏移:", "0x" + func.sub(mod.base).toString(16));  // <-- 你要的偏移！
    } catch {}
}, 2000);

// frida -Uf com.taobao.taobao -l 上一层调用堆栈.js
// frida -Un 淘宝 -l 上一层调用堆栈.js








