const soName = "libsscronet.so";

function hookSSLPinning() {d
    const module = Process.findModuleByName(soName);
    const base = module.base;
    // 核心：证书指纹比对函数，强制返回 1 = 校验成功
    const addr = base.add(0x417040);
    Interceptor.attach(addr, {
        onLeave: function (retval) {
            retval.replace(1);
        }
    });

    console.log("[✅] 核心 SSL Pinning 已绕过");
}

setTimeout(hookSSLPinning, 5000);


// # git add 上传日志.js
// # git commit -m "add 上传日志.js again"
// # git push --set-upstream origin main -f
