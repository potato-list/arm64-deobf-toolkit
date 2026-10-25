window = global;

window = globalThis;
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
            // 修复：返回 Reflect.deleteProperty 的结果
            return Reflect.deleteProperty(target, prop);
        },
    })
}
navigator = {
    userAgent:'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36 Edg/141.0.0.0',
    userAgentData:{
    "brands": [
        {
            "brand": "Microsoft Edge",
            "version": "141"
        },
        {
            "brand": "Not?A_Brand",
            "version": "8"
        },
        {
            "brand": "Chromium",
            "version": "141"
        }
    ],
    "mobile": false,
    "platform": "Windows"
}


}
history = {}
document = {
    createElement:function (ele){
        console.log('document.createElement',ele)
        if (ele === 'div'){
            return proxy({}, 'document.createElement.div')
        }
        if (ele === 'fake'){
            return proxy({
                style:proxy({}, 'document.createElement.fake.style')
            }, 'document.createElement.fake')
        }
    },
    getElementById:function (ele){
        console.log('document.getElementById',ele)
        if (ele === 'tcStatus'){
            return proxy({}, 'document.getElementById.tcStatus')
        }
    }
}
location = {}
screen = {}
localStorage = {}
canvas = {}
window.jQuery = function (){}
window.addEventListener = function (){
}
window.removeEventListener = function (){}


window = proxy(window, "window");
navigator = proxy(navigator, "navigator");
history = proxy(history, "history");
document = proxy(document, "document");
screen = proxy(screen, "screen");
location = proxy(location, "location");
localStorage = proxy(localStorage, "localStorage");
canvas = proxy(canvas, "canvas");

