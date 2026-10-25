import json
import time
import random
import base64
import requests
from dy_proto import EecryptParams
from header import get_params_encrypturl, xssstub_hash_md5_hex, url_encode
from xgEncrypt import encrypt_gorgon
from xhEncrypt import encrypt_helios
from xmEncrypt import gen_medusa
from pprint import pprint
# ---------- 工具函数 ----------
def lower_header(header: dict):
    return {str(k).lower(): v for k, v in header.items()}

def generate_signatures(surl, params, devices, data, common=None, header=None, lanusk="", log=False):
    """
    生成所有签名头，并合并到 headers 中。
    data 可以是字典（自动 urlencode）或 bytes（用于压缩体）。
    """
    if devices and isinstance(data, dict):
        for k, v in devices.items():
            if k in data:
                data[k] = v
    data_type = header.get("content-type", header.get("Content-Type", ""))
    xg_rand = random.randint(0, 0xFFFF)
    url, url_params, x_common = get_params_encrypturl(surl, params=params, devices=devices, common=common)
    khronos = int(time.time())
    params_obj = EecryptParams()
    params_obj.khronos = str(khronos)
    params_obj.ladon = base64.b64encode(khronos.to_bytes(4, 'big')).decode()
    params_obj.argus = base64.b64encode(khronos.to_bytes(4, 'little')).decode()
    params_obj.gorgon = encrypt_gorgon(data, url_encode(url_params), khronos, xg_rand, data_type)
    params_obj.helios = encrypt_helios(khronos, rand=0)
    params_obj.medusa = gen_medusa(
        url,
        url_params,
        devices,
        data,
        khronos,
        lanusk,
        dataType=data_type
    )
    signatures = {
        'x-khronos': params_obj.khronos,
        'x-gorgon': params_obj.gorgon,
        'x-ladon': params_obj.ladon,
        'x-argus': params_obj.argus,
        'x-helios': params_obj.helios,
        'x-medusa': params_obj.medusa
    }
    if data:
        signatures["x-ss-stub"] = xssstub_hash_md5_hex(data=data, dataType=data_type)
    headers = header.copy() if header else {}
    headers = lower_header(headers)
    headers.update(signatures)
    if devices:
        headers["x-tt-dt"] = devices.get("device_token", "")
        headers["user-agent"] = devices.get("user-agent", "")
    return {
        "signed_url": url,
        "headers": headers,
        "common_params": x_common
    }


