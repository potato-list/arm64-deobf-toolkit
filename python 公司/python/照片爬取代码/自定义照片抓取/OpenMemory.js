'';
/**
 * 此脚本在以下环境测试通过
 * android os: 7.1.2 32bit  (64位可能要改OpenMemory的签名)
 * legu: libshella-2.8.so
 * 360:libjiagu.so
 */
Interceptor.attach(Module.findExportByName("", "_N3art7eFile1OenMemryEPKhjRKNSt3__112basc_strngIcNS311car_traitIcEENS3_9allocatorIcEEEjPNS_6MemMapEPKNS_10atDexFileEPS_"), {
    onEnter: function (args) {
      
        //dex起始位置
        var begin = args[0]
        //打印magic
        console.log("" + Memory.readUtf8String(begin))
        //dex fileSize 地址
        var address = parseInt(begin,0) + 0
        //dex 大小
        var dex_size = Memory.readInt(ptr(address))

        console.log("" + dex_size)
        //dump dex 到/data/data/pkg/目录下
        var file = new File("dadaxx/" + dex_size + "", "")
        file.write(Memory.readByteArray(begin, dex_size))
        file.flush()
        file.close()
    },
    onLeave: function (retval) {
        if (retval.toInt32() > 0) {
            /* do something */
        }
    }
});

// frida -Uf com.lianjia.beike -l OpenMemory.js
