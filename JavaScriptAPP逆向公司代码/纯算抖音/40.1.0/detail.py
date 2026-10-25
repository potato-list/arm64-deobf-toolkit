import execjs
import requests
import urllib.parse
import sys
from loguru import logger

def get_aweme_detail(aweme_id):
    headers = {
        'accept': 'application/json, text/plain, */*',
        'accept-language': 'zh-CN,zh;q=0.9,en-GB;q=0.8,en-US;q=0.7,en;q=0.6',
        'cache-control': 'no-cache',
        'cookie': '__ac_nonce=067ce5c0600369a0acfa8; __ac_signature=_02B4Z6wo00f01GCXcxgAAIDBA52zc75ZSYxgt3eAAH.z29; ttwid=1%7CuXidAc1WAdQC-GXBn4fp3pH04unNSoPZjwY9Natwjt4%7C1741577223%7C0302980c5eaf054cd6811da87fc68bc601e73357623bd5e54b0795f1b28d5ea5; UIFID_TEMP=92637177d23c7380dffedc31a6ba68e4c4b48989c830706ec28d8dc2a61804932f19e9a4e68d1a5af39f43e4557f3cea528194a5a0d763e4733722396197a7617b68da6506dfc7dca44dc17ae799cdc3; x-web-secsdk-uid=ea84b825-325b-424b-80ee-cf0ed4a3d1af; hevc_supported=true; dy_swidth=2048; dy_sheight=1152; odin_tt=76396b49fb9d512a98e81d0e71a4637e1bbd704a1f2294ee19bb3aa8b32483acdb6dd9de6a4769c634fe5d9717648c5f856d41f9260250ae4f3311bf07a8ff2d67755c7c39a015859fc5e45b93be11cc; s_v_web_id=verify_m82i427h_iv36sqfd_dtQ1_4ls1_AEte_IuZ4UHhCxqfj; strategyABtestKey=%221741577223.859%22; volume_info=%7B%22isUserMute%22%3Afalse%2C%22isMute%22%3Afalse%2C%22volume%22%3A0.5%7D; passport_csrf_token=70b60b6b30459cb9565d3ef453ca62bd; passport_csrf_token_default=70b60b6b30459cb9565d3ef453ca62bd; FORCE_LOGIN=%7B%22videoConsumedRemainSeconds%22%3A180%7D; biz_trace_id=bd30ca99; fpk1=U2FsdGVkX1840QkaOAcAvB30ttWkkBq+/QoAi3DEDXSgMg+h0ZIyTSxnmKGhVMVbDD2J2/zahNJcx23o5y6LKw==; fpk2=2c7cfdf77b39d40c83bf9879746da885; __security_mc_1_s_sdk_crypt_sdk=db6e0332-4d0d-82af; __security_mc_1_s_sdk_cert_key=1b7f86b7-43d5-b9c6; __security_mc_1_s_sdk_sign_data_key_web_protect=1b14219f-458e-960e; bd_ticket_guard_client_data=eyJiZC10aWNrZXQtZ3VhcmQtdmVyc2lvbiI6MiwiYmQtdGlja2V0LWd1YXJkLWl0ZXJhdGlvbi12ZXJzaW9uIjoxLCJiZC10aWNrZXQtZ3VhcmQtcmVlLXB1YmxpYy1rZXkiOiJCSUpLcXR2blV1QmE5RWo0TlMwOW44N0VmY1JZU3JSQXhjZlBlSy9QaTFqeXJiWHhJZ044Mmk4RDZ4czZESjRXa0pFRmxuUUxCSDM4TWFXa0RtY0tBTk09IiwiYmQtdGlja2V0LWd1YXJkLXdlYi12ZXJzaW9uIjoyfQ%3D%3D; bd_ticket_guard_client_web_domain=2; sdk_source_info=7e276470716a68645a606960273f276364697660272927676c715a6d6069756077273f276364697660272927666d776a68605a607d71606b766c6a6b5a7666776c7571273f275e58272927666a6b766a69605a696c6061273f27636469766027292762696a6764695a7364776c6467696076273f275e5827292771273f27343c3633373732323034313234272927676c715a75776a716a666a69273f2763646976602778; bit_env=8O4j-QYNelsjfnsrautc4DE-z-5epaQGoZshKfKhKt5T2A8WBAhVeSBFmVofPwqIGH4fPHBKFFBzCODvzHPFd3yAapdcZM8kW9BhBnxDB_B-rHTgjEVgvFK3Ka8dd3ri3WgDukXxSPgWJVF3V_XA8M68c6yfRw7WhGEAasqL4aBNKYqs5_35zDzsoi20TS4kE5GBuIjrgHSeIAye6ErWD1C3EdLzdfG6xVI1m15S7ApWrsdrormpoJn_Najpr7B3XozYlMgJeeWWixZZ1KkhpTyin_07sRaQ0uxhG4vdCNIdDRmCRPuVNOUBkOboWnHBDoJEzv5AwMWXZvkAQg8MEwDjh1y3vdv1vBnTyqjCxRtyncEPRBgmcuZ5GmkY_CBzyP3C-tDMbqcDgpQgrqQfe2bP1jPhmk5ETv08PiUAMA-7W3fdblLDX5DDEHeTiifX5KANr-CIHgIkMzFyjhQK5dMstjiG_eKF-aZr3ErY5WzQ0lZLLkApMtHiaNWCCnuTCq-ldBrtLDEX-6PuKyf2_P2SmLNXSCSWRj-Y18gczu0%3D; gulu_source_res=eyJwX2luIjoiZjllMGQwNjQwZjFkZWNmYjkyYTk5YzI2ZDYwNzRkZDliYzczYjYzMDM1YzBkN2Y5YzRlYzI3ZTA5NmNkODc3NSJ9; passport_auth_mix_state=x05ia61r6upl32jeokbz4qa85tmfs41h; download_guide=%221%2F20250310%2F0%22; UIFID=92637177d23c7380dffedc31a6ba68e4c4b48989c830706ec28d8dc2a61804938d85a933bec73592d82a31a2d04445b5fba6f505f1d185953755d555594f9f3a1be2df785482629f3cf346be17549918f710998d049884c88e36e70360ed4f160d738a8bd337263cdf8982e98bfd6e5aa9be4a70dbeecb80bc59fa0c478bff92595595091b0a5c8316ff0a2cded0ddd36932538dd8bff5fa55d45167f813d590; IsDouyinActive=true; home_can_add_dy_2_desktop=%220%22; stream_recommend_feed_params=%22%7B%5C%22cookie_enabled%5C%22%3Atrue%2C%5C%22screen_width%5C%22%3A2048%2C%5C%22screen_height%5C%22%3A1152%2C%5C%22browser_online%5C%22%3Atrue%2C%5C%22cpu_core_num%5C%22%3A16%2C%5C%22device_memory%5C%22%3A8%2C%5C%22downlink%5C%22%3A10%2C%5C%22effective_type%5C%22%3A%5C%224g%5C%22%2C%5C%22round_trip_time%5C%22%3A50%7D%22',
        'pragma': 'no-cache',
        'priority': 'u=1, i',
        'referer': f'https://www.douyin.com/video/{aweme_id}',
        'sec-ch-ua': '"Google Chrome";v="125", "Chromium";v="125", "Not.A/Brand";v="24"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'same-origin',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36',
    }

    webid = '7480017134027720231'
    verifyFp = 'verify_m82i427h_iv36sqfd_dtQ1_4ls1_AEte_IuZ4UHhCxqfj'
    msToken = 'AIO3CrnTSqBJhfraLsFKWrxUBJQKn8Ty-twoZXk01rI7cZyL-6B_3CLMnZTlsb6OqASOhuAAi-TLKLnM-VJ1nRfgYAkxvbTTa9Q6OGJvJwnaTxhmpcZR630vjqf2auCzyRMQO4zgrWzFkXHsA9Tsoa2XTEwgtqno8j1nV_OHbenxaYlKNv2d'

    params = {
        'device_platform': 'webapp',
        'aid': '6383',
        'channel': 'channel_pc_web',
        'aweme_id': aweme_id,
        'locate_query': 'false',
        'show_live_replay_strategy': '1',
        'need_time_list': '1',
        'time_list_query': '0',
        'whale_cut_token': '',
        'cut_version': '1',
        'count': '18',
        'publish_video_strategy_type': '2',
        'update_version_code': '170400',
        'pc_client_type': '1',
        'version_code': '290100',
        'version_name': '29.1.0',
        'cookie_enabled': 'true',
        'screen_width': '1847',
        'screen_height': '1039',
        'browser_language': 'zh-CN',
        'browser_platform': 'Win32',
        'browser_name': 'Chrome',
        'browser_version': '125.0.0.0',
        'browser_online': 'true',
        'engine_name': 'Blink',
        'engine_version': '125.0.0.0',
        'os_name': 'Windows',
        'os_version': '10',
        'cpu_core_num': '8',
        'device_memory': '8',
        'platform': 'PC',
        'downlink': '10',
        'effective_type': '4g',
        'round_trip_time': '100',
        'webid': webid,
        'msToken': msToken,
        'verifyFp': verifyFp,
        'fp': verifyFp,
    }

    params_str = urllib.parse.urlencode(params)
    a_bogus = execjs.compile(open('19ab.js', encoding='utf8').read()).call('getABogus', params_str, None,
                                                                            headers['user-agent'])
    params['a_bogus'] = a_bogus

    logger.info(f'a_bogus: {a_bogus}')

    response = requests.get('https://www.douyin.com/aweme/v1/web/aweme/detail/', params=params, headers=headers)

    return response


if __name__ == '__main__':

    aweme_id = '7494983612836678964'
    result = get_aweme_detail(aweme_id)

    logger.info(f'作品详情接口: {result.text}')


