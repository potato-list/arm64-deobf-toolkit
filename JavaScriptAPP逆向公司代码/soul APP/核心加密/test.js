Java.perform(function () {
    console.log("[*] 启动【百度定位 SDK 新旧双接口】全量监控...\n");

    // 1. Hook LocationClient.registerLocationListener (捕抓 Soul 到底注册了哪一个监听器类)
    try {
        var LocationClient = Java.use("com.baidu.location.LocationClient");
        
        // 捕抓注册动作
        LocationClient.registerLocationListener.overloads.forEach(function (overload) {
            overload.implementation = function (listener) {
                if (listener) {
                    console.log("[+] [Listener 注册检测] Soul 注册了定位监听器: " + listener.$className);
                }
                return overload.apply(this, arguments);
            };
        });

        LocationClient.start.implementation = function () {
            console.log("[!] Soul 执行了 LocationClient.start()");
            return this.start();
        };
    } catch (e) {
        console.log("[-] Hook LocationClient 失败: " + e);
    }

    // 2. Hook 新版抽象类 BDAbstractLocationListener
    try {
        var BDAbstractLocationListener = Java.use("com.baidu.location.BDAbstractLocationListener");
        BDAbstractLocationListener.onReceiveLocation.implementation = function (bdLocation) {
            printLocationDetails("BDAbstractLocationListener", bdLocation);
            return this.onReceiveLocation(bdLocation);
        };
    } catch (e) {}

    // 3. Hook 旧版接口 BDLocationListener (Soul 很多旧模块可能还在用这个)
    try {
        var BDLocationListener = Java.use("com.baidu.location.BDLocationListener");
        BDLocationListener.onReceiveLocation.implementation = function (bdLocation) {
            printLocationDetails("BDLocationListener", bdLocation);
            return this.onReceiveLocation(bdLocation);
        };
    } catch (e) {}

    // 统一打印函数
    function printLocationDetails(source, bdLocation) {
        console.log("\n================ [" + source + " 收到回调] ================");
        if (bdLocation) {
            var locType = bdLocation.getLocType();
            var lat = bdLocation.getLatitude();
            var lng = bdLocation.getLongitude();
            var province = bdLocation.getProvince();
            var city = bdLocation.getCity();
            var district = bdLocation.getDistrict();
            var addr = bdLocation.getAddrStr ? bdLocation.getAddrStr() : "无";

            console.log("[+] 定位状态码 (LocType) : " + locType);
            console.log("[+] 纬度/经度          : " + lat + ", " + lng);
            console.log("[+] 省/市/区           : " + province + " " + city + " " + district);
            console.log("[+] 详细街道地址        : " + addr);
        } else {
            console.log("[-] bdLocation 为空");
        }
        console.log("====================================================================\n");
    }
});