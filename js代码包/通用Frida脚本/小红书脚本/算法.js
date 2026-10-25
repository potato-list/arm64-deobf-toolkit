// 抖音X-Cylons最简捕获脚本（最终版：修复global未定义+增强稳定性）
const CONFIG = {
    SO_NAME: "libsscronet.so",
    SUB_37CE10_OFFSET: 0x37CE10
};

let SO_BASE = null;
let isHooked = false; // 防止重复Hook
let xcylonsHookInited = false; // 替换global变量，解决未定义问题

// 安全读取抖音字符串（增强容错）
function readXcylonsString(ptr) {
    try {
        if (ptr.isNull() || !ptr.readable) return null;
        
        // 兼容ARM64架构的内存读取
        const strPtr = ptr.readPointer();
        if (!strPtr || strPtr.equals(ptr)) return null; // 排除无效指针
        
        // 尝试多种长度读取
        const lenList = [64, 32, 16, 8];
        for (const len of lenList) {
            try {
                const str = strPtr.readUtf8String(len).replace(/\0/g, "").trim();
                if (str && str.length >= 8) return str; // 至少8位才是有效X-Cylons
            } catch (e) {
                continue;
            }
        }
        return null;
    } catch (e) {
        return null;
    }
}

// 获取SO基址（延迟重试，解决加载时序问题）
function getSoBase() {
    if (SO_BASE) return true;
    
    const modules = Process.enumerateModules();
    for (const m of modules) {
        if (m.name && m.name.includes(CONFIG.SO_NAME)) {
            SO_BASE = m.base;
            console.log(`✅ SO基址: 0x${SO_BASE.toString(16)}`);
            return true;
        }
    }
    
    // 延迟1秒重试（解决SO还没加载的问题）
    setTimeout(() => {
        if (!SO_BASE) getSoBase();
    }, 1000);
    return false;
}

// 核心Hook逻辑（只执行一次）
function hookXcylons() {
    if (isHooked || !SO_BASE) return;
    
    const sub37CE10 = SO_BASE.add(CONFIG.SUB_37CE10_OFFSET);
    Interceptor.attach(sub37CE10, {
        onEnter: function(args) {
            // 增加参数有效性检查
            
            const key = readXcylonsString(args[1]);
            const value = readXcylonsString(args[2]);
            
            // 宽松匹配（防止大小写/空格问题）
            if (key && key.includes("Cylons") && value) {
                console.log("\n====================================");
                console.log(`🎯 成功捕获X-Cylons！`);
                console.log(`键名: ${key}`);
                console.log(`值: ${value}`);
                console.log("====================================");
                
                // 打印调用栈（验证来源）
                console.log("📌 调用栈（来源验证）:");
                const stack = Thread.backtrace(this.context, Backtracer.ACCURATE)
                    .map(addr => `0x${addr.toString(16)}`);
                console.log(stack.slice(0, 3).join("\n"));
            }
        }
    });
    
    isHooked = true;
    console.log(`✅ 已Hook SUB_37CE10 (0x${sub37CE10.toString(16)})`);
    console.log(`💡 操作抖音触发API请求：`);
    console.log(`   1. 我 → 设置 → 反馈与帮助`);
    console.log(`   2. 点赞/评论至少3个视频`);
    console.log(`   3. 消息 → 评论 → 回复他人`);
}

// 主函数（确保只执行一次）
function main() {
    if (isHooked || xcylonsHookInited) return;
    
    console.log("🚀 X-Cylons捕获脚本启动（最终版）");
    xcylonsHookInited = true; // 标记已初始化
    
    if (getSoBase()) {
        hookXcylons();
    } else {
        // 等待SO加载完成后再Hook
        setTimeout(() => {
            if (SO_BASE) hookXcylons();
        }, 2000);
    }
}

// 启动脚本（避免重复执行）
setImmediate(main);