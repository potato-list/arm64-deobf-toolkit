function hookSha256Method() {
    Java.perform(function() {
        try {
            var DClass = Java.use("ce9.k$d");
            
            // Hook d方法 - SHA256签名方法 (sig + str -> SHA256)
            DClass.d.overload('java.lang.String', 'java.lang.String').implementation = function(sig, str) {
                console.log("[*] 输入sig参数:", sig);
                
                var result = this.d(sig, str);
        
                
                return result;
            };
            
            console.log("[*] SHA256签名方法Hook完成");
            
        } catch (error) {
            console.log("[-] Hook SHA256签名方法失败:", error);
        }
    });
}

// 主函数
function main() {
    console.log("[*] 开始Hook快手SHA256签名方法...");
    
    hookSha256Method();
    
    console.log("[+] SHA256签名Hook设置完成！");
    
    // 检测应用包名
    Java.perform(function() {
        try {
            var currentApplication = Java.use("android.app.ActivityThread").currentApplication();
            var packageName = currentApplication.getApplicationContext().getPackageName();
            console.log("[*] 当前应用包名:", packageName);
        } catch (e) {
            console.log("[-] 获取包名失败:", e);
        }
    });
}

// 启动主函数
setTimeout(main, 1000);

// frida -Uf com.smile.gifmaker -l sig.js

