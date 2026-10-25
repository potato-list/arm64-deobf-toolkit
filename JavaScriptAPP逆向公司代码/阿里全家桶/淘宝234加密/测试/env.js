window = globalThis;
function proxy(obj, name) {
    const console_log = console.log;
    const filteredProps = ['Math', 'isNaN', 'encodeURI', 'Uint8Array'];
    const longValueProps = ['navigator', 'location', 'performance', 'childNodes', 'top', 'self', 'document', 'pqs666'];

    // 用于检测循环调用的 WeakSet
    const processing = new WeakSet();

    return new Proxy(obj, {
        get(target, p, receiver) {
            // 过滤内置属性和 Symbol 属性
            if (filteredProps.includes(p) || String(p).startsWith('Symbol(Symbol.')) {
                return Reflect.get(target, p, receiver);
            }

            const val = Reflect.get(target, p, receiver);

            // 避免在日志记录时触发更多代理
            const logValue = longValueProps.includes(p) ? `${p}值过长省略....` : val;
            console_log(`【取值为】: ${name}.${p} =>`, logValue);

            // 对函数进行二次代理，捕获调用过程中的异常
            if (typeof val === 'function') {
                return new Proxy(val, {
                    apply(funcTarget, thisArg, args) {
                        try {
                            console_log(`调用函数: ${name}.${p}(${args.map(a => {
                                try {
                                    return JSON.stringify(a);
                                } catch (e) {
                                    return String(a);
                                }
                            }).join(', ')})`);

                            const result = Reflect.apply(funcTarget, thisArg, args);
                            console_log(`函数返回: ${name}.${p} =>`, result);
                            return result;
                        } catch (e) {
                            console_log(`函数异常: ${name}.${p} =>`, e);
                            throw e; // 重新抛出异常，保持原有行为
                        }
                    },
                    construct(funcTarget, args, newTarget) {
                        // 检测循环调用
                        if (processing.has(funcTarget)) {
                            console_log(`检测到循环构造: new ${name}.${p} 已在处理中`);
                            return Reflect.construct(funcTarget, args, newTarget);
                        }

                        processing.add(funcTarget);

                        try {
                            console_log(`构造函数: new ${name}.${p}(${args.map(a => {
                                try {
                                    return JSON.stringify(a);
                                } catch (e) {
                                    return String(a);
                                }
                            }).join(', ')})`);

                            const instance = Reflect.construct(funcTarget, args, newTarget);
                            console_log(`构造成功: new ${name}.${p} =>`, instance);
                            return instance;
                        } catch (e) {
                            console_log(`构造异常: new ${name}.${p} =>`, e);
                            throw e;
                        } finally {
                            processing.delete(funcTarget);
                        }
                    }
                });
            }

            return val;
        },

        set(target, p, value, receiver) {
            const oldValue = Reflect.get(target, p, receiver);
            console_log(`设置值: ${name}.${p} ${oldValue} => ${value}`);
            return Reflect.set(target, p, value, receiver);
        },

        has(target, key) {
            console_log(`in => ${key} in ${name}`);
            return key in target;
        },

        deleteProperty(target, prop) {
            console_log(`delete => ${name}.${prop}`);
            return Reflect.deleteProperty(target, prop);
        }
    });
}
navigator = {
    webdriver: false,
    maxTouchPoints:0,
    userAgent: 'Mozilla/5.0 (Linux; Android 6.0; Nexus 5 Build/MRA58N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Mobile Safari/537.36 Edg/132.0.0.0',
    platform: 'Win32',
    plugins: [],
    hardwareConcurrency: 16,
    cookieEnabled: true,
    appCodeName: 'Mozilla',
    languages: [
    "zh-CN",
    "en",
    "en-GB",
    "en-US"
],
    connection: proxy({
        downlink: 10,
        effectiveType: "4g",
        onchange: null,
        rtt: 250,
        saveData: false,
        type:proxy({}, 'navigator.connection.type')
    }, 'navigator.connection'),
    language: 'zh-CN',
    storage: proxy({}, 'navigator.storage'),
    appVersion:'5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36 Edg/138.0.0.0',
    getBattery:function (ele) {
        console.log('navigator.getBattery',ele)
    }
}
history = {}
document = {
    getElementsByTagName:function (ele) {
        console.log('document.getElementsByTagName',ele)
        if (ele === 'HEAD'){
            return proxy({
                0:proxy({
                    appendChild:function () {}
                }, 'document.getElementsByTagName.HEAD.0')
            }, 'document.getElementsByTagName.HEAD')
        }
        if (ele === 'div'){
            return proxy({
                length:29
            }, 'document.getElementsByTagName.div')
        }
        if (ele === 'body'){
            return proxy({
                0:proxy({
                    appendChild:function (){},
                    removeChild:function (){}
                }, 'document.getElementsByTagName.body.0')
            }, 'document.getElementsByTagName.body')
        }
    },
    createElement:function (ele){
        console.log('document.createElement',ele)
        if (ele === 'style'){
            return proxy({}, 'document.createElement.style')
        }
        if (ele === 'SCRIPT'){
            return proxy({}, 'document.createElement.SCRIPT')
        }
        if (ele === 'audio'){
            return proxy({
                canPlayType:function () {}
            }, 'document.createElement.audio')
        }
        if (ele === 'canvas'){
            return proxy({
                getContext:function (ele) {
                    console.log('document.createElement.canvas.getContext',ele)
                    if (ele === '2d'){
                        return proxy({
                            fillRect:function () {},
                            getImageData:function (ele){
                                console.log('document.createElement.canvas.getContext.2d.getImageData',ele)
                            },
                            clearRect:function (ele){
                                console.log('document.createElement.canvas.getContext.2d.clearRect',ele)
                                if (ele === '0'){
                                    return proxy({}, 'document.createElement.canvas.getContext.2d.clearRect.0')
                                }
                            },
                            font:'10px sans-serif',
                            fillText:function () {},
                            textBaseline:'alphabetic'
                        }, 'document.createElement.canvas.getContext.2d')
                    }
                    if (ele === 'experimental-webgl'){
                        return proxy({}, 'document.createElement.canvas.getContext.experimental-webgl')
                    }
                    if (ele === 'webgl'){
                        return proxy({
                            getExtension:function (ele) {
                                if (ele === 'WEBGL_debug_renderer_info'){
                                    return proxy({}, 'document.createElement.canvas.getContext.webgl.getExtension.WEBGL_debug_renderer_info')
                                }
                            },
                        }, 'document.createElement.canvas.getContext.webgl')
                    }
                },
                toDataURL:function (ele) {
                    return ele
                },
                getAttributeNames:function (ele) {
                    console.log('document.createElement.canvas.getAttributeNames',ele)
                },
                style:proxy({}, 'document.createElement.canvas.style'),
                width:300,
                height:150
            }, 'document.createElement.canvas')
        }
        if (ele === 'div'){
            return proxy({
                childNodes:proxy({}, 'document.createElement.div.childNodes')
            }, 'document.createElement.div')
        }
        if (ele === 'span'){
            return proxy({
                style:proxy({}, 'document.createElement.span.style'),
                offsetWidth:0,
                offsetHeight:0
            }, 'document.createElement.span')
        }
    },
    documentElement: proxy({
    clientWidth: 420,
    clientHeight: 320,
    style:proxy({
        contentVisibility:proxy({}, 'style.contentVisibility')
    }, 'style'),
    clearStale:proxy({}, 'document.documentElement.clearStale')
}, 'document.documentElement'),
    body: proxy({
    clientWidth: 420,
    clientHeight: 320,
    clearStale:proxy({}, 'document.body.clearStale')
}, 'document.body'),
    referrer:'https://login.taobao.com/havanaone/login/login.htm?bizName=taobao&spm=a21bo.jianhua/a.action.dlogin.5af92a89fF0NwU&f=top&redirectURL=http%3A%2F%2Fwww.taobao.com%2F',
    querySelector:function (ele) {
        console.log('document.querySelector',ele)
    },
    head:proxy({
        appendChild:function () {}
    }, 'document.head'),
    cookie:'t=323fd262ffec91012b3ba92e5e05d584; _tb_token_=34e5ee733b887; thw=cn; arms_uid=b71585b6-f0e3-49e4-9eb9-f3b582e69fea; mt=ci=0_0; aui=4189137745; tracknick=; cna=Z+xTIRpK2mACAXkjZGV1w0s0; xlly_s=1; mtop_partitioned_detect=1; _m_h5_tk=fe8dd97813fb3a2d170c7b4ea2e084c8_1758543396314; _m_h5_tk_enc=1027d47689db3c6c80da643209cbb4a1; sca=3bb0fa15; 3PcFlag=1758534758711; isg=BP__hzB6q-dAU6_t-6Djt6AzjtOJ5FOGMoc39JHM2a71oBsimbdG1u3y5nBe-Cv-; tfstk=gI4ZdVwnDNQa7S9C5J32TxGR9x0tFqWWQrMjiSVm1ADM5F90Y7eqCsIt5kk4KJkg3SCtix203xZ1AaNT6q3cFq75P5L84FTzQhDiKscjZEfIjTCbJ_0cFT_WABmOCq2j9CJitHc-KfcDoFfE-bhjnqmmsWfEij9MmF20t6kKMxvinhYHxfhwSq00nWfEMvDmoc20t6lxKxc0xr4w8AoGTVAtUuTCn0Dusv8DzQhZj5Q-QEY08fPEE5xJoE4E_czh9iTyocZ0w0U_ZZ8K57rn-jzAZnkq4o4s-PXhrDn0-Jc3CstxToP0yV3yiNVE7Aou-cQVG8VUiuiUR_b-7VDgcVFXaONU7RNT8SODxVu_Y0zZrapihkNzujzAHwyzi7EmYrJN4j9xtYkUklJD0ccKTY1FTsm0ssPs2CywDnnh9Xk5a_-vDccKTY1FTnKxxJhEF_5P.',
    hidden:false,
    visibilityState:'visible',
    currentScript:null,
    hasFocus:function (ele) {
        console.log('document.hasFocus',ele)
    },
    wasDiscarded:false,
    createEvent:function (ele) {
        console.log('document.createEvent',ele)
    },
    addEventListener:function (key, namekey) {
    }
}
location = {
    host: 'h5api.m.taobao.com',
    protocol: 'https:',
    hostname:'login.taobao.com',
    href: 'https://h5api.m.taobao.com//h5/mtop.taobao.rate.detaillist.get/6.0/_____tmd_____/punish?x5secdata=xg999d84b1b535fb1ebcce4c5cc248579e7014b4078ad416bcc21751270383a-717315356a1703520446abbzc3ak4189137745kcapslidev20__bx__h5api.m.taobao.com:443/h5/mtop.taobao.rate.detaillist.get/6.0&x5step=2&action=captchacapslidev2&pureCaptcha='

}
screen = {
    height: 1080,
    width: 1920,
    availWidth: 1920,
    availHeight: 1040,
    colorDepth: 24,
    pixelDepth: 24
}
localStorage = {
    getItem: function (key) {
        console.log('localStorage.getItem', key)
        if (key === 'fycf'){
            return '1migZuBtKgSVUDIuNuMhoSTMIqetYk8qX4+nF5arIL4heAbGD0179vsU5JkFOOu6/4iuPX+V2Sw20H/r3cDRuuFpzqLGyP8rq8hSKRypn761pyEP12vzXi2JiTa8DsxMQmOAkyCzo6uelh3FsIBOdlsAVOazrxbgnQyIKVFAMst83uVLTOVwSDnDF1P+svIfHAlSU5eU407sAEP5bslcWMbUiEJNQcHV4/CUStY+mlEi4Cw/iHBo0u6j6gnS6hvWf9UToM1k2W7glQ0eIcgDgOk0nkmNQi1wepwjI1GXx4+zhaR9kFDt0BnhYotEJHnbeXE2lU2DF+R0aSZ7k+QKlgA+8hD0PBXOLZqxYAT6NNs='
        }
        if (key === 'fybd'){
            return null
        }

        if (key === 'lswucn'){
            return 'T2gA4aL9gBYxUJVXpy2502ZFIC4EJdpXWLMi3V1dYdqG4_5-G1cX0-8J6tktbXmj82g=@@1751253838'
        }
    },
    setItem: function (ele) {
        console.log('localStorage.setItem', ele)
    },
}
window.postMessage = function () {}
window.chrome = {
    "app": {
        "isInstalled": false,
        "InstallState": {
            "DISABLED": "disabled",
            "INSTALLED": "installed",
            "NOT_INSTALLED": "not_installed"
        },
        "RunningState": {
            "CANNOT_RUN": "cannot_run",
            "READY_TO_RUN": "ready_to_run",
            "RUNNING": "running"
        }
    }
}
window.WindVane = {
    "version": "3.0.6",
    "isAvailable": false,
    "isNewBridgeAvailable": false
}
window.screenX = 0
window.screenY = 0
window.length = 0
window.screenTop = 0
window.screenLeft = 0
window.devicePixelRatio = 1.25
window.self = window
window.innerWidth = 420
window.outerWidth = 1920
window.origin = 'https://login.taobao.com'
window.AWSCInner = proxy({
    register:function(ele){
        console.log('window.AWSCInner.register', ele)
    }
}, 'window.AWSCInner')
window.outerHeight = 1040
window.matchMedia = function (ele) {
    if (ele === '(display-mode: fullscreen)'){
        return {
            matches: false
        }
    }
    if (ele === '(display-mode: minimal-ui)'){
        return {
            matches: false
        }
    }
    if (ele === '(display-mode: standalone)'){
        return {
            matches: false
        }
    }
    if (ele === "(display-mode: browser)"){
        return {
            matches: true
        }
    }
}
window.innerHeight = 320
window.Bluetooth = function Bluetooth() {}
window.BluetoothDevice = function BluetoothDevice() {
}
window.BluetoothUUID = function BluetoothUUID() {
}
window.Document = function () {
}
window.PerformanceEntry = function PerformanceEntry() {
}
window.PerformanceNavigation = function PerformanceNavigation() {
}
window.PerformanceTiming = function PerformanceTiming() {
}
window.alert = function alert() {
}
window.MouseEvent = function MouseEvent() {
}
window.TouchEvent = function TouchEvent() {
}
window.BlobEvent = function BlobEvent() {
}
Navigator = function Navigator() {
}
window.Screen = function () {}
window.addEventListener = function addEventListener() {
}
window.removeEventListener = function removeEventListener() {
}
window.Element = function Element() {
}
window.DOMTokenList = function DOMTokenList() {
}
HTMLDocument = function HTMLDocument() {
}
window.HTMLMediaElement = function HTMLMediaElement() {
}
window.OfflineAudioContext = function OfflineAudioContext() {
}
PointerEvent = function PointerEvent() {
}
getComputedStyle = function getComputedStyle() {
}
webkitRTCPeerConnection = function webkitRTCPeerConnection() {
}
WebGLRenderingContext = function WebGLRenderingContext() {
}
DeviceMotionEvent = function DeviceMotionEvent() {
}
window.Image = function(ele){
    console.log('window.Image',ele)
}
window.hasOwnProperty = function (ele) {
    console.log('window.hasOwnProperty',ele)
    if (ele === 'Reflect'){
        return true
    }
    if (ele === 'isSecureContext'){
        return true
    }
    if (ele === 'origin'){
        return true
    }
    if (ele === 'showModalDialog'){
        return false
    }
    if (ele === 'Touch'){
        return true
    }
    if (ele === 'Proxy'){
        return true
    }
    if (ele === 'BudgetService'){
        return false
    }
    if (ele === 'getMatchedCSSRules'){
        return false
    }
    if (ele === 'PerformanceServerTiming'){
        return true
    }
    if (ele === 'BigInt'){
        return true
    }
    if (ele === 'OffscreenCanvas'){
        return true
    }
    if (ele === 'globalThis'){
        return true
    }
    if (ele === 'FormDataEvent'){
        return true
    }



}
window.onload = function (){}
window.asdqwerty = proxy({}, 'window.asdqwerty')
window.onerror = null
window.mbSendToNative = proxy({}, 'window.mbSendToNative')

window.__fyModule = proxy({}, 'window.__fyModule')
window = proxy(window, "window");
document = proxy(document, "document")
navigator = proxy(navigator, "navigator")
location = proxy(location, "location")
history = proxy(history, "history")
screen = proxy(screen, "screen")
localStorage = proxy(localStorage, "localStorage")




