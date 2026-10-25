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
            // 修复：返回Reflect.deleteProperty的结果
            return Reflect.deleteProperty(target, prop);
        },
    })
}
function Navigator(){
    // 环境
    Object.setPrototypeOf(this, Navigator.prototype)
    this.userAgent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36 Edg/141.0.0.0'

}
Navigator.prototype.constructor = Navigator
navigator = new Navigator()
function History(){
    // 环境
    Object.setPrototypeOf(this, History.prototype)
}
History.prototype.constructor = History
history = new History()
function HTMLdocument(){
    // 环境
    Object.setPrototypeOf(this, HTMLdocument.prototype),
    this.getElementsByTagName = function(ele) {
    console.log('document.getElementsByTagName =>', ele);
    if (ele === 'head'){
        return proxy({}, 'document.getElementsByTagName.head')
        }
    },
    this.body = proxy({}, 'document.body'),
    this.head = proxy({}, 'document.head'),
    this.documentElement = proxy({}, 'document.documentElement')
}
HTMLdocument.prototype.constructor = HTMLdocument
document = new HTMLdocument()
function LocalStorage(){
    // 环境
    Object.setPrototypeOf(this, LocalStorage.prototype)

}
LocalStorage.prototype.constructor = LocalStorage
localStorage = new LocalStorage()
function Location(){
    // 环境
    Object.setPrototypeOf(this, Location.prototype),
    this.protocol = 'https:'
}
Location.prototype.constructor = Location
location = new Location()
function Screen(){
    // 环境
    Object.setPrototypeOf(this, Screen.prototype)
}
Screen.prototype.constructor = Screen
screen = new Screen()
function Canvas(){
    // 环境
    Object.setPrototypeOf(this, Canvas.prototype)
}
Canvas.prototype.constructor = Canvas
canvas = new Canvas()
window = proxy(window, "window");
navigator = proxy(navigator, "navigator");
history = proxy(history, "history");
document = proxy(document, "document");
screen = proxy(screen, "screen");
location = proxy(location, "location");
localStorage = proxy(localStorage, "localStorage");
canvas = proxy(canvas, "canvas");


