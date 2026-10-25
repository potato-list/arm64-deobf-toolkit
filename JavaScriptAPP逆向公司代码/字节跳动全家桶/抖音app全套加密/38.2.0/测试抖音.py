import requests
import json
import time


class DouyinApiClient:
    def __init__(self):
        self.base_url = "https://aweme.snssdk.com/aweme/v1/aweme/detail/"
        self.common_params = {
            "aid": "1128",
            "device_platform": "android",
            "version_code": "300101",
            "os_api": "28",
            "device_type": "Xiaomi",
            "ssmix": "a",
            "manifest_version_code": "300101"
        }
        self.headers = {
            "Host": "aweme.snssdk.com",
            "User-Agent": "com.ss.android.ugc.aweme/300101 (Linux; U; Android 10; zh_CN; MI 10; Cronet/TTNetVersion:9500.0.3.2)",
            "Accept-Encoding": "gzip, deflate"
        }

    def _get_signature(self, url, params, cookies):
        """
        此处为签名生成占位。
        在工程实践中，通常调用自建的签名服务（Unidbg-server）
        返回: X-Gorgon, X-Argus, X-Khronos, X-Ladon
        """
        # 模拟签名返回
        timestamp = str(int(time.time()))
        return {
            "X-Khronos": timestamp,
            "X-Gorgon": "84042091000381505605f588234a4976f47d28d454ea88322139",
            "X-Argus": "LRDKaQ==",
            "X-Ladon": "KQJYmA=="
        }

    def fetch_video_statistics(self, aweme_id):
        params = self.common_params.copy()
        params["aweme_id"] = aweme_id

        # 1. 构造完整 URL 用于签名计算
        # 2. 获取动态 Header 签名
        sig_headers = self._get_signature(self.base_url, params, "")

        current_headers = self.headers.copy()
        current_headers.update(sig_headers)

        try:
            response = requests.get(
                self.base_url,
                params=params,
                headers=current_headers,
                timeout=10
            )
            response.raise_for_status()

            data = response.json()
            return self._parse_stats(data)

        except Exception as e:
            print(f"Error fetching data: {e}")
            return None

    def _parse_stats(self, data):
        """
        高密度提取统计指标
        """
        aweme_detail = data.get("aweme_detail", {})
        stats = aweme_detail.get("statistics", {})

        if not stats:
            return None

        return {
            "aweme_id": aweme_detail.get("aweme_id"),
            "digg_count": stats.get("digg_count"),  # 点赞数
            "play_count": stats.get("play_count"),  # 播放数
            "share_count": stats.get("share_count"),  # 分享数
            "comment_count": stats.get("comment_count"),  # 评论数
            "collect_count": stats.get("collect_count"),  # 收藏数
            "download_count": stats.get("download_count")  # 下载数
        }


# 使用示例
if __name__ == "__main__":
    client = DouyinApiClient()
    video_id = "7620017908328223214"  # 替换为真实 aweme_id
    result = client.fetch_video_statistics(video_id)

    if result:
        print(json.dumps(result, indent=4, ensure_ascii=False))


