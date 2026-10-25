import frida
import hashlib
import time
import json


class FridaSignEngine:
    def __init__(self, js_name="不能动核心代码.js"):
        self.js_name = js_name
        self.script = None
        self.connect_and_load()

    def connect_and_load(self):
        try:
            # 1. 链接 USB 真机设备
            device = frida.get_usb_device()
            # 2. 附加到抖音的主进程空间
            session = device.attach("抖音")

            with open(self.js_name, "r", encoding="utf-8") as f:
                js_code = f.read()

            self.script = session.create_script(js_code)
            # 接收真机 Console.log 打印
            self.script.on('message', lambda msg, data: print(f"[*] 真机回显: {msg}"))
            self.script.load()
            print("[+] Frida 远控通信链路挂载完成！")
        except Exception as e:
            print(f"[-] 连接真机代理服务失败: {e}")

    def calc_ss_stub(self, body_str):
        """ 计算表单数据的标准加密哈希值，作为出网验证 """
        md5 = hashlib.md5()
        md5.update(body_str.encode('utf-8'))
        return md5.hexdigest().upper()

    def transmit_stats_task(self, target_item_id):
        if not self.script:
            return {"status": "error", "message": "Frida 注入处于断开状态"}

        current_time = int(time.time())

        # 组装符合 39.0.0 埋点数据规范的完全体结构
        stats_payload = {
            "target_batch_time": "5",
            "batch_time": "1143",
            "batch_stats": json.dumps([{
                "pre_item_playtime": "15000",  # 模拟观看了 15 秒（完播状态加权）
                "pre_item_seen": "0",
                "video_play_action": "1",
                "pack_usage_scene_by_req_path": "/aweme/v2/feed/",
                "action_time": str(current_time - 2),
                "play_delta": "1",
                "item_id": str(target_item_id),
                "aweme_type": "0"
            }]),
            "batch_item_ids": str(target_item_id),
            "target_batch_count": "1"
        }

        # 拼接成明文 Form 字符串并生成自签名密令
        body_data_str = "&".join([f"{k}={v}" for k, v in stats_payload.items()])
        fake_stub = self.calc_ss_stub(body_data_str)
        target_url = f"https://aggr5-normal-s7.amemv.com/aweme/v1/aweme/stats/?ts={current_time}&aid=1128"

        try:
            # 驱动 RPC 将任务闪送至真机内存执行
            response = self.script.exports_sync.send_active_stats_request(target_url, body_data_str, fake_stub)
            return response
        except Exception as e:
            return {"status": "error", "message": str(e)}


# 导出全局单例
rpc_engine = FridaSignEngine()


