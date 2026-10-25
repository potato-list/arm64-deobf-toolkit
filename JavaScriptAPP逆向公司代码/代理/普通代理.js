window = globalThis;
// 输出重要信息
function proxy(obj, name) {
    const console_log = console.log;
    const filteredProps = ['Math', 'isNaN', 'encodeURI', 'Uint8Array'];
    const longValueProps = ['navigator', 'location', 'performance', 'childNodes', 'top', 'self', 'document', 'pqs666'];

    return new Proxy(obj, {
        get(target, p, receiver) {
            // 过滤内置属性和Symbol属性
            if (filteredProps.includes(p) || String(p).startsWith('Symbol(Symbol.')) {
                return Reflect.get(target, p, receiver);
            }

            const val = Reflect.get(target, p, receiver);
            console_log(`【取值为】: ${name}.${p} =>`, longValueProps.includes(p) ? `${p}值过长省略....` : val);

            // 对函数进行二次代理，捕获调用过程中的异常
            if (typeof val === 'function') {
                return new Proxy(val, {
                    apply(funcTarget, thisArg, args) {
                        try {
                            console_log(`调用函数: ${name}.${p}(${args.map(a => JSON.stringify(a)).join(', ')})`);
                            const result = Reflect.apply(funcTarget, thisArg, args);
                            console_log(`函数返回: ${name}.${p} =>`, result);
                            return result;
                        } catch (e) {
                            console_log(`函数异常: ${name}.${p} =>`, e);
                            throw e; // 重新抛出异常，保持原有行为
                        }
                    },
                    construct(funcTarget, args, newTarget) {
                        try {
                            console_log(`构造函数: new ${name}.${p}(${args.map(a => JSON.stringify(a)).join(', ')})`);
                            const instance = Reflect.construct(funcTarget, args, newTarget);
                            console_log(`构造成功: new ${name}.${p} =>`, instance);
                            return instance;
                        } catch (e) {
                            console_log(`构造异常: new ${name}.${p} =>`, e);
                            throw e;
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
navigator = {}
history = {}
document = {}
location = {}
screen = {}
localStorage = {}
canvas = {}
window = proxy(window, "window");
navigator = proxy(navigator, "navigator");
history = proxy(history, "history");
document = proxy(document, "document");
screen = proxy(screen, "screen");
location = proxy(location, "location");
localStorage = proxy(localStorage, "localStorage");
canvas = proxy(canvas, "canvas");
// 输出所有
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
navigator = {}
history = {}
document = {}
location = {}
screen = {}
localStorage = {}
canvas = {}
window = proxy(window, "window");
navigator = proxy(navigator, "navigator");
history = proxy(history, "history");
document = proxy(document, "document");
screen = proxy(screen, "screen");
location = proxy(location, "location");
localStorage = proxy(localStorage, "localStorage");
canvas = proxy(canvas, "canvas");

// 原型链
// Document = function Document(){}
// document = {}
// document.__proto__ = Document.prototype;
// Window = function Window(){}
// Window = {}
// Window.__proto__ = Window.prototype
// Navigator = function Navigator(){}
// navigator = {}
// navigator.__proto__ = Navigator.prototype
// Screen = function Screen() {}
// screen = {}
// screen.__proto__ = Screen.prototype;
// Navigator = function Navigator() {}
// navigator = {}
// navigator.__proto__ = Navigator.prototype;
// Location = function Location() {}
// location = {}
// location.__proto__ = Location.prototype;
// Storage = function Storage() {}
// localStorage = {}
// localStorage.__proto__ = Storage.prototype;
// Storage = function Storage() {}
// sessionStorage = {}
// sessionStorage.__proto__ = Storage.prototype;





// function getEnv(proxy_array) {
//     for (let i = 0; i < proxy_array.length; i++) {
//         handler = `{
//             get: function(target, property, receiver) {
//                    console.log('方法：get','    对象：${proxy_array[i]}','    属性：',property,'    属性类型：',typeof property,'    属性值类型：',typeof target[property]);
//                    return target[property];
//             },
//             set: function(target, property, value, receiver){
//                     console.log('方法：set','    对象：${proxy_array[i]}','    属性：',property,'    属性类型：',typeof property,'    属性值类型：',typeof target[property]);
//                     return Reflect.set(...arguments);
//             }
//         }`;
//         eval(`
//             try {
//                 ${proxy_array[i]};
//                 ${proxy_array[i]} = new Proxy(${proxy_array[i]}, ${handler});
//             } catch (e) {
//                 ${proxy_array[i]} = {};
//                 ${proxy_array[i]} = new Proxy(${proxy_array[i]}, ${handler});
//             }
//         `);
//     }
// }
// proxy_array = ['window', 'document', 'locaion', 'navigator', 'history', 'screen', 'history']
// getEnv(proxy_array);



