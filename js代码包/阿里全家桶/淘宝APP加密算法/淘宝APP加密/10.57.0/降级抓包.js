Java.perform(function () {
    var SwitchConfig = Java.use('mtopsdk.mtop.global.SwitchConfig');
    
    var targetMethods = [
        // 基础配置开关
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
        'isGlobalSpdySwitchOpen', // 你重点提到的方法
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
        // API 特定开关
        'isAsyncThreadCallbackApiEnable'
    ];

    targetMethods.forEach(function (methodName) {
        try {
            // 先尝试无参数的方法
            SwitchConfig[methodName].overload().implementation = function () {
                // 可选：打印原有返回值（调试用）
                var originalResult = this[methodName]();
                console.log(`[SwitchConfig] ${methodName} - 原返回值: ${originalResult}, 新返回值: false`);
                return false;
            };
        } catch (e) {
            try {
                SwitchConfig[methodName].overload('java.lang.String').implementation = function (param) {
                    var originalResult = this[methodName](param);
                    console.log(`[SwitchConfig] ${methodName}(${param}) - 原返回值: ${originalResult}, 新返回值: false`);
                    return false;
                };
            } catch (e2) {
                try {
                    SwitchConfig[methodName].overload('android.content.Context', 'java.lang.String').implementation = function (context, param) {
                        var originalResult = this[methodName](context, param);
                        console.log(`[SwitchConfig] ${methodName}(${param}) - 原返回值: ${originalResult}, 新返回值: false`);
                        return false;
                    };
                } catch (e3) {
                    console.log(`[SwitchConfig] 跳过不支持的方法: ${methodName} (原因: ${e3.message})`);
                }
            }
        }
    });

    console.log('[SwitchConfig] 所有目标开关方法已Hook，返回值强制改为 false');
});


// frida -Uf com.taobao.taobao -l 降级抓包.js