# ---------- 接口专用函数 ----------
def call_product_detail_stream(raw_body: dict):
    """
    调用 ecom/product/detail/stream/ 接口（34.1.0，表单格式）
    raw_body: 请求体字典（键值对）
    """
    url = "https://ecom5-normal-m-hj.ecombdapi.com/ecom/product/detail/stream/"

    # ---------- 1. 查询参数（完全来自抓包） ----------
    params = {
  'product_id': "3829297826026881302",
  'cursor': "0",
  'count': "10",
  'stat_id': "1",
  'tag_id': "-1",
  'kol_id': "0",    
  'from_scene': "",
  'from_kol_id': "0",
  'filter': "{\"tag_filters\":[{\"tag_code\":\"meaningless\",\"is_exist\":false}]}",
  'sort_type': "0",
  'is_similar_data': "0",
  'top_comment_ids': "9127996735732351284",
  'top_comment_ids': "2181616524845072676",
  'show_order_stat': "0",
  'need_adapt_addr': "1",
  'need_page': "1",
  'context_info': "",
  'extra': "{\"data_type\":2,\"ab_params\":\"{\\\"group_type\\\":\\\"0\\\",\\\"ind_channel_comment\\\":\\\"\\\",\\\"ecom_comment_ab_namespace_comment_v2\\\":\\\"1\\\",\\\"comment_impres_show_style\\\":\\\"2\\\",\\\"comment_common_ab\\\":\\\"\\\"}\"}",
  'tag_version': "0",
  'previous_page': "product_detail",
  'klink_egdi': "AAJwf1ezUpbxRiA0IKzFjP7zLzgGHpiIjZsdSBga3ADxiLWnogWLlsZQ",
  'iid': "4034558762469578",
  'device_id': "2825063062062503",
  'ac': "wifi",
  'channel': "vivo_1128_64",
  'aid': "1128",
  'app_name': "aweme",
  'version_code': "340100",
  'version_name': "34.1.0",
  'device_platform': "android",
  'os': "android",
  'ssmix': "a",
  'device_type': "SM-G780G",
  'device_brand': "samsung",
  'language': "zh",
  'os_api': "33",
  'os_version': "13",
  'manifest_version_code': "340101",
  'resolution': "1080*2267",
  'dpi': "480",
  'update_version_code': "34109900",
  '_rticket': "1787733617330",
  'package': "com.ss.android.ugc.aweme",
  'first_launch_timestamp': "1787731326",
  'last_deeplink_update_version_code': "0",
  'cpu_support64': "true",
  'host_abi': "arm64-v8a",
  'is_guest_mode': "0",
  'app_type': "normal",
  'minor_status': "0",
  'appTheme': "light",
  'is_preinstall': "0",
  'need_personal_recommend': "1",
  'is_android_pad': "0",
  'is_android_fold': "0",
  'ts': "1787733616",
  'cdid': "c7a9bc2d-34ec-41cf-8814-92680921ba83"
}

    # ---------- 2. 设备信息（用于签名） ----------
    devices = {
        "device_id": params["device_id"],
        "iid": params["iid"],
        "device_token": "AAAZHBJ5LFOFTMIWOM7SLM4FM5VWIAUILGRPTTXXYWNVHV5AXIBVO5UXVXQYVJZ75GAHN2AUUQF7YZO54Y4JQQZOMD6W3EDDI4IIO6HUARTAZYFXFR67CYNPB6VMA",
        "user-agent": "com.ss.android.ugc.aweme/340101 (Linux; U; Android 13; zh_CN_#Hans; SM-G780G; Build/TP1A.220624.014; Cronet/TTNetVersion:201f28c2 2025-03-27 QuicVersion:ed2ea7c5 2025-03-27)",
        "os_version": "13",
        "device_type": "SM-G780G",
        "device_brand": "samsung",
        "version_name": "34.1.0",
    }

    # ---------- 3. 固定请求头（不含签名，签名会自动加入） ----------
    headers = {
        'User-Agent': devices["user-agent"],
        'x-tt-dt': devices["device_token"],
        'activity_now_client': "1787733061416",
        'compressed-bcm-chain': "H4sIAAAAAAAAAHWQTW6EMAxG7+JuMTIkUMJVRlUU/1BoBxipqWaBuHuZYdFNu7GlZ/nzkzeQMU0L9JcNOM/QQ6pKrkLtSqFSCYoHjl/jeo+THuOWmFLDjBqM0AfqMJhUKErpVTpp2elLfazJumRbMvQb3NK7PfqcrteYE59JBPtewMf3fIv3KY8xr5+2nLz4lanqrmTyrvvHJygNKtxgw+bQu8QYJCiqWh28Bg2Snj5/Hno74mSOzx+ceYMq1dYllKOib4WQVQwdVwcZxMQb7D+AuSZaNwEAAA==",
        'x-bd-kmsv': "1",
        'bd-ticket-guard-client-data': "eyJyZXFfY29udGVudCI6InRpY2tldCxwYXRoLHRpbWVzdGFtcCIsInRpbWVzdGFtcCI6MTc4NzczMzA2MSwidHNfc2lnbiI6IiIsInRzX3NpZ25fcmVlIjoidHMuMS4zZWI5ODZmMjkwNjQyNzEwZDExMjBhMjczMmI0ODU5NWZkNmE3NDBlMDhiY2EyMTk4Mzk5YTU3Mjk5ODEzNjQzYzRmYmU4N2QyMzE5Y2YwNTMxODYyNGNlZGExNDkxMWNhNDA2ZGVkYmViZWRkYjJlMzBmY2U4ZDRmYTAyNTc1ZCIsInJlcV9zaWduIjoiIiwicmVxX3NpZ25fcmVlIjoiU0Z1Wlp5WG5SZUZUM2ErOEN5cHNXUXduVXBKT1dGWmZRN1NqM3h3cC9XUVx1MDAzZCJ9",
        'sdk-version': "2",
        'session-tlb-tag': "sttt|19|GrzwOBlWJcTLepZ7quPCYv_________S58FRf9lRnOpjKOQU9ahLO6dY8HpvprFZstZwv0Y7vdk=",
        'bd-ticket-guard-version': "3",
        'bd-ticket-guard-ree-public-key': "BCVtaYq5pUpaXF53PcQXefRiZQZNxnLpLdf35AOSPAxmTtFGcYnXzV2IY9taj+fgKt3sorYn8XeLNaX/FT2LCPQ=",
        'bd-ticket-guard-iteration-version': "3",
        'x-tt-passport-mfa-token': "Cjb1h9YeZrpnLBCt6wgsokN2W1+gANHO5GEnfnCmLtPt/OiRpra6v/h3NxlAKbZ0PcKp6j5aBUkaSgo8AAAAAAAAAAAAAFDT3E5sSm5y0mzO5Mo//qF1e8BjYVTtZlI7mvQ3/kLJG2JBlhOX+EtIBVfl9I8UOfwDEMnHmg4Y9rHRbCACIgED1Rc67g==",
        'x-tt-token': "001abcf038195625c4cb7a967baae3c26202924c892e4865c7998dea75247db8b1b34f085e55ada3fb30c2efb99b62d4789bb22fa59dda59971fab817e92b23437249af815cc8780f5173955e8e0ab2e237145db060a38264520df0fc3808458719ff4da82edb3e6e7c72cb300fea9870702d5b5a543c346a12a147c609c317c440ca--0a490a20992cf35bf0a2e1d62e73435bc149f7165d9f24ce02c17e5db479722db4e6faa512202d4f90cf90e4d7ab081e7d9459857e670073dfb4526d0610ccd535e3e6f16a9718f6b4d309-3.0.3",
        'bd-ticket-guard-key-sign': "a165406e187a1745fb8cb4a182b608b277bcb5b8c92ae524900ed3d0ab961af4c4fbe87d2319cf05318624ceda14911ca406dedbebeddb2e30fce8d4fa02575d",
        'x-tt-token-supplement': "057b61032a3a4088e1f5f24a26cbba293e2b03759f414b7ec4b34aa922589062c405e0eb275b68ee1d919869bedb31a6fb767c34c3e15866ec7890a66dffce1eef4",
        'passport-sdk-version': "505220",
        'token-tlb-tag': "sttt|20|69eaU2qkAzrnKMATrtAIVv_________q2JYOO2D1YL5DK-W6mlMXy5YZUFEPbWtzl5OOenKdqYY=",
        'x-vc-bdturing-sdk-version': "3.7.6.cn",
        'content-type': "application/x-www-form-urlencoded; charset=UTF-8",
        'x-tt-request-tag': "s=-1;p=0",
        'x-ss-dp': "1128",
        'x-tt-trace-id': "00-3d31b08b0da0961404845a7648510468-3d31b08b0da09614-01",
        'x-soter': "AAEAAgABAgICAwIEAgUCAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
        'Cookie': "install_id=4034558762469578; ttreq=1$4b51acedbedf7b9eab4007a8bd659d08d8d8e0a7; passport_csrf_token=9f79ccb69aec9b135f978ef367a5dd7d; passport_csrf_token_default=9f79ccb69aec9b135f978ef367a5dd7d; passport_mfa_token=Cjb1h9YeZrpnLBCt6wgsokN2W1%2BgANHO5GEnfnCmLtPt%2FOiRpra6v%2Fh3NxlAKbZ0PcKp6j5aBUkaSgo8AAAAAAAAAAAAAFDT3E5sSm5y0mzO5Mo%2F%2FqF1e8BjYVTtZlI7mvQ3%2FkLJG2JBlhOX%2BEtIBVfl9I8UOfwDEMnHmg4Y9rHRbCACIgED1Rc67g%3D%3D; d_ticket=3063f8e05e47a582bd6621e3fe06604408c87; multi_sids=664563206062128%3A1abcf038195625c4cb7a967baae3c262; odin_tt=9a2def86f5ef059927b3a75573a1d1ef956a9a2000b249bb6611dd0bdb4375fe322eb3a741cbf408b21cab1d6b07a726639d611791ccc0b5a677ec940b936d4dc94e60c1e5c51abdf2b3a830dddc9aab; passport_assist_user=Ck8womUung7y5tydMT7XR8PRqudr0GQlOTYdwIQBrHVwEMT-wKrDKOL_wxFDHj7wptQrff6vHMTEzUEl8WNDdrurH6TLH1oQCRPS2FUEAg8QGkoKPAAAAAAAAAAAAABQ0xyMuaw6r-e0cW--UkmVkWtMs89pfiR62cY1qnBt9y_uNidIBlN3PhpNoaEOrzyk6BCDyZoOGImv1lQgASIBAyQFwbw%3D; n_mh=9-mIeuD4wZnlYrrOvfzG3MuT6aQmCUtmr8FxV8Kl8xY; sid_guard=1abcf038195625c4cb7a967baae3c262%7C1787731416%7C5184000%7CSun%2C+25-Oct-2026+08%3A03%3A36+GMT; uid_tt=4c2b6189c8b6b1d869aa4bae21ddbccd; uid_tt_ss=4c2b6189c8b6b1d869aa4bae21ddbccd; sid_tt=1abcf038195625c4cb7a967baae3c262; sessionid=1abcf038195625c4cb7a967baae3c262; sessionid_ss=1abcf038195625c4cb7a967baae3c262; session_tlb_tag=sttt%7C19%7CGrzwOBlWJcTLepZ7quPCYv_________S58FRf9lRnOpjKOQU9ahLO6dY8HpvprFZstZwv0Y7vdk%3D; is_staff_user=false; has_biz_token=false; store-region=cn-hb; store-region-src=uid; ticket_guard_has_set_public_key=1"
    }

    sign_result = generate_signatures(
        surl=url,
        params=params,
        devices=devices,
        data=raw_body,
        common=None,
        header=headers,
        lanusk=""
    )
    pprint(sign_result)

    # ---------- 5. 发送请求 ----------
    response = requests.post(
        url=sign_result['signed_url'],
        headers=sign_result['headers'],
        data=raw_body            # ← 同样传字典
    )
    return response


