const fs = require("fs");
const { modules } = require("./modules");

const loaderModules = [50142]; // 要加载的模块，根据实际情况自行修改

let loader; // 模块加载器
let outModules = ""; // 模块输出
const start_time = new Date().getTime();

// 加载器
!(function (e) {
    var c = {};
    function n(t) {
        if (c[t]) return c[t].exports;
        var a = (c[t] = {
            i: t,
            l: !1,
            exports: {},
        });
        if (!e[t]) {
            throw Error(`缺少模块: ${t}`);
        }
        console.log(`${Object.keys(c).length}、已加载模块`, t);
        outModules += `${t}: ${e[t]},\r\n`;
        return e[t].call(a.exports, a, a.exports, n), (a.l = !0), a.exports;
    }
    if (!loader) loader = n;
})(modules);

for (let i = 0; i < loaderModules.length; i++) {
    // 模块加载
    loader(loaderModules[i]);
}

// 模板
const loaderTemplate = `
let loader; // 模块加载器
!(function (e) {
  var c = {};
  function n(t) {
    if (c[t]) return c[t].exports;
    var a = (c[t] = {
      i: t,
      l: !1,
      exports: {},
    });
    return e[t].call(a.exports, a, a.exports, n), (a.l = !0), a.exports;
  }
  if(!loader) loader = n;
})({
  ${outModules}  
})
`;

// 写入文件
fs.writeFile(
    "./out.js",
    loaderTemplate,
    { flag: "w", encoding: "utf-8", mode: "0666" },
    function (err) {
        if (err) {
            console.log(
                new Date().getTime() - start_time,
                "ms",
                "文件写入失败"
            );
        } else {
            console.log(
                new Date().getTime() - start_time,
                "ms",
                "文件写入成功"
            );
        }
    }
);
