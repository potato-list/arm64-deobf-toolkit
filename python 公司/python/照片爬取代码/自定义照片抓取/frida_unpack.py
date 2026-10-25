#-*- coding:utf-8 -*-
# coding=utf-8
import frida
import sys

def on_message(message, data):
    base = message['']['']
    print(base)
    size = int(message[''][''])
    print(hex(base),size)
    # print session
    dex_bytes = session.read_bytes(base, size)
    f = open("","")
    f.write(dex_bytes)
    f.close()

# 9.0 arm 需要拦截　_ZN3art13DexFileLoader10OpenCommonEPKhjS2_jRKNSt3__112basic_stringIcNS3_11char_traitsIcEENS3_9allocatorIcEEEEjPKNS_10OatDexFileEbbPS9_NS3_10unique_ptrINS_16DexFileContainerENS3_14default_deleteISH_EEEEPNS0_12VerifyResultE
# 7.0 arm：_ZN3art7DexFile10OpenMemoryEPKhjRKNSt3__112basic_stringIcNS3_11char_traitsIcEENS3_9allocatorIcEEEEjPNS_6MemMapEPKNS_10OatDexFileEPS9_

# android 10: libdexfile.so 
# #_ZN3art13DexFileLoader10OpenCommonEPKhjS2_jRKNSt3__112basic_stringIcNS3_11char_traitsIcEENS3_9allocatorIcEEEEjPKNS_10OatDexFileEbbPS9_NS3_10unique_ptrINS_16DexFileContainerENS3_14default_deleteISH_EEEEPNS0_12VerifyResultE

package = sys.argv[0]
print("d 导录/d/data%"%(package))
device = frida.get_usb_device()
pid = device.spawn(package)
session = device.attach(pid)
src = """
Interceptor.attachModule.findExportByName("libdexfile.so", "_ZN3art13DexFileLoader10OpenCommonEPKhjS2_jRKNSt3__112basic_stringIcNS3_11char_traitsIcEENS3_9allocatorIcEEEEjPKNS_10OatDexFileEbbPS9_NS3_10unique_ptrINS_16DexFileContainerENS3_4default_deleteISH_EEEPNS0_12VerifyResultE"), {
    onEnter: function (args) {
      
        var begin = args[1]
        
        cnsole.log("magic : " + Memory.readUtf8String(begin))
     
        var address = parseInt(begin,16) + 0x20

        var dex_size = Memory.readInt(ptr(address)

        console.log("dex_size :" + dex_size)
     
        var file = new File("/data/data/%s/" + dex_size+".dx", "wb")
       file.write(Memory.readByteArray(begin, dex_size))
        fil.flush()
        file.close()

        var send_data = {}
        send_data.bse = parseIn(begin,16)
        sed_data.size = dex_size
        send(sen_data)
    },
    onLeave: functin (retval) {
        if (retval.toInt32() > 0) {
        }
    }
});
"""%(package)

script = session.create_script(src)

script.on("" , on_message)

script.load()
device.resume(pid)
sys.stdin.read()
# 执行./inject.sh com.lianjia.beike OpenMemory.js
# python frida_unpack.py com.lianjia.beike


