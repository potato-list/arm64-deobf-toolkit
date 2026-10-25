delete __dirname
delete __filename
window = globalThis;
delete global
delete Buffer
delete process

function proxy(obj, name) {
    var console_log = console.log
    return new Proxy(obj, {
        get(target, p, receiver) {
            // 过滤没用的信息，不进行打印
            if (p === "Math" || p === "isNaN" || p === "encodeURI" || p === "Uint8Array" || p.toString().indexOf("Symbol(Symbol.") != -1) {
                let val = Reflect.get(...arguments);
                return val
            } else {
                let val = Reflect.get(...arguments);
                list_evn = ['navigator', 'location', 'performance', 'childNodes', 'top', 'self', 'document', 'pqs666']  // 可以过滤比较长的值，手动添加方法名

                // 检测属性原型链
                let prototypeChain = [];
                let currentObj = target;
                while (currentObj !== null) {
                    if (currentObj.hasOwnProperty(p)) {
                        prototypeChain.push(currentObj.constructor.name);
                    }
                    currentObj = Object.getPrototypeOf(currentObj);
                }

                let prototypeInfo = prototypeChain.length > 0
                    ? `(原型: ${prototypeChain.join(' -> ')})`
                    : '';

                // 修改了这一行的字符串拼接方式
                console_log(`【取值为】: ${name}.${p} ${prototypeInfo} =>`, list_evn.includes(p) ? p + '值过长省略....' : val);
                return val
            }
        },
        set(target, p, value, receiver) {
            // 修改了这一行的字符串拼接方式
            console_log(`设置值: ${name}.${p} ${Reflect.get(target, p)} => ${value}`);
            return Reflect.set(...arguments)
        },
        has(target, key) {
            console_log(`in => ${key} in ${target}`)
            return key in target
        },
        deleteProperty: function (target, prop) {
            console.log("delete => " + prop);
            // 修复：返回Reflect.deleteProperty的结果
            return Reflect.deleteProperty(target, prop);
        },
    })
}
Window = function (){};
window.__proto__ = Window.prototype;
window.Window = Window;
self = window;
Element = function (){}
function HTMLAllCollection() {}
window.HTMLAllCollection = HTMLAllCollection
// _all = []
// _all.__proto__ = HTMLAllCollection.prototype
HTMLDocument = function(){}
document={
    all:proxy({}, 'document.all'),
    createEvent:function(ele){
        console.log('document.createEvent:::',ele)
    },
    createElement:function(ele){
        console.log('document.createElement:::',ele)
    },
    addEventListener:function(ele){
        // console.log('document.addEventListener:::',ele)
    },
    documentElement:{},
    body:proxy({
        scrollTop:0
    }, 'document.body'),
    cookie:'api_uid=CiQjLmgXCrFjGACEFNPyAg==; _nano_fp=XpmYn5XYX0dqX5XYXT_QvFkWneC_sBDI_O835Q5i; webp=1; jrpl=GXhk8IHTyvf3of98mqOJgq62a42u4pjw; njrpl=GXhk8IHTyvf3of98mqOJgq62a42u4pjw; dilx=cwc3I5VtNMbDnP1fg3hVd; pdd_user_id=3805568010595; pdd_user_uin=7RKQNUNCL5ECRNYXAWLYRJOZBQ_GEXDA; pdd_vds=gajDSsKbgnSmWDHlgNjnMuXNpujwJLkBgDWwVeSGglKxVukbjxpsHnznkmzL',
    referrer:'https://pifa.pinduoduo.com/search?word=iphone17pro&sn=64658.3322547&met=shade&refer_page_id=64658_1758030581395_21dd00bf0',
    visibilityState:'visible',
    getElementById:function (ele) {
        console.log('document.getElementById',ele)
    }
}
document.__proto__ = HTMLDocument.prototype;
Navigator = function() {}
navigator = {
    appCodeName: "Mozilla",
    appName: "Netscape",
    appVersion: "5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36 Edg/133.0.0.0",
    userAgent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36 Edg/133.0.0.0",
    webdriver:false,
    languages:['zh-CN', 'en', 'en-GB', 'en-US'],
    plugins:{
    "0": {
        "0": {},
        "1": {}
    },
    "1": {
        "0": {},
        "1": {}
    },
    "2": {
        "0": {},
        "1": {}
    },
    "3": {
        "0": {},
        "1": {}
    },
    "4": {
        "0": {},
        "1": {}
    }
}



}
navigator.__proto__ = Navigator.prototype
Location = function (){}
location = {
    href:'https://mobile.pinduoduo.com/',
    port:'',
    getItem:function (ele) {
        console.log('getItem',ele)
    }
}
location.__proto__=Location.prototype
Storage = function () {}
localStorage = {
    getItem:function (ele) {
        console.log('localStorage.getItem',ele)
        if (ele === '_nano_fp'){
            return 'XpmynqUJnqUyn0Tqno_1GQt9clux7k8XhNuCP2Hl'
        }
    },
    setItem:function (ele) {
        console.log('localStorage.setItem',ele)
    }
}
localStorage.__proto__ =Storage.prototype
Screen = function(){}
screen={
    availWidth: 1536,
    availHeight:824,
    width:1536,
    height: 864
}
screen.__proto__ =Screen.prototype
history={
    back:function(e){
        console.log('history.back',e)
    },
}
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
window.DeviceOrientationEvent = function (ele) {
    console.log('window.DeviceOrientationEvent',ele)
}
window.DeviceMotionEvent = function (ele) {
    console.log('window.DeviceMotionEvent',ele)
}
window.HTMLElement = function (ele) {
    console.log('window.HTMLElement',ele)
}


window.outerHeight = 1104
window.outerWidth = 2048



window = proxy(window, "window");
document = proxy(document, "document")
navigator = proxy(navigator, "navigator")
location = proxy(location, "location")
history = proxy(history, "history")
screen = proxy(screen, "screen")
localStorage = proxy(localStorage, "localStorage")


