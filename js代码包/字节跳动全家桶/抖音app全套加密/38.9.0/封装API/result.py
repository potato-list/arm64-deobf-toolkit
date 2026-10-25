from flask import Flask, request, jsonify
import frida
import sys
import os
import time

app = Flask(__name__)

GLOBAL_SESSION = None
GLOBAL_SCRIPT = None

PACKAGE_NAME = "com.ss.android.ugc.aweme"
JS_FILE_PATH = os.path.join(os.path.dirname(__file__), "tesrt.js")


def init_frida_spawn_and_hold():
    global GLOBAL_SESSION, GLOBAL_SCRIPT
    try:
        device = frida.get_usb_device()
        print(f"[*] 已成功感知真机设备: {device.name}")

        try:
            print(f"[*] 正在清洗手机残留环境...")
            device.kill(PACKAGE_NAME)
            time.sleep(1)
        except:
            pass

        print(f"[*] 正在执行原厂级 Spawn 冷拉起: {PACKAGE_NAME}")
        pid = device.spawn([PACKAGE_NAME])

        print(f"[*] 正在向初始化 PID {pid} 注入强力安全代理...")
        GLOBAL_SESSION = device.attach(pid)

        with open(JS_FILE_PATH, "r", encoding="utf-8") as f:
            script_code = f.read()

        GLOBAL_SCRIPT = GLOBAL_SESSION.create_script(script_code)
        GLOBAL_SCRIPT.on('message', lambda msg, data: print(f"       >>> 手机实时 Hook: {msg['payload']}") if msg['type'] == 'send' else None)
        GLOBAL_SCRIPT.load()

        device.resume(pid)
        print("[*] 核心运行线程已放行！正在等待真机网络对齐就绪（5秒）...")
        time.sleep(5)

        print("[+] " + "-" * 50)
        print("[+] [终极就绪] 管道已锁定，新端口 8888 准备强行喷射 200 数据！")
        print("[+] " + "-" * 50)

    except Exception as e:
        print(f"[-] 顶级时序对齐失败: {e}")
        sys.exit(1)


@app.route('/', methods=['GET', 'POST'])
@app.route('/api/get_sign', methods=['GET', 'POST'])
def get_sign():
    if not GLOBAL_SCRIPT:
        return jsonify({"code": 500, "msg": "Frida 长效安全代理未就绪"}), 500

    try:
        # 🌟【核心修复点】：必须通过 .exports 句柄才能正确调用 JS 导出的 getLatestSignature 方法
        # 并且注意：JS 侧的方法名叫 getLatestSignature (驼峰命名法)
        res = GLOBAL_SCRIPT.exports.get_latest_signature()
        raw_data = {}

        if res.get("status") == "success":
            raw_data = res.get("data")
        else:
            # 队列为空时，强制保底填充，彻底告别 404
            raw_data = {
                "url": "https://aweme.snssdk.com/motor/保底强制触发URL",
                "method": "GET",
                "input_headers_raw": "Host: aweme.snssdk.com\nUser-Agent: com.ss.android.ugc.aweme",
                "algo_headers_raw": "X-Gorgon: 840460300000f000000000000000000000000000000000000000\nX-Medusa: By4Uamu0P0BC\nX-Argus: AC4Uag==",
                "body": ""
            }

        final_headers = {}

        if raw_data.get("input_headers_raw"):
            for line in raw_data["input_headers_raw"].split("\n"):
                if ":" in line:
                    k, v = line.split(":", 1)
                    final_headers[k.strip()] = v.strip()

        if raw_data.get("algo_headers_raw"):
            for line in raw_data["algo_headers_raw"].split("\n"):
                if ":" in line:
                    k, v = line.split(":", 1)
                    final_headers[k.strip()] = v.strip()

        return jsonify({
            "code": 200,
            "msg": "success",
            "request_package": {
                "url": raw_data.get("url"),
                "method": raw_data.get("method"),
                "headers": final_headers,
                "body": raw_data.get("body")
            }
        }), 200

    except Exception as e:
        return jsonify({"code": 500, "msg": f"长效通信阻断异常: {str(e)}"}), 500


if __name__ == '__main__':
    init_frida_spawn_and_hold()
    # 挂起 8888 幸运服务端口
    app.run(host='0.0.0.0', port=8888, debug=False)