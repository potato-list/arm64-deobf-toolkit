Java.perform(function () {
    // 1. 修正目标类的全路径，这里以 SDKUtils 为例（如果是别的开关类，请替换为实际类名）
    var targetClassName = 'mtopsdk.mtop.global.SDKUtils';

    var targetMethods = [
        'checkLoginStatus',
        'dynamicInjectMtopInstance',
        'fetchRemoteMtopInstance',
        'getEnableChannelLazy',
        'getEnableFullTraceId',
        'getProcessBgMethodNew',
        'isAddRefererField',
        'isBizErrorCodeMappingOpen',
        'isCallbackThreadOptEnable',
        'isCancelDefaultConnTimeout',
        'isCommitStatAsyncEnable',
        'isEnableJsBridgeTimeout',
        'isEnableLongParamOptimize',
        'isEnablePrefetchIgnore',
        'isFastJson1Enable',
        'isFastJson2Enable',
        'isGlobalSpdySslSwitchOpen',
        'isGlobalSpdySwitchOpen',
        'isGlobalUnitSwitchOpen',
        'isLongCookieSlimEnable',
        'isLongHeadSlimEnable',
        'isLowBuyerMockEnable',
        'isMtopsdkPropertySwitchOpen',
        'isOptH5LoginTimeout',
        'isOptStreamParse',
        'isOptThreadAliveTime',
        'isPrefetchFalcoEnable',
        'isPrefetchLocalModeEnable',
        'isRspProcessOptEnable',
        'isSsrExposeRedirectEnable',
        'isSsrSupportZstd',
        'isStreamBodyTimeoutOptEnable',
        'isStreamCallbackOptEnable',
        'isStreamJsonEnable',
        'isStreamJsonParseObjectEnable',
        'isThreadPriorityOptEnable',
        'isUnitCalibrationEnable',
        'isUnitProtectEnable',
        'isWidgetUseLocalData',
        'isXStateOpt',
        'removePreLimitOfLogin',
        'isAsyncThreadCallbackApiEnable',
        'removeCacheBlock'
    ];

    // 执行 Hook 的核心函数
    function doHook(classLoader) {
        try {
            // 使用正确的 ClassLoader 获取目标类
            var SwitchConfig = classLoader.use(targetClassName);
            console.log(`[+] 成功找到目标类: ${targetClassName}，开始注入 Hook...`);

            targetMethods.forEach(function (methodName) {
                try {
                    // 无参数重载
                    SwitchConfig[methodName].overload().implementation = function () {
                        var originalResult = this[methodName]();
                        console.log(`[SwitchConfig] ${methodName}() - 原返回值: ${originalResult}, 改为: false`);
                        return false; // 注意：通常关闭开关应该返回 false
                    };
                } catch (e) {
                    try {
                        // String 参数重载
                        SwitchConfig[methodName].overload('java.lang.String').implementation = function (param) {
                            var originalResult = this[methodName](param);
                            console.log(`[SwitchConfig] ${methodName}(${param}) - 原返回值: ${originalResult}, 改为: false`);
                            return false;
                        };
                    } catch (e2) {
                        try {
                            // Context, String 参数重载
                            SwitchConfig[methodName].overload('android.content.Context', 'java.lang.String').implementation = function (context, param) {
                                var originalResult = this[methodName](context, param);
                                console.log(`[SwitchConfig] ${methodName}(Context, ${param}) - 原返回值: ${originalResult}, 改为: false`);
                                return false;
                            };
                        } catch (e3) {
                            // 别处抛出异常说明此方法不在当前类中，或者签名不对，静默跳过
                        }
                    }
                }
            });
            return true;
        } catch (e) {
            // 当前 ClassLoader 找不到该类，继续尝试下一个
            return false;
        }
    }

    // 动态寻找正确的类加载器
    var hooked = false;
    Java.enumerateClassLoaders({
        onMatch: function (loader) {
            if (!hooked) {
                if (doHook(loader)) {
                    hooked = true; // 成功 Hook 后停止后续尝试
                }
            }
        },
        onComplete: function () {
            if (!hooked) {
                console.log("[!] 警告: 遍历完所有 ClassLoader 仍未找到类 " + targetClassName);
                console.log("[!] 请确认此方法所在的【具体类名】是否填写正确（不能只写到包名）。");
            }
        }
    });
});