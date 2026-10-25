Java.enumerateLoadedClasses({
    onMatch: function(className) {
        if (className.indexOf("com.alipay.mobile.nebulax.engine.api.network") !== -1) {
            console.log("[NETWORK] " + className);
        }
        // 也找找看有没有包含 "alipayrequest" 的
        if (className.toLowerCase().indexOf("alipayrequest") !== -1) {
            console.log("[REQUEST] " + className);
        }
        // 或者包含 "handler" 的回调
        if (className.indexOf("IEventHandler") !== -1 || className.indexOf("EventHandler") !== -1) {
            if (className.indexOf("com.alipay") !== -1 || className.indexOf("nebula") !== -1) {
                console.log("[HANDLER] " + className);
            }
        }
    },
    onComplete: function() {
        console.log("[*] Enumeration done.");
    }
});