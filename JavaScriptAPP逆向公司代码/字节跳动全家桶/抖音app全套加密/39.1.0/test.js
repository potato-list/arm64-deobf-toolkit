function hook_ssl_verify_safe() {
  var moduleName = "libttboringssl.so";
  var targetSymbol = "SSL_set_verify";
  var hasHooked = false;

  console.log("[*] 正在启动主循环，监控内存中 " + moduleName + " 的加载状态...");

  // 使用周期性定时器检查 so 是否进入内存
  var timer = setInterval(function () {
      var module = Process.findModuleByName(moduleName);
      if (module) {
          // 模块已经存在于内存，立即清除定时器防止重复检测
          clearInterval(timer);
          
          if (!hasHooked) {
              console.log("[+] 检测到 " + moduleName + " 成功载入内存！基址为: " + module.base);
              
              // 通过模块自身的枚举 API 寻找导出符号，不使用全局 Module 对象
              var exports = module.enumerateExports();
              var targetAddress = null;

              for (var i = 0; i < exports.length; i++) {
                  if (exports[i].name === targetSymbol) {
                      targetAddress = exports[i].address;
                      break;
                  }
              }

              if (targetAddress) {
                  console.log("[+] 成功在模块内部定位符号: " + targetSymbol + " @ " + targetAddress);
                  
                  Interceptor.attach(targetAddress, {
                      onEnter: function (args) {
                          console.log("[*] SSL_set_verify 被成功拦截！原始 mode: " + args[1]);
                          // 强制修改校验模式为 0 (SSL_VERIFY_NONE)
                          args[1] = ptr(0);
                          console.log("[+] 已将其修改为 0 (不验证对端证书)");
                      }
                  });
                  hasHooked = true;
                  console.log("[+] 证书校验强制跳过功能已成功激活！");
              } else {
                  console.log("[-] 错误：在此版本的 " + moduleName + " 中未能通过自枚举找到导出符号: " + targetSymbol);
              }
          }
      }
  }, 200); // 每 200 毫秒轮询一次内存模块空间
}

// 避开所有的立即加载机制，等 Frida 的核心底层机制（如 Process、Interceptor）完全就绪后再执行
setTimeout(function() {
  try {
      hook_ssl_verify_safe();
  } catch (e) {
      console.log("[-] 脚本运行中捕获到意外异常: " + e.message);
  }
}, 1500); // 预留 1.5 秒给 Frida 基础运行时环境和系统 linker 完成握手



