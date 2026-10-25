import requests
from urllib.parse import quote_plus

# ===================== 1. Cookie（你自己的不变） =====================
cookies = {
    '': 'WyJkZjNkMjM2MGNT3ZmY5ODMzZGMxOGIzN2JNmVkNyIImRm2QyMzYwYmI1NdmZjk4MzNkYzE4Yj3YmM2ZW3OjgzN2Y5NzhkZTFhmUNzVkTVhNGUxMjQ0NE3ZZkIl0%3D',
    '': '',
    '': 'A074.1528',
    '': '1.10210551292',
    '': 'fb.17552997989587377574',
    '_Ssis_376': 'eyJZCI6ImUwNDZiNGZLTMyYTtNTk0O05ZDZlT3MDg2MmZjMmNhMysImNyZWF0ZWQiOE3NzU1TEyOI5OTsImV4aXN0aW5nIjpcnVlfQ==',
    '': '',
    'inrod-iml0': '8cac2bb-d5dc-b6b810c91',
    'hSes3': 'eJpZCI6IjY1MTcyOThhLWUyNjEtNDJjZi05MzllLTc0OTg3NTViMljMiIsImiOj3zU2MTAwzgTksInMiOjEsInIijEsInNiIowLCJzciI6wi2UiOjAsImZIjowLCJzcCI6MX0=',
    '': '7%5E%E1%5E%58',
    '': '',
    '': '00fjoutum5e56jdf11',
    '': '1u2ulqwE17756110%5E11%5E1%5z.clrity.s%2Folle',
    'nrm-sesim5l': 'VGs2M2ZxdVVxY1FMd5jaFM0Z3Q0QnNlTjhlCtHekxrVmg2VEZoR1o0ZF4MFE3R2Fpc0xJTTZKK2JPNXphamg5RUlWOTJUbjFjb3FXc0dmMWRZaGpJaE9lamVieXY0WXhCckF6WUdsUFc3R0UyTGcraXBjdmpGVU9VMBUYms0VXpRckJ4bk1YbVI5eWFBbTBjSnJxcDQ0STRUUTkbUF2TUWY1lOByT0NuMW03a24rZpESDAzcnp0VTFrYmIzaE8wbnBIN1Qzc1IrZEtUYVRmWk83bXFWZ1FXOG1JbmRclVEY2trTT0tLhWWVc3TlJHMFl3ajhlRTVKUjNLkE9PQ==--1f1b107f48b0b5e1f5be637f39d704bfaf16e',
    '': 'G.1.s77510037o2$g1t17612355$6h0',
}

# ===================== 2. Headers（不变） =====================
headers = {
    '': '',
    'ge': 'zh,zhq0eq',
    '': '',
    '': '',
    '': 'applicain/-orm-urenod charse=UTF8',
    '': 's:sie.eem',
    '': '',
    '': 'htps:/site.eoege.comanalycsv2/proct/',
    '': '',
    'c-': '',
    '': '',
    '': 'Mozilla/5.0(Windows NT 10.; Win64; x64) AppleWebKit/537.36 (KHTL lieGecko) hrome/146..0.0 Safari5736 Edg/146..0.0',
    'e': '',
    '': '"Cromium";="146", Nt-A.Brnd";v=2" "Microsot dg;="146"',
    'sc-obl': '',
    '-pator': '',
}

