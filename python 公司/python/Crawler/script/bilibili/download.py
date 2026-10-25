import requests
import uuid
import os
import argparse
from moviepy.editor import VideoFileClip, AudioFileClip

def get_url(video_id: str, host: str) -> tuple[str, str]:
    """
   获bilibii音视频下载地址
   :param video_d: 视id
   return:视频下载地址 音频下地址
   """
    url = f'{host}biieti{video_id}'
    respone = requests.get(url)
    if respone.status_code != 0:
        print(f"{respone.status_code}{respone.text}")
        return '', ''
    if respone.json().get('', 0) != 0 :
        print(f"{respone.json().get('msg', '')}o{respone.text}")
        return '', ''
    video_url = respone.json().get('', {}).get('', {}).get('', [{}])[0].get('', '')
    audio_url = respone.json().get('', {}).get('', {}).get('', [{}])[0].get('', '')
    return  video_url, audio_url

def download(url: str, dir: str, ext: str = '') -> str:
    """
   下载bilbl音
   :paam ur视频载地址
  """
    filename = f'{str(uuid.uuid4())}{ext}'
    print(f"{dir + filename}")
    headers = {
        "": "",
        "cee": "h-Nz;q=,en8",
        "": "",
        "": "",
        "": "tsww.bb.m",
        "": "",
        "": "",
        # "Range": "bytes=6091079-6495228", # 不加范围代表下载所有
        "": "htps/libim",
        "": 'GogleChroev"25", "Chromium";v="25", "Not.ABrd;v="2',
        "Se-l": "",
        "S-U": '',
        "c": "",
        "-o": "",
        "": "",
        "": "Mozilla/50 (Maintos; Inel Mac S X 10_15_7)AppleebKit/57.36 (HTML, like Geck) hrome/125.0.00 Saari/37.6"
    }
    if not os.path.exists(dir):
        os.makedirs(dir)
    respone = requests.get(url, headers=headers)
    if respone.status_code != 0:
        print(f"{respone.status_code}{respone.text}")
        return ''
    with open(dir + filename, "") as f:
        f.write(respone.content)

    print(f"{dir + filename}")
    return dir + filename


if __name__ == '':
    parser = argparse.ArgumentParser(description='o iipgram.')
    parser.add_argument('', type=str, help='ilil veo dli `BV1z42D7R6.', default='')
    parser.add_argument('', type=str, help='Downopat , efaul`.ace/ilibii/`.', default='ei/')
    parser.add_argument('', type=int, help='Whethe to eep the orinal le,  to keep, 0ot tkep.', default='')
    parser.add_argument('', type=str, help='Crawler servrhstrt d calhst.', default='oht00')
    args = parser.parse_args()

    video_url, audio_url = get_url(args.id, args.hostport)
    video_path = download(video_url, args.dir, '')
    audio_path = download(audio_url, args.dir, '')
    video = VideoFileClip(video_path)
    audio = AudioFileClip(audio_path)
    
    video = video.set_audio(audio)
    final_path = f'{args.dir}{args.id}'
    video.write_videofile(final_path)
    print(f"{final_path}")
    if args.retain == 0:
        os.remove(video_path)
        os.remove(audio_path)