# ---------- 使用示例 ----------
if __name__ == '__main__':
    # 请将你抓包得到的原始表单键值对填入此处（不要压缩，不要JSON）
    RAW_BODY = {
        "user_id": "664563206062128",
        "sec_user_id": "MS4wLjABAAAAF629Jklod09-NTjMNRUAI-s2z2fLwc_uTnrLfaRkRz8",
        "author_id": "",
        "author_open_id": "",
        "sec_author_id": "",
        "promotion_ids": "3829297826026881302",
        "item_id": "",
        "enter_from": "xtab_homepage",
        "meta_param": "{\"small_video_id\":\"\",\"entrance_info\":\"{\\\"promotion_id\\\":\\\"3829297826026881302\\\",\\\"carrier_source\\\":\\\"xtab_homepage\\\",\\\"product_source_page\\\":\\\"xtab_homepage\\\",\\\"module_label\\\":\\\"guess_you_like_product\\\",\\\"display_rank\\\":0,\\\"is_activity\\\":\\\"0\\\",\\\"ecom_entrance_form\\\":\\\"guess_you_like\\\",\\\"recommend_info\\\":\\\"{\\\\\\\"mcs_s\\\\\\\":0,\\\\\\\"gover_labels_enable\\\\\\\":\\\\\\\"843950873081776\\\\\\\",\\\\\\\"pv_14d\\\\\\\":0,\\\\\\\"store\\\\\\\":{},\\\\\\\"sub_req_id\\\\\\\":\\\\\\\"B2BAB\\\\\\\",\\\\\\\"rt\\\\\\\":0,\\\\\\\"tab\\\\\\\":0,\\\\\\\"prd\\\\\\\":{\\\\\\\"gr_sid\\\\\\\":-1,\\\\\\\"lctg\\\\\\\":25410,\\\\\\\"rcascade_gmv\\\\\\\":\\\\\\\"0.000000\\\\\\\",\\\\\\\"trig\\\\\\\":\\\\\\\"\\\\\\\",\\\\\\\"pccr_mean\\\\\\\":0.02868035,\\\\\\\"rsn\\\\\\\":\\\\\\\"viking_ecom_center_coupon_recall:185:0.846780,ecom_center_last_impr_div_recall:56:0.579118,viking_ecom_center_guess_u_like_bigneg_recall:271:0.376937,vk_nouid:20:0.551666,vk_gul:21:0.697876\\\\\\\",\\\\\\\"in_14d_ctg1\\\\\\\":0,\\\\\\\"ecom_center_boost_bitmap\\\\\\\":2305843009213962624,\\\\\\\"rbst\\\\\\\":\\\\\\\"1.000000\\\\\\\",\\\\\\\"in_30d_ctg1\\\\\\\":0,\\\\\\\"in_180d_lctg\\\\\\\":0,\\\\\\\"rp_click\\\\\\\":0.021946821361780167,\\\\\\\"in_180d_ctg1\\\\\\\":0,\\\\\\\"in_30d_lctg\\\\\\\":0,\\\\\\\"in_14d_lctg\\\\\\\":0,\\\\\\\"act\\\\\\\":0,\\\\\\\"rp_cascade\\\\\\\":0.0976833701133728,\\\\\\\"rp_order\\\\\\\":0.05455142259597778,\\\\\\\"impr\\\\\\\":28,\\\\\\\"bst\\\\\\\":\\\\\\\"1.000000\\\\\\\",\\\\\\\"be_bst\\\\\\\":\\\\\\\"1.000000\\\\\\\",\\\\\\\"is_exchange\\\\\\\":\\\\\\\"0\\\\\\\",\\\\\\\"cid\\\\\\\":0,\\\\\\\"dprice\\\\\\\":900,\\\\\\\"exchange_status\\\\\\\":0,\\\\\\\"app_punish_1128_mask_part1\\\\\\\":\\\\\\\"0\\\\\\\",\\\\\\\"app_punish_1128_mask_part2\\\\\\\":\\\\\\\"0\\\\\\\",\\\\\\\"expid\\\\\\\":\\\\\\\"0\\\\\\\",\\\\\\\"brand\\\\\\\":0,\\\\\\\"rcascade_ctcvr\\\\\\\":\\\\\\\"0.000000\\\\\\\",\\\\\\\"new\\\\\\\":1,\\\\\\\"rlt_gid\\\\\\\":0,\\\\\\\"fprice\\\\\\\":700,\\\\\\\"thr_new\\\\\\\":1,\\\\\\\"u_exit_ts\\\\\\\":\\\\\\\"0\\\\\\\",\\\\\\\"u_exit_prob\\\\\\\":\\\\\\\"0.0\\\\\\\",\\\\\\\"price_comp\\\\\\\":-1,\\\\\\\"qversion\\\\\\\":1701467580826386729,\\\\\\\"ai_ctg\\\\\\\":20048,\\\\\\\"ori_cu\\\\\\\":\\\\\\\"292593.297602\\\\\\\",\\\\\\\"price_comp_v2\\\\\\\":-1,\\\\\\\"kgplv\\\\\\\":2,\\\\\\\"14d_lctg\\\\\\\":0,\\\\\\\"pr_cmp_v3_rt\\\\\\\":0,\\\\\\\"pr_cmp_v3\\\\\\\":-1,\\\\\\\"ai_lctg\\\\\\\":25410,\\\\\\\"pr_cmp_priority\\\\\\\":-1,\\\\\\\"pr_cmp_outer_mix\\\\\\\":-1,\\\\\\\"rcvr\\\\\\\":\\\\\\\"0.069824\\\\\\\",\\\\\\\"rctr\\\\\\\":\\\\\\\"0.006615\\\\\\\",\\\\\\\"order_good\\\\\\\":\\\\\\\"0.000003\\\\\\\",\\\\\\\"order_high\\\\\\\":\\\\\\\"0.000003\\\\\\\",\\\\\\\"pr_cmp_outer\\\\\\\":-1,\\\\\\\"pname\\\\\\\":\\\\\\\"xtab_homepage\\\\\\\",\\\\\\\"idx\\\\\\\":6,\\\\\\\"white_simid\\\\\\\":\\\\\\\"\\\\\\\",\\\\\\\"prd_clk\\\\\\\":\\\\\\\"0.017442\\\\\\\",\\\\\\\"pnum\\\\\\\":\\\\\\\"2\\\\\\\",\\\\\\\"ori_ctr\\\\\\\":\\\\\\\"0.017442\\\\\\\",\\\\\\\"pccr\\\\\\\":\\\\\\\"0.002958\\\\\\\",\\\\\\\"pbcmt\\\\\\\":\\\\\\\"0.980986\\\\\\\",\\\\\\\"pqccr\\\\\\\":\\\\\\\"0.001537\\\\\\\",\\\\\\\"tscore1\\\\\\\":\\\\\\\"0.735642\\\\\\\",\\\\\\\"pfeedback\\\\\\\":\\\\\\\"0.010209\\\\\\\",\\\\\\\"dcvr\\\\\\\":\\\\\\\"0.055926\\\\\\\",\\\\\\\"ord_sub\\\\\\\":\\\\\\\"0.014957\\\\\\\",\\\\\\\"cs_expid\\\\\\\":\\\\\\\"0\\\\\\\",\\\\\\\"ori_cvr\\\\\\\":\\\\\\\"0.014957\\\\\\\",\\\\\\\"ctg1\\\\\\\":20048,\\\\\\\"spmkt\\\\\\\":0,\\\\\\\"signal_label\\\\\\\":0,\\\\\\\"simid\\\\\\\":3829297826026881302,\\\\\\\"pred_sc\\\\\\\":\\\\\\\"292593.297602\\\\\\\",\\\\\\\"app_punish_zhili_ready\\\\\\\":true,\\\\\\\"aprice\\\\\\\":0,\\\\\\\"gover_labels\\\\\\\":0,\\\\\\\"exchange_status_exp\\\\\\\":0,\\\\\\\"rcascade_ctr\\\\\\\":\\\\\\\"0.000000\\\\\\\",\\\\\\\"pr_idx\\\\\\\":110,\\\\\\\"rprice\\\\\\\":\\\\\\\"0.910156\\\\\\\",\\\\\\\"pr_cmp_outer_mix_rt\\\\\\\":0},\\\\\\\"chnid\\\\\\\":1111868,\\\\\\\"pctx\\\\\\\":{\\\\\\\"sid\\\\\\\":0},\\\\\\\"tsv_num\\\\\\\":\\\\\\\"\\\\\\\",\\\\\\\"shop_cs\\\\\\\":{\\\\\\\"cs_s\\\\\\\":0},\\\\\\\"req_id\\\\\\\":\\\\\\\"20260826160347338BA8709E2CEFEB0222\\\\\\\",\\\\\\\"ctg_buy_interval\\\\\\\":99999999999,\\\\\\\"lctg_buy_interval\\\\\\\":99999999999,\\\\\\\"sess\\\\\\\":\\\\\\\"\\\\\\\",\\\\\\\"appid\\\\\\\":1128,\\\\\\\"gid\\\\\\\":3829297826026881302,\\\\\\\"ctxp\\\\\\\":\\\\\\\"{\\\\\\\\\\\\\\\"source\\\\\\\\\\\\\\\":\\\\\\\\\\\\\\\"homepage_top_tab\\\\\\\\\\\\\\\",\\\\\\\\\\\\\\\"enter_from\\\\\\\\\\\\\\\":\\\\\\\\\\\\\\\"homepage_top_tab\\\\\\\\\\\\\\\"}\\\\\\\",\\\\\\\"ent\\\\\\\":\\\\\\\"guess_u_like\\\\\\\",\\\\\\\"ecom_center_traffic_identity\\\\\\\":\\\\\\\"aweme:1111868:aweme_ecom_center\\\\\\\"}\\\",\\\"reason_type\\\":\\\"marketing_tag\\\",\\\"reason_name\\\":\\\"新客立减2元\\\",\\\"rec_reasons\\\":\\\"[{\\\\\\\"type\\\\\\\":38,\\\\\\\"content\\\\\\\":\\\\\\\"新客立减2元\\\\\\\",\\\\\\\"code\\\\\\\":\\\\\\\"marketing_tag_newer_deduction_shop\\\\\\\",\\\\\\\"extra\\\\\\\":{\\\\\\\"score\\\\\\\":\\\\\\\"0.7597960259497225\\\\\\\",\\\\\\\"product_tag\\\\\\\":\\\\\\\"{\\\\\\\\\\\\\\\"credit\\\\\\\\\\\\\\\":\\\\\\\\\\\\\\\"200\\\\\\\\\\\\\\\",\\\\\\\\\\\\\\\"credit_type\\\\\\\\\\\\\\\":\\\\\\\\\\\\\\\"2\\\\\\\\\\\\\\\",\\\\\\\\\\\\\\\"tag_code\\\\\\\\\\\\\\\":\\\\\\\\\\\\\\\"newer_deduction_shop\\\\\\\\\\\\\\\",\\\\\\\\\\\\\\\"tag_type\\\\\\\\\\\\\\\":\\\\\\\\\\\\\\\"marketing_tag\\\\\\\\\\\\\\\",\\\\\\\\\\\\\\\"product_id\\\\\\\\\\\\\\\":\\\\\\\\\\\\\\\"3829297826026881302\\\\\\\\\\\\\\\"}\\\\\\\",\\\\\\\"activity_id\\\\\\\":\\\\\\\"7675018209510637851\\\\\\\"}}]\\\",\\\"statistic_info\\\":\\\"{\\\\\\\"type\\\\\\\":\\\\\\\"0\\\\\\\",\\\\\\\"content\\\\\\\":\\\\\\\"已售500+件\\\\\\\"}\\\",\\\"request_id\\\":\\\"20260826160347338BA8709E2CEFEB0222\\\",\\\"source_method\\\":\\\"guess_you_like\\\",\\\"label_name\\\":\\\"\\\",\\\"is_live_product\\\":0,\\\"price_info\\\":{\\\"show_sku_id\\\":\\\"3693044568601602\\\",\\\"show_price_type\\\":\\\"min_price\\\",\\\"show_price\\\":1,\\\"type_text\\\":\\\"新人价\\\",\\\"type\\\":32,\\\"original_price\\\":2700,\\\"market_price\\\":0,\\\"max_price\\\":0,\\\"min_price\\\":1},\\\"head_pic_type\\\":\\\"default\\\",\\\"title_type\\\":\\\"\\\",\\\"previous_page\\\":\\\"homepage_top_tab\\\",\\\"outflow_order\\\":9,\\\"click_order\\\":9,\\\"resource_id\\\":\\\"\\\",\\\"is_other_channel\\\":\\\"\\\",\\\"label_info\\\":\\\"\\\",\\\"is_instant_rec_card\\\":\\\"0\\\",\\\"is_product_detail_callback\\\":\\\"0\\\",\\\"price_type\\\":\\\"新人价\\\",\\\"discount_activity_id\\\":\\\"\\\",\\\"discount_activity_type\\\":\\\"\\\",\\\"discount_label_info\\\":\\\":\\\",\\\"sold_num\\\":\\\"\\\",\\\"tab_id\\\":\\\"0\\\",\\\"tab_name\\\":\\\"tab_recommend\\\",\\\"tab_order\\\":\\\"0\\\",\\\"is_frame_card\\\":0,\\\"prod_smart_pic_type\\\":\\\"\\\",\\\"prod_pic_type\\\":\\\"11_pic\\\",\\\"bigsale_border_template_id\\\":\\\"\\\",\\\"with_carousel_images\\\":\\\"0\\\",\\\"subsidy_type\\\":\\\"\\\",\\\"ecom_scene_id\\\":\\\"1099,1031\\\",\\\"ecom_group_type\\\":\\\"\\\",\\\"search_params\\\":\\\"\\\",\\\"card_status\\\":\\\"\\\"}\",\"market_address\":\"{\\\"address_detail\\\":\\\"{\\\\\\\"address_list\\\\\\\":[],\\\\\\\"error_code\\\\\\\":0}\\\"}\"}",
        "width": "1080",
        "height": "1080",
        "rank_id": "",
        "use_new_price": "1",
        "gps_on": "0",
        "product_id": "",
        "creative_id": "",
        "promotion_id": "",
        "bff_type": "1",
        "ui_params": "{\"bff_snapshot_switch\":false,\"carrier_source\":\"xtab_homepage\",\"channel_id\":\"\",\"channel_type\":0,\"client_abs\":\"{\\\"iesec_new_goods_detail_edition\\\":6,\\\"iesec_detail_head_search_plan\\\":2,\\\"iesec_goods_detail_image_tab_optimize\\\":0,\\\"iesec_goods_detail_optimize\\\":7,\\\"need_adapt_addr\\\":1,\\\"iesec_saas_balance_exchange\\\":0,\\\"iesec_header_style_ab\\\":3,\\\"iesec_detail_header_size_ab_v2\\\":0,\\\"iesec_header_category_b\\\":\\\"{\\\\\\\"category\\\\\\\":[[],[21028,21235,20152,21503,21509,21515,20853,20873,20867,20739,20716,20743,20741],[26137,26175,26168,26135,26276,26954,26277,26806,24647,22268,21514,33283,25725,22507,22505,22502,22503,22497,20537,24572,25783,25779,25378,25382],[31174]]}\\\",\\\"iesec_header_category_scene\\\":\\\"{\\\\\\\"category\\\\\\\":[[20009,20005,20010,20006],[],[],[]],\\\\\\\"scene\\\\\\\":[\\\\\\\"1031\\\\\\\",\\\\\\\"1004\\\\\\\",\\\\\\\"1003\\\\\\\",\\\\\\\"1094\\\\\\\"]}\\\",\\\"iesec_ad_brand_popup\\\":2,\\\"iesec_pdp_replay_ui_opt\\\":0,\\\"iesec_aweme_tab_mall\\\":1,\\\"iesec_pdp_slice_gecko\\\":\\\"1\\\",\\\"iesec_saas_live_replay\\\":0,\\\"iesec_saas_shop_recommend\\\":0,\\\"iesec_pdp_bff_optimize\\\":1,\\\"iesec_kol_video_evaluation_detail\\\":1,\\\"iesec_pdp_find_same_opt\\\":2,\\\"iesec_ecom_pdp_video_opt\\\":1,\\\"iesec_ecom_live_list_ab\\\":0,\\\"iesec_auto_coupon_opt_ab\\\":1,\\\"iesec_chunk_not_include_service_panel\\\":false,\\\"detail_first_render_upload_opt\\\":false,\\\"detail_first_render_download_opt\\\":false,\\\"iesec_pdp_top_nav_slice\\\":0,\\\"iesec_pdp_bottom_nav_slice\\\":0,\\\"iesec_pdp_new_style_top\\\":0,\\\"iesec_pdp_new_style_bottom\\\":0,\\\"iesec_ecom_pdp_update_exp\\\":0,\\\"iesec_slice_fit_width\\\":\\\"false\\\",\\\"iesec_pdp_gallery_buy\\\":2,\\\"iesec_half_pdp_style\\\":0,\\\"iesec_half_pdp_head_has_comment\\\":0,\\\"iesec_half_pdp_title_single_line\\\":0,\\\"pdp_drill_client_exp\\\":false,\\\"iesec_pdp_new_large_font_mode\\\":1,\\\"ec_pdp_head_view_async_scroll\\\":0,\\\"iesec_saas_shop_comment\\\":\\\"\\\",\\\"iesec_saas_pdp_search\\\":\\\"\\\",\\\"debug_flag\\\":\\\"\\\"}\",\"cover_img\":\"https://p11.ecombdimg.com/img/ecom-shop-material/jpeg_m_59f7055716b33762ae41324ca5366a4e_sx_91158_www800-800~tplv-5mmsx3fupr-re_cp:500:0:q80.heic?scene_tag\\u003dProductCover_more\\u0026use_image_sr\\u003d1\",\"ecom_entrance_form\":\"guess_you_like\",\"enter_method\":\"\",\"entrance_info\":\"{\\\"promotion_id\\\":\\\"3829297826026881302\\\",\\\"carrier_source\\\":\\\"xtab_homepage\\\",\\\"product_source_page\\\":\\\"xtab_homepage\\\",\\\"module_label\\\":\\\"guess_you_like_product\\\",\\\"display_rank\\\":0,\\\"is_activity\\\":\\\"0\\\",\\\"ecom_entrance_form\\\":\\\"guess_you_like\\\",\\\"recommend_info\\\":\\\"{\\\\\\\"mcs_s\\\\\\\":0,\\\\\\\"gover_labels_enable\\\\\\\":\\\\\\\"843950873081776\\\\\\\",\\\\\\\"pv_14d\\\\\\\":0,\\\\\\\"store\\\\\\\":{},\\\\\\\"sub_req_id\\\\\\\":\\\\\\\"B2BAB\\\\\\\",\\\\\\\"rt\\\\\\\":0,\\\\\\\"tab\\\\\\\":0,\\\\\\\"prd\\\\\\\":{\\\\\\\"gr_sid\\\\\\\":-1,\\\\\\\"lctg\\\\\\\":25410,\\\\\\\"rcascade_gmv\\\\\\\":\\\\\\\"0.000000\\\\\\\",\\\\\\\"trig\\\\\\\":\\\\\\\"\\\\\\\",\\\\\\\"pccr_mean\\\\\\\":0.02868035,\\\\\\\"rsn\\\\\\\":\\\\\\\"viking_ecom_center_coupon_recall:185:0.846780,ecom_center_last_impr_div_recall:56:0.579118,viking_ecom_center_guess_u_like_bigneg_recall:271:0.376937,vk_nouid:20:0.551666,vk_gul:21:0.697876\\\\\\\",\\\\\\\"in_14d_ctg1\\\\\\\":0,\\\\\\\"ecom_center_boost_bitmap\\\\\\\":2305843009213962624,\\\\\\\"rbst\\\\\\\":\\\\\\\"1.000000\\\\\\\",\\\\\\\"in_30d_ctg1\\\\\\\":0,\\\\\\\"in_180d_lctg\\\\\\\":0,\\\\\\\"rp_click\\\\\\\":0.021946821361780167,\\\\\\\"in_180d_ctg1\\\\\\\":0,\\\\\\\"in_30d_lctg\\\\\\\":0,\\\\\\\"in_14d_lctg\\\\\\\":0,\\\\\\\"act\\\\\\\":0,\\\\\\\"rp_cascade\\\\\\\":0.0976833701133728,\\\\\\\"rp_order\\\\\\\":0.05455142259597778,\\\\\\\"impr\\\\\\\":28,\\\\\\\"bst\\\\\\\":\\\\\\\"1.000000\\\\\\\",\\\\\\\"be_bst\\\\\\\":\\\\\\\"1.000000\\\\\\\",\\\\\\\"is_exchange\\\\\\\":\\\\\\\"0\\\\\\\",\\\\\\\"cid\\\\\\\":0,\\\\\\\"dprice\\\\\\\":900,\\\\\\\"exchange_status\\\\\\\":0,\\\\\\\"app_punish_1128_mask_part1\\\\\\\":\\\\\\\"0\\\\\\\",\\\\\\\"app_punish_1128_mask_part2\\\\\\\":\\\\\\\"0\\\\\\\",\\\\\\\"expid\\\\\\\":\\\\\\\"0\\\\\\\",\\\\\\\"brand\\\\\\\":0,\\\\\\\"rcascade_ctcvr\\\\\\\":\\\\\\\"0.000000\\\\\\\",\\\\\\\"new\\\\\\\":1,\\\\\\\"rlt_gid\\\\\\\":0,\\\\\\\"fprice\\\\\\\":700,\\\\\\\"thr_new\\\\\\\":1,\\\\\\\"u_exit_ts\\\\\\\":\\\\\\\"0\\\\\\\",\\\\\\\"u_exit_prob\\\\\\\":\\\\\\\"0.0\\\\\\\",\\\\\\\"price_comp\\\\\\\":-1,\\\\\\\"qversion\\\\\\\":1701467580826386729,\\\\\\\"ai_ctg\\\\\\\":20048,\\\\\\\"ori_cu\\\\\\\":\\\\\\\"292593.297602\\\\\\\",\\\\\\\"price_comp_v2\\\\\\\":-1,\\\\\\\"kgplv\\\\\\\":2,\\\\\\\"14d_lctg\\\\\\\":0,\\\\\\\"pr_cmp_v3_rt\\\\\\\":0,\\\\\\\"pr_cmp_v3\\\\\\\":-1,\\\\\\\"ai_lctg\\\\\\\":25410,\\\\\\\"pr_cmp_priority\\\\\\\":-1,\\\\\\\"pr_cmp_outer_mix\\\\\\\":-1,\\\\\\\"rcvr\\\\\\\":\\\\\\\"0.069824\\\\\\\",\\\\\\\"rctr\\\\\\\":\\\\\\\"0.006615\\\\\\\",\\\\\\\"order_good\\\\\\\":\\\\\\\"0.000003\\\\\\\",\\\\\\\"order_high\\\\\\\":\\\\\\\"0.000003\\\\\\\",\\\\\\\"pr_cmp_outer\\\\\\\":-1,\\\\\\\"pname\\\\\\\":\\\\\\\"xtab_homepage\\\\\\\",\\\\\\\"idx\\\\\\\":6,\\\\\\\"white_simid\\\\\\\":\\\\\\\"\\\\\\\",\\\\\\\"prd_clk\\\\\\\":\\\\\\\"0.017442\\\\\\\",\\\\\\\"pnum\\\\\\\":\\\\\\\"2\\\\\\\",\\\\\\\"ori_ctr\\\\\\\":\\\\\\\"0.017442\\\\\\\",\\\\\\\"pccr\\\\\\\":\\\\\\\"0.002958\\\\\\\",\\\\\\\"pbcmt\\\\\\\":\\\\\\\"0.980986\\\\\\\",\\\\\\\"pqccr\\\\\\\":\\\\\\\"0.001537\\\\\\\",\\\\\\\"tscore1\\\\\\\":\\\\\\\"0.735642\\\\\\\",\\\\\\\"pfeedback\\\\\\\":\\\\\\\"0.010209\\\\\\\",\\\\\\\"dcvr\\\\\\\":\\\\\\\"0.055926\\\\\\\",\\\\\\\"ord_sub\\\\\\\":\\\\\\\"0.014957\\\\\\\",\\\\\\\"cs_expid\\\\\\\":\\\\\\\"0\\\\\\\",\\\\\\\"ori_cvr\\\\\\\":\\\\\\\"0.014957\\\\\\\",\\\\\\\"ctg1\\\\\\\":20048,\\\\\\\"spmkt\\\\\\\":0,\\\\\\\"signal_label\\\\\\\":0,\\\\\\\"simid\\\\\\\":3829297826026881302,\\\\\\\"pred_sc\\\\\\\":\\\\\\\"292593.297602\\\\\\\",\\\\\\\"app_punish_zhili_ready\\\\\\\":true,\\\\\\\"aprice\\\\\\\":0,\\\\\\\"gover_labels\\\\\\\":0,\\\\\\\"exchange_status_exp\\\\\\\":0,\\\\\\\"rcascade_ctr\\\\\\\":\\\\\\\"0.000000\\\\\\\",\\\\\\\"pr_idx\\\\\\\":110,\\\\\\\"rprice\\\\\\\":\\\\\\\"0.910156\\\\\\\",\\\\\\\"pr_cmp_outer_mix_rt\\\\\\\":0},\\\\\\\"chnid\\\\\\\":1111868,\\\\\\\"pctx\\\\\\\":{\\\\\\\"sid\\\\\\\":0},\\\\\\\"tsv_num\\\\\\\":\\\\\\\"\\\\\\\",\\\\\\\"shop_cs\\\\\\\":{\\\\\\\"cs_s\\\\\\\":0},\\\\\\\"req_id\\\\\\\":\\\\\\\"20260826160347338BA8709E2CEFEB0222\\\\\\\",\\\\\\\"ctg_buy_interval\\\\\\\":99999999999,\\\\\\\"lctg_buy_interval\\\\\\\":99999999999,\\\\\\\"sess\\\\\\\":\\\\\\\"\\\\\\\",\\\\\\\"appid\\\\\\\":1128,\\\\\\\"gid\\\\\\\":3829297826026881302,\\\\\\\"ctxp\\\\\\\":\\\\\\\"{\\\\\\\\\\\\\\\"source\\\\\\\\\\\\\\\":\\\\\\\\\\\\\\\"homepage_top_tab\\\\\\\\\\\\\\\",\\\\\\\\\\\\\\\"enter_from\\\\\\\\\\\\\\\":\\\\\\\\\\\\\\\"homepage_top_tab\\\\\\\\\\\\\\\"}\\\\\\\",\\\\\\\"ent\\\\\\\":\\\\\\\"guess_u_like\\\\\\\",\\\\\\\"ecom_center_traffic_identity\\\\\\\":\\\\\\\"aweme:1111868:aweme_ecom_center\\\\\\\"}\\\",\\\"reason_type\\\":\\\"marketing_tag\\\",\\\"reason_name\\\":\\\"新客立减2元\\\",\\\"rec_reasons\\\":\\\"[{\\\\\\\"type\\\\\\\":38,\\\\\\\"content\\\\\\\":\\\\\\\"新客立减2元\\\\\\\",\\\\\\\"code\\\\\\\":\\\\\\\"marketing_tag_newer_deduction_shop\\\\\\\",\\\\\\\"extra\\\\\\\":{\\\\\\\"score\\\\\\\":\\\\\\\"0.7597960259497225\\\\\\\",\\\\\\\"product_tag\\\\\\\":\\\\\\\"{\\\\\\\\\\\\\\\"credit\\\\\\\\\\\\\\\":\\\\\\\\\\\\\\\"200\\\\\\\\\\\\\\\",\\\\\\\\\\\\\\\"credit_type\\\\\\\\\\\\\\\":\\\\\\\\\\\\\\\"2\\\\\\\\\\\\\\\",\\\\\\\\\\\\\\\"tag_code\\\\\\\\\\\\\\\":\\\\\\\\\\\\\\\"newer_deduction_shop\\\\\\\\\\\\\\\",\\\\\\\\\\\\\\\"tag_type\\\\\\\\\\\\\\\":\\\\\\\\\\\\\\\"marketing_tag\\\\\\\\\\\\\\\",\\\\\\\\\\\\\\\"product_id\\\\\\\\\\\\\\\":\\\\\\\\\\\\\\\"3829297826026881302\\\\\\\\\\\\\\\"}\\\\\\\",\\\\\\\"activity_id\\\\\\\":\\\\\\\"7675018209510637851\\\\\\\"}}]\\\",\\\"statistic_info\\\":\\\"{\\\\\\\"type\\\\\\\":\\\\\\\"0\\\\\\\",\\\\\\\"content\\\\\\\":\\\\\\\"已售500+件\\\\\\\"}\\\",\\\"request_id\\\":\\\"20260826160347338BA8709E2CEFEB0222\\\",\\\"source_method\\\":\\\"guess_you_like\\\",\\\"label_name\\\":\\\"\\\",\\\"is_live_product\\\":0,\\\"price_info\\\":{\\\"show_sku_id\\\":\\\"3693044568601602\\\",\\\"show_price_type\\\":\\\"min_price\\\",\\\"show_price\\\":1,\\\"type_text\\\":\\\"新人价\\\",\\\"type\\\":32,\\\"original_price\\\":2700,\\\"market_price\\\":0,\\\"max_price\\\":0,\\\"min_price\\\":1},\\\"head_pic_type\\\":\\\"default\\\",\\\"title_type\\\":\\\"\\\",\\\"previous_page\\\":\\\"homepage_top_tab\\\",\\\"outflow_order\\\":9,\\\"click_order\\\":9,\\\"resource_id\\\":\\\"\\\",\\\"is_other_channel\\\":\\\"\\\",\\\"label_info\\\":\\\"\\\",\\\"is_instant_rec_card\\\":\\\"0\\\",\\\"is_product_detail_callback\\\":\\\"0\\\",\\\"price_type\\\":\\\"新人价\\\",\\\"discount_activity_id\\\":\\\"\\\",\\\"discount_activity_type\\\":\\\"\\\",\\\"discount_label_info\\\":\\\":\\\",\\\"sold_num\\\":\\\"\\\",\\\"tab_id\\\":\\\"0\\\",\\\"tab_name\\\":\\\"tab_recommend\\\",\\\"tab_order\\\":\\\"0\\\",\\\"is_frame_card\\\":0,\\\"prod_smart_pic_type\\\":\\\"\\\",\\\"prod_pic_type\\\":\\\"11_pic\\\",\\\"bigsale_border_template_id\\\":\\\"\\\",\\\"with_carousel_images\\\":\\\"0\\\",\\\"subsidy_type\\\":\\\"\\\",\\\"ecom_scene_id\\\":\\\"1099,1031\\\",\\\"ecom_group_type\\\":\\\"\\\",\\\"search_params\\\":\\\"\\\",\\\"card_status\\\":\\\"\\\"}\",\"font_scale\":1.0,\"from_live\":false,\"from_video\":false,\"full_mode\":true,\"iesec_new_goods_detail_edition\":6,\"header_config\":\"\",\"is_auth\":\"1\",\"is_luban\":false,\"is_recommend_enable\":true,\"is_short_screen\":false,\"window_reposition\":false,\"large_font_scale\":false,\"live_room_id\":\"\",\"main_pic_scale\":1.33,\"module_label\":\"guess_you_like_product\",\"native_control_flags\":\"{\\\"share_control_times\\\":\\\"0\\\"}\",\"page_id\":\"\",\"height_percent\":0,\"pdp_frequency_control\":\"{}\",\"pdp_session_id\":\"66c21b39-189e-43ff-8405-a05022bac2f4\",\"product_id\":\"\",\"product_pre_info\":\"{\\\"category\\\":[1000009092,1000009144,1000010119,0],\\\"guide_pic_34_url\\\":\\\"https://p3-aio.ecombdimg.com/obj/ecom-shop-material/jpeg_m_59be8bce1113a4908b27803d2631a5d8_sx_165929_www600-800\\\",\\\"half_pdp_optimize_style\\\":0,\\\"is_ab_match\\\":0,\\\"main_pic_11_url\\\":\\\"https://p9-aio.ecombdimg.com/obj/ecom-shop-material/jpeg_m_59f7055716b33762ae41324ca5366a4e_sx_91158_www800-800\\\",\\\"main_pic_34_count\\\":5,\\\"main_pic_34_url\\\":\\\"https://p3-aio.ecombdimg.com/obj/ecom-shop-material/jpeg_m_59be8bce1113a4908b27803d2631a5d8_sx_165929_www600-800\\\",\\\"main_pic_scale\\\":1.33,\\\"main_pic_url\\\":\\\"https://p11.ecombdimg.com/img/ecom-shop-material/jpeg_m_59f7055716b33762ae41324ca5366a4e_sx_91158_www800-800~tplv-5mmsx3fupr-re_cp:500:0:q80.heic?scene_tag\\\\u003dProductCover_more\\\\u0026use_image_sr\\\\u003d1\\\\u0026use_image_sr\\\\u003d1\\\"}\",\"promotion_id\":\"3829297826026881302\",\"request_additions\":\"{\\\"sec_author_id\\\":\\\"\\\",\\\"enter_from\\\":\\\"xtab_homepage\\\",\\\"rank_id\\\":\\\"\\\",\\\"specified_coupon\\\":\\\"\\\",\\\"ecom_scene_id\\\":\\\"1099,1031\\\"}\",\"show_sku_panel\":0,\"sku_switch\":\"0\",\"source_btm_token\":\"a1.b1923.c9582.d6555_i10.e31552c85-c502-4f36-84c3-614440d0dccb\",\"source_method\":\"guess_you_like\",\"source_page\":\"xtab_homepage\",\"three_d_log_data\":\"\",\"useful_screen_width\":360,\"v3_events_additions\":\"{}\"}",
        "user_avatar_shrink": "144_144",
        "goods_header_shrink": "1080_1080",
        "goods_comment_shrink": "507_507",
        "shop_avatar_shrink": "111_111",
        "common_large_shrink": "3240_3240",
        "ecom_scene_id": "1099,1031",
        "goods_content_shrink": "1080_-1",
        "sec_author_id": "",
        "enter_from": "xtab_homepage",
        "rank_id": "",
        "specified_coupon": "",
        "same_product_scene": "0",
        "is_preload_req": "false",
        "slice_sdk_version": "2.24",
        "channel_id": "",
        "channel_type": "0",
        "full_resp": "false"
    }

    resp = call_product_detail_stream(RAW_BODY)
    print(f"status_code: {resp.status_code}")