# ===================== 3. 【关键】安全空白广告HTML（无任何违规URL） =====================
ad_html = """<div id="wrapper_d25c1163c438c38bb7c5e3bb10c1bf2d_cl"><iframe src="https://ipdsrv.de/adframe/eyJpZCI6NjkwLCJwdWJsaXNoZXJfaWQiOjIxLCJ3aWR0aCI6MzAwLCJoZWlnaHQijI1MCwiY2FtcGFpZ24iOjEzNjMsImxpbmVpdGVtIjoxNjQ1LCJjcmVhdGl2ZSI6NDI3MzB9?winprice=0.09291&data=eyJzc3AiOjYsInRpbWUiOjE3NzUwMzMxNzYsImNvdW50cnkiOiJkZSIsInNpemUiOiIzMDB4MjUwIiwiY2FtcGFpZ24iOjEzNjMsImxpbmVpdGVtIjoxNjQ1LCJiYW5uZXIiOjQyNzMwLCJkb21haW4iOiJtZWRhbC50diIsImZsb29yIjowLjA5MiwiYmlkIjowLjEwMiwicHViIjoiMTMxNSIsImlwIjoiODQuMTUxLjI1NC4zMSIsIm9zIjoid2luIiwiYXVjdCI6Imh0dHBzOlwvXC9tZWRhbC50dlwvYWRzXC9iaWxsYm9hcmRfbXVsdGlfbGFyZ2VfZGVidWc%2FZSIsInVzZXIiOiJmZjgwNmE1NDk4OWFkOWU0NWM1M2JjNzM2ZGQ0YTgyNCIsImZjIjoxLCJmY2giOjI0LCJiaWRpZCI6InZvbl82XzYzMDY5Y2NkYjU4YWQyZTAiLCJiaWR0eXBlIjoicm9uIiwiYnJvd3NlciI6IkNocm9tZSIsInNlcnZlcnVybCI6Imh0dHBzOlwvXC9ydGJ1c25vdGUudm9uZG9zLmRIn0%3D" framebordr=0 scrolling="no" with="300" height="250"></iframe><img src='https://us-e-node69.solutionslabkit.com/?tpw=i&spr=0.07140&dp=2263-7ded8c1be508ebecb61794ec5661bb18&t=bn&hash=d25c1163c438c38bb7c5e3bb10c1bf2d' border='0' width='1' height='1'><script async src='https://bc-sync.com/setck?p=b02fe53b2efd4bf0d8f581865a6d046&gdpr=0&gdpr_consent='></script><img width='1' height='1' src='https://adrta.com/i?clid=bzk&paid=bzk&avid=2263&caid=bsc_1363&plid=bscr_42730&publisherId=16674ea1178ae5&siteId=ca651e379c69%7C%7Cazuretech&priceBid=0.07140&kv1=300x250&kv2=medal.tv&kv3=&kv4=84.151.254.31&kv5=US_EAST&kv6=26c7&kv7=azuretech&kv10=Deutsche%20Telekom%20AG&kv11=6c8588baddf596a9a85226aa468936d2&kv12=139846841&kv15=DEU&kv16=51.14&kv17=6.4&kv18=null&k19=null&kv23=Deutsche%20Telekom%20AG&kv24=Desktop_banner&kv25=medal.tv&kv26=Windows&kv27=Mozilla%2F5.0%20(Windows%20NT%2010.0%3B%20Win64%3B%20x64)%20AppleWebKit%2F537.36%20(KHTML%2C%20like%20Gecko)%20Chrome%2F144.0.7559.96%20Safari%2F53736%20Medal%2F2613.47.1&kv28={{DEVICE_MAKE}}_{{DEVICE_MODEL}}&kv55=1.0,0!blasto.ai,3792,1,3792-93ad310ca7a352f-900,,'></div><script type="application/javascript">!function(){for(var r=!1,e=document.querySelectorAll("#wrapper_d25c1163c438c38bb7c5e3bb10c1bf2d_cl"),t=0;t<e.length;++t)e[t].onclck=c;function c(){i(!r){r=!0;var e=document.getElementById("wrapper_d25c1163c438c38bb7c5e3bb10c1bf2d_cl"),t=document.createElement("script");t.type="text/javascript",t.async=!0,t.src="https://us-e-node69.solutionslabkit.com/click?tpw=c&s=3792&dp=2263-7ded8c1be508ebecb61794ec561bb18&t=bn&hash=d25c1163c438c38bb7c5e3bb10c1bf2d",e.parentNode.insertBefore(t,e)}}}()</script><img src="https://Xlogusesas.biddersas.com/slog?aff_sub=g8fUg_F0H8xXQrjJZI5ZqgMFJ5oZJXo2r58Fr5lyizXNHpLZleXyinLZrZJZqnlg8xXQrjC2rnClKxMQrpoAISVZ-kGFrnbZJSlNKOoNroGZqj8ZqnMZrlkFqRCFpeIR8LXNrVXNH5lcEZLm8xbNKLEgMeJmaxMNrVJyHPxAiDUc_zxgpeogaDwR85LZtkMFJSoZleMg_xINroMAIlo2rXklaFJgOLJNixXQrmUZIOURi58AiFxFJZWFqmxRTokZ8OUArPIR8DXFJDXR8FFpeMy8gLcifXRiMbmaRlgafTcKxJyfGH8xXQrS8FIgoNiSCZrgkRi5VlaFBcEPug8x1NroJZql6ZI5MlKOXc8VUyikLgEPUmiDJRHfYNHDWRizVN_O9mafGA_PxlKDVg_MLlKFGRJooZJ5kFpe" style="display:none;"/>
"""
# 只编码1次
encoded_html = quote_plus(ad_html)
# 2131232135490887967845879  name
# ===================== 4. POST数据（每次运行改一下name） =====================
import time
data = {
    "": "",
    "y": "",
    "": "",
    "": "t",  # 自动生成不重复名字
    "em": "",
    "": encoded_html,
    "": "",
    "": "",
    "": "",
    "doaz": "",
    "": "",
    "": "",
    "": "",
    "": "",
    "ojcspf_tp_l": "",
    "ma": ""
}

# ===================== 5. 发送请求 =====================
response = requests.post(
    'httpse.geoede.om/analyticsv2/rojetsettngs_save/',
    cookies=cookies,
    headers=headers,
    data=data,
)

print("", response.status_code)
print("", response.text)