const MODULE_NAME = "libsscronet.so";
const SUB_37CE10_OFFSET = 0x37CE10;

const TARGET_HEADERS = [
    "x-perseus", "x-medusa", "x-argus", 
    "x-helios", "x-ladon", "x-khronos", "x-gorgon"
];
function readStr(ptrAddr) {
    if (ptrAddr == null || ptrAddr.isNull()) return "";
    try {
        return ptrAddr.readCString() || "";
    } catch (e) {
        return "";
    }
}

function getKeyValue(objPtr) {
    if (objPtr.isNull()) return "";
    const offsets = [0, 8, 16, 24, 32];
    for (let off of offsets) {
        const strPtr = objPtr.add(off).readPointer();
        const str = readStr(strPtr);
        if (str.length > 0 && str.length < 1024) {
            return str;
        }
    }
    return readStr(objPtr);
}

function hookSub37CE10() {
    const module = Process.findModuleByName(MODULE_NAME);
    if (!module) {
        Process.enumerateModules().forEach(m => console.log(`  - ${m.name}`));
        return;
    }
    const moduleBase = module.base;
    const funcAddr = moduleBase.add(SUB_37CE10_OFFSET);

    if (funcAddr < moduleBase || funcAddr > moduleBase.add(module.size)) {
        return;
    }

    console.log(`[INFO] Hook启动：模块=${MODULE_NAME} 函数=${funcAddr}`);

    Interceptor.attach(funcAddr, {
        onEnter: function (args) {
            const keyObj = ptr(args[1]);
            const valObj = ptr(args[2]);

            this.key = getKeyValue(keyObj).toLowerCase();
            if (TARGET_HEADERS.includes(this.key)) {
                this.val = getKeyValue(valObj);
                
            }
        },
        onLeave: function (retval) {
            if (!TARGET_HEADERS.includes(this.key)) return;
            console.log(`Key: ${this.key}`);
            console.log(`Value: ${this.val || "空值"}`);
        }
    });
}


hookSub37CE10();
// frida -Uf com.ss.android.ugc.aweme  -l 完整了.js

