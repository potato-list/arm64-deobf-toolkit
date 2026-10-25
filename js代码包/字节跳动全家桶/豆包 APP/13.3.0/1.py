import requests

headers = {
    # 'X-Argus': 'cr8Wag==',
    # 'X-Gorgon': '8404c0c90001dfe1d1a9e8b070cdba6c296bd16e861dfb112a26',
    # 'X-Helios': '2dYxTiZK9p8L8jOkNu9kk46Gy9nu7qJqAmzLOOjsHVZiEknZ',
    # 'X-Khronos': '1779875698',
    # 'X-Ladon': 'wgfgKQ==',
    # 'X-Medusa': 'db8WahklPUAwJLn783UUALCJspS7UQAN5pdrmWYbb8yVDOBtCq9m+RU/AYkDmHQBz/5XzsVqUIF0ewd3meGEufeEJrG5W63PVYbGuGpwoVbNoUvKe4eWMd/BzByHsQQVm9rTWWxnhs8i7IE96sv2T4m6VlwlwchyTZYJaW6zP1SF1m7OHX4YfgUcLWT/2Gqh8N0GzLY+SF5ihjvycqTVFQTmb3qVDZVi1I/cnM2jYEbeFhBw2VP1NK0j8K6Wpz+x1/UReg81gaaHZqc2xscGt4onF6JfG6Pk2+xvYpqlc3VZgsYCIwIGUu2ZH34ZHVPTQr7zKlKX4ytyOjn2iwwfvEPul3chm1b5l1f/+ZdW/81j',
    # 'X-Perseus': '7R777vokTjGORwOzhVjtZf67mVepzIq8x9oHoPw1ApSnn4fpctXnB5s/OraneBqBJjfiLNdD/cUxlcNXLX0fa6k+LwKLdQDGLteMpsE0NsEC3jlZTmxkW/rVMnbP1+OhdaISqslCZLECBTmsFCoDfTWCQK8luYYrZgznk2AfQjSj0t/dOzCqq4jWbkGVfkLfcas5VMUbPT6WPIor492aCSX4qYW/aHHqnw6rxOflPvyx9ifwxmNIiqgI44RRI2ne6NxuVNBSCylrGAyg/bSj/Xhx8aoNnxVwtwWaS/VFPUPiS3h8zeZsrYK5RAPG61oczBlj4Pc87ZXD+XQtpYj47CVuwrljrElwbg2wqpugAG2Wx3931zk7tSFY030YAM9wUSDnhhVZgJlRcMxF8Y8ye6CjnZ/YErN1RrnWNNDz2joIFYctedaDaeejGkxUidlWbbSaretDvohnzhMBSPuB0q+IAUNbrjOmteYBj9f2TcdRLusVYt6XRjRKoGHEqE/+a1M6gBaNRHIbPQMryhKdB/E7zYGbK3D+VxfYZOxKQQpg/6sdYJAzlr/zonVObWIxjjw7W21lfr8ZYSq2dkUbOonnbACPE61SXU5gSac/l22AZTwmwwSYVM6zncFoLqTbAGfiTc+tRQ1D4Uh3TzaU/t6K3KTBS9owzo9UpU2HS7MM6dsblo2hJOjl6yhf8UIYmlDex/a09xXqHKEPK2ozz6nxQ0MwxsTJhd4WDENFkfNh2dPnpOIduC9KtJZycy9jOjlfrKmlbrndD/kPDt21tvl4/TAj2E7ZvrKkFT/YLiSMOjsDMpopdSf7EvxTBIyWuj3LfN/+2uy+jxZNF/UbrX2H1AKRt8LWl+dcN26BmilZ6Sek+/rAZZVuGXV7bi88jcg1FW5V4CdM426CqeZW',

}

params = {
    'sdk_version': '1',
    'update_version_code': '13030040',
    'os': 'Android',
    'os_api': '33',
    'device_model': 'SM-G780G',
    'device_id': '2139030414972521',
    'device_brand': 'samsung',
    'tt_data': 'a',
    'version_code': '13030001',
    'channel': 'huawei_482431_64',
    'device_platform': 'android',
    'aid': '482431',
}

response = requests.get('https://mon.zijieapi.com/monitor/collect/batch/', params=params)
print(response.text)
print(response)
