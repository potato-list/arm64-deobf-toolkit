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
                            // console_log(`函数返回: ${name}.${p} =>`, result);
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
function Navigator(){
    // 环境
    Object.setPrototypeOf(this, Navigator.prototype)
    this.userAgent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36'
    this.platform = 'Win32'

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
    Object.setPrototypeOf(this, HTMLdocument.prototype)
    this.getElementsByTagName = function (ele){
        console.log('document.getElementsByTagName',ele)
        if (ele === 'body'){
            return proxy({
                0:proxy({
                    appendChild:function (){},
                    removeChild:function (){}
                }, 'document.getElementsByTagName.body.0'),
            }, 'document.getElementsByTagName.body')
        }
    }
    this.createElement = function (ele) {
        console.log('document.createElement',ele)
        if (ele === 'div'){
            return proxy({
                childNodes:proxy({}, 'document.createElement.div.childNodes')
            }, 'document.createElement.div')
        }
        if (ele === 'span'){
            return proxy({
                offsetWidth:0,
                offsetHeight:0,
                style:proxy({}, 'document.createElement.span.style')
            }, 'document.createElement.span')
        }
    }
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
    Object.setPrototypeOf(this, Location.prototype)
    this.hostname = 'login.taobao.com'
    this.protocol = 'https:'
    this.host = 'login.taobao.com'
}
Location.prototype.constructor = Location
location = new Location()
function Screen(){
    // 环境
    Object.setPrototypeOf(this, Screen.prototype)
}
Screen.prototype.constructor = Screen
screen = new Screen()
// window.addEventListener = function (ele){
//     console.log('window.addEventListener',ele)
// }

window = proxy(window, "window");
document = proxy(document, "document")
navigator = proxy(navigator, "navigator")
location = proxy(location, "location")
history = proxy(history, "history")
screen = proxy(screen, "screen")
localStorage = proxy(localStorage, "localStorage")




