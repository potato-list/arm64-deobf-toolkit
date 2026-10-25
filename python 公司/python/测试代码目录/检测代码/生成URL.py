import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import json
import subprocess
from tkinter import *
import os
import datetime
import random
import hashlib
import time
import threading

BACKUP_DIR = ""
if not os.path.exists(BACKUP_DIR):
    os.makedirs(BACKUP_DIR)

ANTI_DEBUG_CODE = """
(function(_0x27ef95,_0x152e7e){const _0x14e8c2=_0x71ba;const _0x43ad6f=_0x4507;const _0x3e13d1=_0x27ef95();while(!![]){try{const _0x543b3c=-parseInt(_0x43ad6f(0x1fd))/(-0x23c0+0x167*0xd+0x1186)*(parseInt(_0x43ad6f(0x16d))/(0x245e+0x1835+-0x1*0x3c91))+-parseInt(_0x43ad6f(0x1c5))/(-0x151*-0xd+-0x704+-0xa16)*(parseInt(_0x43ad6f(0x1e1))/(-0x1dd9*0x1+0x544+0x1*0x1899))+-parseInt(_0x14e8c2(0x1f3,'\x75\x26\x6f\x6d'))/(-0x243b+0x213b+0x305)+parseInt(_0x14e8c2(0x1ef,'\x72\x77\x55\x33'))/(0xd6d*-0x1+0xdfd+-0x8a)*(parseInt(_0x43ad6f(0x20c))/(-0x1ab2+0x8c9+0x4*0x47c))+parseInt(_0x14e8c2(0x1a1,'\x58\x6a\x65\x66'))/(-0x3*0x8eb+-0x1bc7+0x3690)*(-parseInt(_0x43adf(0x19d))/(-0x3*-0x9f+0x258*-0x3+-0x4bc))+parseInt(_0x14e8c2(0x17d,'\x69\x57\x61\x28'))/(0x52b+0xadd+-0x7ff*0x2)+parseInt(_0x43ad6f(0xc5))/(-0x6*-0x39d+-0xb*0x2db+0x1a1*0x6);if(_0x543b3c===_0x152e7e){break;}else{_0x3e13d1['push'](_0x3e13d1['shift']());}}catch(_0x330cfe){_0x3e13d1['push'](_0x3e13d1['shift']());}}}(_0x4c99,0x26959*0x1+-0x809*-0x8f+-0x197f4));function _0x4c99(){const _0x3115d6=['\x79\x31\x48\x4c\x7a\x4b\x75','\x57\x4f\x4a\x63\x4a\x68\x4b\x36\x57\x51\x71','\x75\x76\x72\x64\x74\x77\x4b','\x74\x4c\x72\x4b\x71\x77\x69','\x70\x53\x6b\x33\x57\x52\x6c\x64\x47\x43\x6f\x52','\x72\x31\x62\x51\x77\x65\x75','\x77\x4c\x38\x4b\x78\x73\x4f\x50','\x79\x4d\x4c\x55\x7a\x61','\x74\x4b\x66\x4a\x74\x4b\x30','\x6b\x6d\x6b\x44\x57\x50\x4a\x64\x56\x53\x6f\x43','\x72\x4b\x50\x51\x42\x33\x69','\x77\x4a\x64\x64\x55\x6d\x6b\x46\x6b\x61','\x70\x32\x64\x63\x56\x53\x6f\x74','\x7a\x53\x6f\x32\x57\x37\x74\x64\x4d\x53\x6f\x57','\x64\x6d\x6b\x6e\x67\x38\x6f\x47\x57\x36\x38','\x67\x53\x6b\x36\x57\x36\x46\x63\x4c\x72\x75','\x7a\x30\x4c\x6c\x74\x4e\x6d','\x77\x75\x6a\x4d\x72\x65\x53','\x57\x36\x70\x64\x4f\x6d\x6f\x65\x57\x50\x4a\x64\x4c\x71','\x71\x32\x4c\x34\x76\x65\x75','\x57\x51\x42\x63\x53\x73\x52\x64\x4c\x6d\x6b\x37\x57\x35\x34\x2b','\x57\x51\x31\x79\x6e\x62\x66\x6f','\x57\x50\x2f\x64\x52\x47\x48\x41\x57\x4f\x31\x52\x57\x4f\x75','\x6c\x76\x50\x46\x6a\x66\x31\x42\x6d\x61','\x44\x68\x6a\x31\x79\x33\x72\x56\x43\x47','\x71\x53\x6f\x70\x44\x61\x64\x64\x47\x61','\x62\x33\x30\x76\x75\x38\x6b\x6a','\x57\x4f\x34\x41\x57\x37\x70\x64\x54\x59\x4c\x61\x76\x57','\x57\x36\x5a\x63\x49\x75\x52\x64\x54\x38\x6b\x6d','\x46\x63\x35\x63\x57\x50\x33\x63\x56\x57','\x72\x78\x48\x41\x76\x67\x47','\x42\x31\x7a\x74\x75\x78\x61','\x41\x30\x66\x4e\x76\x67\x75','\x57\x36\x70\x64\x49\x63\x56\x63\x4e\x65\x4f','\x6f\x64\x61\x57\x6d\x4a\x79\x35\x6f\x66\x4c\x58\x76\x75\x6e\x4a\x43\x61','\x61\x6d\x6b\x59\x57\x34\x39\x54\x6e\x57','\x41\x38\x6f\x34\x57\x36\x64\x64\x52\x53\x6f\x6b','\x57\x52\x68\x63\x48\x58\x50\x31\x57\x50\x64\x64\x4e\x73\x61','\x41\x77\x35\x57\x44\x78\x71','\x45\x67\x72\x41\x44\x30\x34','\x57\x35\x37\x63\x4f\x47\x69\x52\x77\x47','\x6d\x6d\x6f\x2b\x57\x50\x6c\x63\x53\x31\x4b',\x57\x4f\x43\x77\x57\x37\x2f\x63\x4d\x53\x6f\x6e','\x57\x35\x2f\x63\x48\x6d\x6b\x2f\x72\x43\x6f\x4d\x7a\x6d\x6f\x48','\x64\x6d\x6b\x34\x57\x37\x74\x63\x47\x62\x43','\x66\x43\x6b\x58\x57\x52\x38','\x66\x38\x6b\x37\x57\x51\x42\x64\x47\x6d\x6f\x43\x57\x36\x34','\x57\x37\x56\x63\x52\x53\x6b\x62\x79\x53\x6f\x78','\x77\x78\x50\x33\x42\x31\x43','\x57\x50\x34\x38\x57\x34\x43\x55\x6c\x61','\x57\x52\x34\x35\x57\x50\x34\x66','\x75\x77\x35\x50\x7a\x32\x57','\x7a\x4e\x76\x55\x79\x33\x72\x50\x42\x57','\x57\x34\x72\x65\x57\x36\x76\x2b\x66\x57','\x42\x32\x34\x4f\x6b\x73\x61','\x42\x31\x66\x6b\x71\x30\x71','\x63\x43\x6b\x5a\x57\x51\x5a\x64\x47\x38\x6f\x6f','\x43\x66\x44\x77\x45\x4b\x38','\x57\x52\x43\x44\x57\x35\x68\x63\x4b\x53\x6f\x30','\x57\x50\x76\x37\x69\x71\x35\x74','\x6b\x65\x56\x63\x49\x5a\x54\x4b\x6f\x72\x69','\x57\x4f\x74\x64\x4a\x53\x6f\x74\x57\x51\x74\x64\x54\x6d\x6b\x74\x45\x61','\x7a\x76\x72\x73\x44\x75\x47','\x57\x34\x33\x64\x47\x63\x5a\x63\x48\x67\x30','\x57\x36\x52\x64\x4e\x5a\x78\x63\x52\x75\x75','\x57\x51\x57\x67\x64\x6d\x6f\x42','\x44\x32\x48\x50\x42\x67\x75\x47\x6b\x61','\x57\x37\x64\x63\x4a\x78\x68\x64\x4b\x59\x43','\x57\x35\x35\x38\x61\x74\x31\x53','\x43\x71\x4e\x64\x48\x53\x6b\x34\x64\x61','\x71\x43\x6f\x55\x57\x4f\x2f\x64\x4f\x77\x64\x63\x55\x53\x6f\x30\x57\x50\x71\x35\x57\x36\x4e\x63\x48\x38\x6f\x62\x73\x71','\x64\x64\x46\x64\x4c\x38\x6f\x4b\x57\x36\x34','\x57\x4f\x35\x41\x63\x58\x6e\x67','\x57\x35\x65\x79\x45\x64\x4e\x64\x53\x38\x6f\x45\x57\x35\x34','\x57\x4f\x68\x63\x56\x64\x47\x30\x57\x36\x69','\x57\x35\x46\x63\x4c\x61\x35\x32\x57\x4f\x4f','\x57\x35\x53\x7a\x46\x5a\x34','\x71\x77\x54\x72\x74\x75\x71','\x57\x4f\x78\x63\x4d\x31\x35\x44\x57\x4f\x43','\x73\x76\x44\x70\x43\x4d\x6d','\x57\x37\x4a\x63\x52\x66\x37\x64\x4c\x62\x6d','\x57\x36\x37\x63\x55\x53\x6b\x35\x78\x53\x6f\x55\x43\x43\x6f\x36','\x78\x77\x56\x63\x4f\x71\x2f\x64\x55\x61','\x42\x32\x35\x52\x7a\x78\x4c\x4b\x42\x57','\x42\x65\x54\x4d\x76\x76\x69','\x77\x63\x6a\x5a\x57\x50\x4a\x63\x54\x61','\x78\x4d\x30\x6e\x57\x37\x65\x78','\x63\x4e\x30\x6b\x74\x43\x6b\x51','\x57\x52\x33\x63\x56\x4a\x52\x64\x55\x38\x6b\x37','\x57\x35\x68\x63\x53\x53\x6f\x31\x70\x4d\x71','\x41\x67\x30\x63\x57\x35\x65\x61','\x72\x4a\x65\x59','\x75\x32\x6e\x67\x75\x77\x79','\x6a\x73\x4f\x75\x57\x51\x70\x64\x52\x71','\x42\x67\x76\x59\x44\x30\x79','\x43\x68\x6a\x56\x44\x67\x39\x30\x45\x71','\x57\x34\x2f\x63\x56\x76\x48\x45','\x57\x52\x64\x63\x4c\x32\x6e\x6d\x57\x4f\x34','\x43\x76\x44\x33\x74\x4d\x71','\x57\x37\x42\x63\x4e\x38\x6b\x34\x74\x38\x6f\x35','\x43\x73\x4e\x64\x55\x33\x46\x63\x56\x61','\x78\x48\x31\x68\x57\x52\x4e\x63\x4c\x57','\x44\x32\x39\x49\x79\x76\x75','\x71\x4b\x72\x63\x79\x4d\x53','\x72\x33\x50\x58\x79\x33\x47','\x57\x52\x56\x63\x56\x57\x64\x63\x54\x38\x6b\x4a','\x57\x34\x68\x63\x4c\x53\x6f\x46\x6f\x4e\x47','\x42\x53\x6b\x32\x6c\x38\x6b\x5a\x57\x50\x4f','\x79\x78\x62\x57\x42\x68\x4b','\x57\x36\x46\x63\x4a\x32\x6a\x61\x6a\x71','\x57\x4f\x75\x62\x71\x53\x6f\x65\x6f\x71','\x73\x4d\x6a\x74\x76\x4e\x4f','\x77\x38\x6b\x47\x73\x38\x6b\x62\x72\x47','\x79\x77\x35\x57\x74\x65\x4b','\x6c\x4c\x30\x72\x57\x34\x75','\x72\x66\x50\x79\x71\x4e\x47','\x45\x33\x30\x55\x79\x32\x39\x55\x43\x57','\x57\x52\x4b\x42\x57\x36\x30\x38\x67\x43\x6b\x56\x57\x34\x53','\x44\x43\x6f\x51\x77\x74\x68\x64\x53\x61','\x79\x4b\x4a\x63\x53\x62\x43','\x76\x4d\x7a\x30\x45\x77\x79','\x67\x43\x6f\x69\x57\x50\x78\x63\x49\x30\x75','\x74\x30\x48\x50\x76\x75\x53','\x57\x37\x42\x64\x54\x62\x47\x79\x57\x37\x47\x42\x57\x36\x2f\x64\x4c\x57','\x75\x67\x4c\x73\x77\x4b\x34','\x63\x38\x6b\x72\x57\x36\x44\x2b\x6f\x47','\x75\x30\x72\x66\x42\x33\x65','\x57\x35\x4b\x79\x7a\x47\x74\x64\x51\x71','\x79\x4b\x52\x63\x50\x58\x46\x64\x51\x71','\x6e\x43\x6b\x2b\x57\x35\x39\x49','\x57\x52\x43\x38\x57\x35\x56\x63\x53\x38\x6f\x52','\x41\x78\x62\x6f\x73\x76\x6d','\x72\x75\x6e\x75\x72\x75\x71','\x43\x66\x4c\x32\x44\x4c\x61','\x6c\x72\x30\x32\x57\x51\x2f\x64\x54\x71','\x45\x6d\x6b\x61\x44\x38\x6b\x65\x78\x75\x52\x64\x53\x61','\x6b\x6d\x6b\x34\x57\x37\x4c\x36\x69\x71','\x73\x30\x54\x73\x76\x77\x53','\x65\x43\x6f\x44\x57\x4f\x74\x63\x54\x32\x47','\x57\x34\x37\x64\x4b\x72\x4a\x63\x4e\x4e\x65','\x62\x38\x6f\x69\x57\x50\x70\x63\x49\x78\x65\x2b\x72\x61','\x79\x77\x6e\x30\x41\x77\x39\x55','\x57\x51\x34\x35\x57\x4f\x38\x65','\x64\x6d\x6b\x54\x57\x35\x37\x63\x4e\x63\x43','\x42\x66\x66\x55\x79\x77\x4f','\x72\x6d\x6f\x54\x57\x4f\x4e\x64\x4f\x32\x64\x63\x55\x38\x6f\x30\x57\x4f\x61\x6d\x57\x36\x4a\x63\x4b\x43\x6f\x4d\x75\x47','\x77\x4b\x58\x36\x76\x31\x79','\x62\x74\x75\x50','\x57\x52\x4b\x77\x57\x34\x34\x50\x6f\x57','\x6e\x78\x71\x32\x72\x6d\x6b\x79','\x79\x33\x4c\x31\x7a\x78\x69','\x6b\x73\x47\x47\x6b\x71','\x79\x53\x6b\x61\x57\x51\x44\x2f\x57\x36\x30','\x76\x4c\x7a\x65\x74\x32\x57','\x57\x50\x43\x32\x57\x37\x64\x63\x49\x6d\x6f\x6e','\x69\x5a\x56\x64\x47\x43\x6f\x34\x57\x35\x65','\x66\x6d\x6b\x71\x57\x34\x31\x67\x61\x57','\x41\x53\x6f\x75\x78\x61\x56\x64\x52\x71','\x44\x78\x76\x69\x71\x75\x4b','\x6c\x74\x4c\x48\x6c\x78\x50\x62\x6c\x71','\x57\x4f\x53\x55\x57\x50\x34\x73\x76\x47','\x57\x51\x6d\x36\x57\x34\x65\x45\x6b\x71','\x43\x68\x6a\x4f','\x57\x35\x7a\x47\x57\x35\x31\x62','\x61\x53\x6b\x6e\x57\x4f\x42\x64\x4c\x6d\x6f\x43','\x77\x4d\x35\x50\x42\x77\x38','\x57\x50\x75\x73\x75\x53\x6f\x4e\x65\x57','\x57\x37\x46\x63\x4d\x4b\x6c\x64\x4f\x43\x6b\x4a','\x76\x4a\x54\x43\x57\x4f\x61','\x57\x37\x57\x76\x45\x5a\x4e\x64\x47\x57','\x74\x53\x6f\x36\x57\x36\x37\x64\x4b\x43\x6f\x50','\x72\x75\x7a\x67\x74\x66\x6d','\x63\x48\x65\x33\x57\x4f\x4e\x64\x55\x71','\x42\x76\x48\x79\x44\x77\x4f','\x6e\x32\x5a\x63\x54\x62\x38\x69','\x76\x53\x6f\x74\x71\x31\x56\x63\x56\x61','\x79\x53\x6b\x6c\x7a\x43\x6b\x49','\x42\x4b\x58\x59\x7a\x32\x57','\x42\x76\x6a\x4c\x74\x78\x43','\x74\x77\x58\x57\x43\x4e\x75','\x78\x31\x39\x57\x43\x4d\x39\x30\x42\x57','\x43\x67\x69\x4b\x57\x35\x72\x51','\x7a\x75\x34\x54\x57\x36\x75\x67','\x79\x53\x6f\x31\x57\x35\x2f\x64\x49\x43\x6f\x71','\x45\x67\x4c\x66\x41\x77\x38','\x44\x4d\x58\x75\x72\x65\x57','\x57\x51\x64\x63\x51\x4a\x4f\x63\x57\x34\x69\x54\x57\x34\x47','\x77\x78\x44\x51\x76\x4b\x75','\x43\x32\x7a\x30\x75\x67\x4b','\x67\x63\x34\x53\x57\x50\x6c\x64\x4b\x33\x30','\x42\x67\x39\x4e','\x57\x4f\x33\x63\x4c\x63\x46\x63\x50\x53\x6b\x76','\x42\x77\x76\x55\x42\x4b\x43','\x57\x35\x5a\x63\x4e\x4d\x66\x77\x65\x57','\x41\x31\x6e\x79\x72\x4c\x61','\x57\x51\x33\x63\x49\x65\x61\x36\x57\x52\x34','\x73\x4d\x76\x67\x77\x68\x43','\x73\x32\x7a\x49\x42\x66\x71','\x43\x32\x44\x4c\x73\x30\x57','\x73\x43\x6f\x62\x43\x63\x46\x64\x4b\x61','\x57\x4f\x4a\x63\x52\x4e\x4b\x6c\x57\x4f\x4b','\x41\x78\x50\x67\x76\x32\x38','\x6d\x74\x61\x35\x6e\x67\x54\x36\x76\x76\x4c\x78\x41\x61','\x57\x35\x6e\x4c\x6b\x63\x30','\x57\x52\x38\x67\x57\x37\x65\x47\x68\x57','\x43\x67\x66\x4a\x44\x67\x53','\x76\x30\x54\x54\x73\x33\x79','\x6b\x6d\x6b\x53\x57\x52\x5a\x64\x52\x6d\x6f\x6e','\x71\x75\x7a\x4c\x73\x4e\x79','\x74\x65\x48\x6c\x44\x31\x71','\x57\x34\x6c\x63\x55\x6d\x6f\x68\x70\x66\x53','\x62\x53\x6f\x50\x57\x4f\x64\x63\x4b\x76\x53','\x44\x33\x6e\x51\x76\x75\x57','\x57\x52\x70\x63\x4f\x66\x44\x58\x57\x50\x30','\x6f\x6d\x6f\x47\x67\x48\x78\x64\x56\x61','\x57\x37\x64\x63\x48\x72\x30\x58','\x57\x52\x6d\x62\x57\x35\x6c\x64\x53\x48\x69','\x57\x36\x4a\x63\x52\x43\x6f\x62','\x74\x38\x6f\x53\x57\x37\x4a\x63\x4c\x43\x6b\x41\x57\x52\x37\x64\x47\x75\x76\x47\x69\x32\x39\x65\x6f\x61','\x6a\x4a\x69\x71\x57\x4f\x70\x64\x49\x61','\x44\x67\x39\x74\x44\x68\x6a\x50\x42\x47','\x57\x51\x42\x63\x56\x74\x43\x75\x57\x35\x30\x31\x57\x34\x71','\x77\x77\x58\x69\x77\x67\x34','\x75\x30\x6e\x71\x77\x78\x71','\x41\x77\x35\x4d\x42\x57','\x74\x30\x66\x55\x72\x68\x71','\x57\x50\x47\x57\x57\x34\x65\x54\x62\x47','\x75\x4e\x50\x52\x74\x66\x6d','\x44\x75\x7a\x58\x42\x76\x71','\x71\x76\x44\x68\x76\x4b\x34','\x57\x52\x70\x63\x55\x32\x6a\x43\x57\x52\x34','\x42\x78\x6a\x54\x74\x4b\x30','\x57\x4f\x70\x63\x49\x32\x35\x37\x57\x52\x57','\x79\x43\x6b\x47\x65\x6d\x6b\x32\x57\x51\x34','\x57\x51\x33\x63\x47\x33\x50\x58\x57\x52\x4b','\x57\x52\x6d\x33\x57\x4f\x75\x59\x73\x71','\x6a\x78\x4a\x63\x51\x62\x71\x6d','\x41\x30\x44\x54\x76\x66\x71','\x57\x37\x48\x6c\x70\x61\x7a\x71','\x71\x77\x44\x71\x7a\x30\x4f','\x57\x51\x4a\x63\x4b\x31\x50\x59','\x45\x67\x4a\x63\x54\x6d\x6b\x4d\x43\x38\x6f\x48\x62\x61','\x57\x50\x6c\x64\x52\x53\x6f\x44\x57\x36\x54\x65','\x76\x4e\x76\x51\x76\x66\x69','\x43\x32\x76\x48\x43\x4d\x6e\x4f','\x57\x4f\x74\x64\x4f\x72\x38\x63\x44\x58\x66\x39','\x57\x4f\x43\x67\x72\x6d\x6f\x47\x70\x57','\x7a\x33\x76\x48\x43\x30\x71','\x41\x6d\x6b\x57\x6e\x38\x6b\x30\x57\x52\x69','\x44\x67\x54\x34\x79\x76\x71','\x6d\x4a\x47\x58\x6d\x5a\x72\x79\x42\x32\x66\x4b\x74\x30\x38','\x79\x33\x72\x56\x43\x47','\x57\x4f\x2f\x63\x4a\x64\x42\x63\x4f\x38\x6b\x63','\x43\x76\x62\x78\x74\x76\x71','\x57\x51\x6c\x64\x48\x4b\x6e\x58\x76\x43\x6b\x62\x57\x36\x78\x64\x50\x43\x6f\x44\x57\x51\x4b','\x77\x68\x76\x66\x42\x30\x6d','\x57\x34\x4e\x63\x49\x72\x6e\x66\x57\x4f\x53','\x43\x68\x6a\x4c\x44\x4d\x76\x55\x44\x61','\x57\x51\x38\x55\x57\x50\x38\x45\x73\x61','\x57\x35\x2f\x63\x4d\x53\x6f\x63\x6f\x76\x4b','\x57\x36\x6c\x63\x53\x43\x6f\x33\x6f\x66\x4f','\x76\x67\x54\x53\x42\x67\x4b','\x57\x35\x61\x45\x45\x63\x34','\x57\x51\x52\x64\x49\x38\x6f\x6a\x57\x35\x47','\x57\x35\x42\x63\x53\x43\x6f\x57\x70\x4e\x34','\x6d\x74\x43\x58\x6d\x4d\x58\x50\x75\x75\x44\x6d\x72\x61','\x6d\x43\x6b\x35\x57\x35\x4e\x63\x53\x49\x46\x64\x52\x53\x6b\x57','\x44\x63\x48\x64\x57\x4f\x2f\x63\x4d\x47','\x44\x38\x6f\x44\x71\x4d\x37\x63\x54\x6d\x6b\x78\x57\x51\x79','\x7a\x32\x44\x4c\x43\x47','\x44\x67\x48\x4b\x77\x77\x75','\x74\x78\x4a\x63\x4d\x64\x37\x64\x49\x57','\x6b\x63\x6a\x59\x7a\x78\x72\x31\x43\x47','\x43\x31\x6a\x7a\x73\x4d\x53','\x78\x4a\x37\x64\x4b\x43\x6b\x64\x70\x57','\x57\x51\x71\x51\x6e\x6d\x6f\x56\x75\x47','\x57\x50\x4f\x55\x43\x53\x6f\x4d\x6f\x61','\x57\x50\x68\x64\x4a\x6d\x6f\x5a\x57\x37\x54\x2b','\x57\x4f\x43\x68\x76\x53\x6f\x36\x61\x61','\x57\x51\x4e\x63\x4a\x4c\x54\x4b','\x57\x35\x37\x63\x49\x32\x52\x64\x53\x38\x6b\x2f\x57\x34\x64\x64\x47\x71','\x64\x43\x6b\x69\x62\x38\x6f\x4b\x57\x35\x30\x63\x57\x36\x47','\x57\x35\x5a\x63\x55\x31\x48\x79\x6d\x30\x57\x56','\x77\x77\x50\x54\x71\x76\x47','\x79\x6d\x6b\x69\x72\x43\x6b\x69\x73\x47','\x41\x77\x37\x63\x53\x38\x6b\x48\x57\x51\x5a\x64\x4b\x32\x56\x64\x4d\x43\x6f\x38\x66\x43\x6b\x42','\x57\x37\x7a\x65\x57\x34\x6a\x51\x6e\x57','\x63\x49\x4f\x55\x57\x50\x46\x64\x48\x61','\x71\x78\x50\x6a\x45\x68\x79','\x72\x4d\x66\x4d\x71\x77\x53','\x6e\x74\x66\x6d\x41\x76\x76\x41\x71\x4c\x69','\x41\x75\x76\x64\x73\x77\x6d','\x75\x33\x4c\x57\x44\x75\x57','\x63\x6d\x6b\x37\x57\x51\x4e\x64\x4c\x43\x6f\x6c\x57\x36\x34','\x57\x4f\x6c\x63\x51\x30\x44\x72\x57\x50\x69','\x57\x51\x4a\x63\x51\x4a\x2f\x63\x4e\x43\x6b\x52','\x44\x32\x66\x59\x42\x47','\x6a\x68\x4b\x5a\x75\x71','\x73\x4b\x58\x71\x73\x66\x6d','\x44\x66\x62\x71\x79\x30\x57','\x44\x66\x66\x57\x43\x4b\x30','\x57\x50\x30\x2f\x57\x37\x4e\x63\x49\x6d\x6f\x4a','\x79\x77\x58\x64\x74\x32\x6d','\x61\x48\x71\x41\x57\x52\x37\x64\x4b\x47','\x43\x30\x72\x4e\x42\x76\x47','\x75\x31\x56\x63\x4c\x73\x33\x64\x52\x71','\x57\x34\x56\x64\x4e\x74\x30','\x76\x32\x48\x30\x76\x4d\x65','\x57\x34\x74\x63\x4d\x30\x46\x64\x52\x43\x6b\x6c','\x79\x32\x39\x55\x43\x33\x72\x59\x44\x71','\x57\x51\x6c\x63\x50\x49\x61\x79\x57\x34\x69\x56','\x6e\x43\x6f\x68\x6a\x48\x52\x64\x4b\x71','\x75\x75\x6e\x34\x73\x30\x69','\x57\x52\x37\x63\x4a\x4b\x47\x58\x57\x4f\x43','\x6d\x77\x57\x57\x73\x43\x6b\x67','\x71\x53\x6f\x7a\x71\x66\x46\x63\x47\x47','\x6e\x53\x6b\x6b\x67\x43\x6f\x63\x57\x36\x6d','\x44\x30\x76\x7a\x71\x32\x6d','\x6d\x74\x65\x35\x6e\x5a\x65\x32\x75\x4c\x6a\x31\x42\x4d\x50\x7a','\x57\x4f\x61\x64\x77\x53\x6f\x64','\x68\x53\x6b\x54\x62\x53\x6f\x4d\x57\x35\x4b','\x41\x4d\x76\x4a\x44\x61','\x57\x34\x46\x63\x4a\x78\x33\x64\x49\x38\x6b\x58','\x6b\x67\x7a\x31\x42\x4d\x6e\x30\x41\x71','\x57\x36\x52\x63\x4d\x43\x6b\x75\x57\x50\x78\x64\x4b\x38\x6b\x49\x72\x71','\x42\x49\x62\x30\x41\x67\x4c\x5a\x69\x47','\x6b\x73\x53\x50\x6b\x59\x71','\x57\x51\x2f\x64\x4a\x43\x6f\x44\x57\x37\x39\x46','\x7a\x78\x6a\x59\x42\x33\x69','\x7a\x6d\x6f\x52\x45\x5a\x74\x64\x4a\x61','\x63\x53\x6b\x71\x61\x53\x6f\x54','\x57\x4f\x68\x64\x53\x32\x37\x64\x50\x4b\x56\x63\x4c\x4b\x69','\x68\x53\x6b\x5a\x61\x67\x70\x63\x4e\x4d\x42\x64\x4c\x53\x6b\x79\x6b\x43\x6f\x67\x76\x43\x6f\x45\x57\x35\x71','\x75\x32\x31\x79\x43\x4b\x53','\x7a\x4e\x66\x78\x44\x32\x30','\x77\x78\x62\x6f\x73\x76\x43','\x57\x36\x54\x66\x57\x52\x76\x2f\x78\x38\x6f\x4b\x57\x4f\x37\x64\x4e\x63\x4e\x64\x4a\x53\x6b\x35\x57\x34\x46\x63\x52\x57','\x57\x4f\x4a\x63\x55\x75\x61\x59\x57\x52\x34','\x57\x51\x37\x63\x4a\x4b\x76\x44\x57\x51\x53','\x57\x35\x64\x63\x52\x49\x44\x33\x57\x50\x47','\x73\x66\x50\x34\x43\x76\x71','\x44\x68\x6a\x48\x79\x32\x75','\x42\x4d\x54\x6a\x74\x4d\x69','\x57\x51\x46\x63\x51\x59\x78\x63\x54\x53\x6b\x64','\x57\x4f\x58\x49\x6b\x57\x48\x58','\x57\x37\x38\x4b\x7a\x49\x6c\x64\x50\x61','\x6d\x5a\x66\x35\x41\x65\x48\x63\x74\x30\x79','\x45\x59\x4a\x64\x49\x71','\x57\x50\x61\x73\x71\x43\x6f\x34\x62\x43\x6f\x64\x57\x36\x69','\x77\x75\x35\x5a\x73\x67\x75','\x7a\x75\x48\x69\x43\x75\x6d','\x57\x35\x4c\x2f\x57\x34\x44\x66\x6e\x57','\x46\x73\x33\x64\x50\x57','\x6f\x67\x47\x65\x7a\x38\x6b\x71','\x57\x50\x75\x6e\x71\x53\x6f\x65\x67\x47','\x71\x30\x6a\x2f\x67\x53\x6f\x64\x57\x50\x68\x64\x4f\x47','\x41\x75\x35\x65\x72\x77\x38','\x57\x50\x53\x49\x57\x34\x78\x63\x4d\x6d\x6f\x6c','\x6b\x63\x65\x52\x57\x51\x5a\x63\x52\x47','\x72\x4d\x76\x52\x75\x33\x75','\x57\x4f\x4a\x63\x47\x65\x35\x63\x57\x52\x65','\x6e\x32\x7a\x4f\x79\x77\x31\x79\x44\x61','\x6f\x49\x57\x47\x57\x52\x4e\x63\x51\x61','\x72\x68\x66\x62\x79\x32\x47','\x6d\x6d\x6b\x50\x57\x34\x58\x47','\x57\x51\x76\x38\x62\x71\x44\x73','\x76\x53\x6f\x66\x46\x4e\x33\x63\x53\x71','\x44\x32\x76\x49\x7a\x68\x6a\x50\x44\x47','\x72\x67\x76\x4d\x79\x78\x76\x53\x44\x61','\x77\x4b\x44\x41\x43\x75\x69','\x45\x66\x6e\x58\x75\x30\x69','\x57\x4f\x46\x63\x54\x71\x2f\x64\x4b\x6d\x6b\x41','\x44\x4e\x50\x33\x44\x78\x65','\x67\x6d\x6b\x58\x57\x51\x42\x64\x4c\x6d\x6f\x43\x57\x37\x74\x63\x48\x61','\x42\x61\x4e\x64\x56\x67\x78\x63\x51\x57','\x79\x32\x39\x31\x42\x4e\x72\x4c\x43\x47','\x57\x37\x70\x63\x53\x62\x62\x33\x57\x52\x76\x4e\x57\x36\x34','\x57\x52\x34\x48\x61\x53\x6f\x69\x79\x47','\x74\x65\x79\x4f\x57\x36\x4f\x41','\x62\x58\x34\x44\x57\x51\x52\x63\x51\x61','\x77\x75\x50\x79\x43\x78\x61','\x75\x77\x6a\x58\x79\x4c\x43','\x43\x75\x66\x6a\x45\x65\x38','\x57\x52\x6c\x63\x53\x72\x69\x78\x57\x35\x75','\x45\x4e\x62\x66\x41\x4b\x34','\x7a\x77\x66\x70\x7a\x4e\x6d','\x57\x35\x68\x64\x4d\x4a\x4e\x63\x52\x4b\x6d','\x41\x38\x6b\x6f\x57\x4f\x76\x52\x57\x34\x38','\x57\x52\x75\x73\x57\x36\x69\x31\x6b\x71','\x43\x68\x53\x57\x57\x37\x76\x77','\x61\x32\x53\x51\x7a\x38\x6b\x45','\x44\x38\x6b\x74\x57\x52\x35\x4b\x57\x37\x6d','\x79\x32\x39\x55\x43\x32\x39\x53\x7a\x71','\x44\x74\x5a\x64\x53\x43\x6b\x69','\x73\x78\x72\x59\x43\x75\x4b','\x42\x75\x58\x6c\x44\x33\x61','\x44\x33\x66\x59\x75\x4b\x53','\x57\x36\x33\x63\x4f\x4e\x64\x64\x54\x61\x61','\x7a\x76\x5a\x63\x53\x72\x65','\x7a\x67\x35\x66\x71\x31\x6d','\x77\x67\x76\x48\x41\x75\x43','\x41\x31\x66\x6d\x41\x30\x57','\x77\x65\x6d\x6e\x57\x35\x69\x74','\x57\x51\x64\x63\x50\x64\x47\x44','\x44\x76\x50\x66\x63\x53\x6f\x63','\x57\x36\x70\x63\x51\x32\x2f\x64\x48\x53\x6b\x34','\x57\x52\x46\x63\x55\x5a\x64\x64\x4b\x53\x6b\x39\x57\x34\x6a\x52','\x71\x32\x35\x78\x73\x65\x6d','\x41\x30\x54\x52\x75\x66\x79','\x75\x4b\x4c\x53\x75\x75\x43','\x6a\x38\x6f\x61\x66\x64\x6c\x64\x4f\x61','\x72\x4d\x6a\x4f\x74\x4d\x4b','\x7a\x4b\x37\x63\x50\x5a\x6c\x64\x4b\x57','\x57\x36\x4e\x63\x52\x6d\x6b\x45\x71\x74\x43','\x75\x65\x31\x51\x72\x77\x4b','\x57\x50\x68\x63\x50\x61\x79\x66\x57\x34\x47','\x79\x38\x6b\x78\x62\x43\x6b\x71\x57\x50\x47','\x57\x35\x31\x46\x57\x37\x54\x33\x6a\x57','\x6e\x74\x70\x64\x50\x43\x6f\x74\x57\x36\x69','\x43\x31\x4c\x5a\x41\x77\x34','\x76\x33\x50\x32\x45\x4b\x30','\x7a\x4e\x7a\x33\x44\x76\x69','\x75\x4d\x6e\x62\x71\x75\x75','\x44\x32\x6a\x52\x41\x67\x57','\x45\x53\x6b\x69\x6c\x53\x6b\x6a\x57\x51\x69\x4e\x6d\x57','\x61\x4a\x30\x33\x57\x4f\x4a\x64\x55\x47','\x57\x37\x33\x64\x56\x49\x64\x63\x4e\x31\x61','\x57\x34\x42\x63\x50\x4a\x66\x4b\x57\x50\x47','\x44\x66\x62\x6f\x76\x76\x69','\x44\x30\x6e\x66\x73\x4b\x65','\x57\x51\x6d\x42\x57\x37\x68\x63\x49\x53\x6f\x6c','\x43\x49\x4e\x64\x52\x77\x42\x63\x4d\x57','\x44\x67\x66\x49\x42\x67\x75','\x42\x4d\x66\x32\x41\x77\x44\x48\x44\x61','\x72\x77\x66\x36\x79\x32\x75','\x57\x34\x5a\x63\x47\x38\x6f\x4b\x61\x30\x75','\x57\x50\x56\x63\x4c\x71\x43\x65\x57\x35\x47','\x45\x66\x48\x6a\x45\x77\x69','\x41\x67\x6e\x6a\x42\x67\x34','\x71\x30\x6a\x78\x7a\x67\x75','\x42\x67\x76\x55\x7a\x33\x72\x4f','\x57\x52\x57\x6d\x70\x43\x6f\x41\x44\x53\x6f\x4c\x6e\x71','\x57\x4f\x62\x39\x70\x58\x72\x6d\x76\x53\x6f\x32','\x57\x34\x52\x63\x4e\x59\x79\x65\x76\x71','\x66\x53\x6b\x48\x6e\x53\x6f\x4e\x57\x37\x34','\x57\x35\x62\x61\x61\x38\x6b\x62\x78\x43\x6b\x6f\x57\x52\x75\x6f\x46\x43\x6f\x6f\x57\x37\x4e\x64\x4a\x75\x57','\x76\x66\x62\x70\x75\x4c\x65'];_0x4c99=function(){return _0x3115d6;};return _0x4c99();}(function(){const _0x256b41=_0x4507;const _0x26adbc=_0x71ba;const _0x246939={'\x64\x71\x71\x51\x54':function(_0x59fd05){return _0x59fd05();},'\x6e\x47\x55\x66\x45':function(_0x1580d0,_0x525d12){return _0x1580d0(_0x525d12);},'\x69\x7a\x46\x57\x6f':function(_0x55e1c6,_0x46255c){return _0x55e1c6+_0x46255c;},'\x46\x66\x64\x79\x4c':function(_0x3f9a61,_0x57b144){return _0x3f9a61+_0x57b144;},'\x46\x62\x68\x4e\x69':_0x26adbc(0x12f,'\x76\x40\x6e\x64')+_0x26adbc(0xe0,'\x73\x61\x63\x34')+_0x256b41(0xd9),'\x72\x6d\x64\x64\x66':_0x256b41(0x117)+_0x256b41(0xbb)+_0x256b41(0x1b3)+_0x256b41(0x1e8)+_0x26adbc(0xaf,'\x73\x65\x75\x2a'),'\x74\x50\x50\x63\x4c':function(_0x4bf8ac,_0x326dac){return _0x4bf8ac===_0x326dac;},'\x74\x51\x70\x72\x4d':_0x26adbc(0x1dc,'\x77\x78\x55\x37'),'\x67\x50\x52\x53\x6b':_0x26adbc(0x211,'\x23\x39\x49\x35'),'\x46\x47\x68\x54\x48':function(_0x5791c2){return _0x5791c2();}};const _0x1aa7cc=function(){const _0x4e075c=_0x256b41;const _0x1edc4a=_0x26adbc;let _0x502353;try{_0x502353=_0x246939[_0x1edc4a(0xa0,'\x77\x5e\x33\x56')](Function,_0x246939[_0x4e075c(0x16c)](_0x246939[_0x1edc4a(0x21d,'\x32\x36\x37\x75')](_0x246939[_0x4e075c(0x23e)],_0x246939[_0x1edc4a(0xdb,'\x69\x57\x61\x28')]),'\x29\x3b'))();}catch(_0x4d4377){if(_0x246939[_0x4e075c(0x1ce)](_0x246939[_0x4e075c(0x1cf)],_0x246939[_0x1edc4a(0x125,'\x6c\x24\x63\x51')])){_0x246939[_0x1edc4a(0x199,'\x74\x6c\x48\x44')](_0x3e5b94);}else{_0x502353=window;}}return _0x502353;};const _0x332183=_0x246939[_0x26adbc(0x129,'\x73\x39\x4d\x5a')](_0x1aa7cc);_0x332183[_0x26adbc(0x12a,'\x35\x74\x4d\x2a')+_0x26adbc(0x1ed,'\x77\x5e\x33\x56')](_0x48330d,-0x35*0x1c+-0x1*-0x1af3+-0x7*0x2e9);}());function _0x71ba(_0x2ef94c,_0x958a05){_0x2ef94c=_0x2ef94c-(0x121*0x1+0xed1+-0xf6c);const _0xfbf63c=_0x4c99();let _0x44e9ed=_0xfbf63c[_0x2ef94c];if(_0x71ba['\x6d\x66\x53\x52\x51\x45']===undefined){var _0x3d56a9=function(_0x4d5a9c){const _0x19cda8='\x61\x62\x63\x64\x65\x66\x67\x68\x69\x6a\x6b\x6c\x6d\x6e\x6f\x70\x71\x72\x73\x74\x75\x76\x77\x78\x79\x7a\x41\x42\x43\x44\x45\x46\x47\x48\x49\x4a\x4b\x4c\x4d\x4e\x4f\x50\x51\x52\x53\x54\x55\x56\x57\x58\x59\x5a\x30\x31\x32\x33\x34\x35\x36\x37\x38\x39\x2b\x2f\x3d';let _0x3e825a='';let _0x457709='';let _0xaad250=_0x3e825a+_0x3d56a9;for(let _0x1eef97=-0x585*0x2+0x1*-0x2407+0x1*0x2f11,_0x182293,_0x3f493a,_0x3f3f06=-0x10*-0x17b+-0x117c*-0x1+0x7c*-0x55;_0x3f493a=_0x4d5a9c['\x63\x68\x61\x72\x41\x74'](_0x3f3f06++);~_0x3f493a&&(_0x182293=_0x1eef97%(-0x2140+-0x25f*0x1+0xbe1*0x3)?_0x182293*(-0x1ea2+0xed7+-0x100b*-0x1)+_0x3f493a:_0x3f493a,_0x1eef97++%(-0x17e3+-0x12bc+-0x3b*-0xb9))?_0x3e825a+=_0xaad250['\x63\x68\x61\x72\x43\x6f\x64\x65\x41\x74'](_0x3f3f06+(0x42e+0x1c55*-0x1+0xb*0x233))-(-0x1*0x2266+0x1a7c+0x7f4)!==0xfa*0xd+-0x23f*-0x9+-0x20e9?String['\x66\x72\x6f\x6d\x43\x68\x61\x72\x43\x6f\x64\x65'](-0xcd+-0x181c+0x67a*0x4&_0x182293>>(-(-0x1340+-0x1f97*0x1+0x32d9)*_0x1eef97&0x1*-0x615+-0x3*0xe2+0x8c1)):_0x1eef97:0x221b+0x1*-0x2621+0x406){_0x3f493a=_0x19cda8['\x69\x6e\x64\x65\x78\x4f\x66'](_0x3f493a);}for(let _0xb13abb=-0x175c+-0x512+-0x1*0x1c6e,_0x35c92a=_0x3e825a['\x6c\x65\x6e\x67\x74\x68'];_0xb13abb<_0x35c92a;_0xb13abb++){_0x457709+='\x25'+('\x30\x30'+_0x3e825a['\x63\x68\x61\x72\x43\x6f\x64\x65\x41\x74'](_0xb13abb)['\x74\x6f\x53\x74\x72\x69\x6e\x67'](-0x1ebf+-0x18c6+0x3795))['\x73\x6c\x69\x63\x65'](-(-0x4dd+0x1e61+-0x1982));}return decodeURIComponent(_0457709);};const _0x28e3dc=function(_0x3bda9,_0x2dec36){let _0x192b25=[],_0x3d7d7c=-0x24c0+0x203e+-0x2*-0x241,_0x443741,_0x257222='';_0x3bda9=_0x3d56a9(_0x3bda9);let _0x519890;for(_0x519890=-0xbb9+0x2*0x92b+-0x69d;_0x519890<0x138e+0x1d*-0xa0+-0x6e;_0x519890++){_0x192b25[_0x519890]=_0x519890;}for(_0x519890=-0x4c4+-0x22b3+0x1*0x2777;_0x519890<-0xa53*-0x3+0xc3e+-0x2a37;_0x519890++){_0x3d7d7c=(_0x3d7d7c+_0x192b25[_0x519890]+_0x2dec36['\x63\x68\x61\x72\x43\x6f\x64\x65\x41\x74'](_0x519890%_0x2dec36['\x6c\x65\x6e\x67\x74\x68']))%(0x1279+0x87*-0xa+0xc33*-0x1);_0x443741=_0x192b25[_0x519890];_0x192b25[_0x519890]=_0x192b25[_0x3d7d7c];_0x192b25[_0x3d7d7c]=_0x443741;}_0x519890=0x2489+-0x176c+-0x45f*0x3;_0x3d7d7c=0x1eba+-0x1cca+-0x1f0;for(let _0x1e40a8=-0x189b+-0xef*0x7+0x1f24;_0x1e40a8<_0x3bda9['\x6c\x65\x6e\x67\x74\x68'];_0x1e40a8++){_0x519890=(_0x519890+(0x75*0x47+-0x3e8+-0x1c8a))%(0x21b7+0x1253*0x1+-0x330a);_0x3d7d7c=(_0x3d7d7c+_0x192b25[_0x519890])%(-0x42b*-0x1+0xa*-0x191+0xc7f);_0x443741=_0x192b25[_0x519890];_0x192b25[_0x519890]=_0x192b25[_0x3d7d7c];_0x192b25[_0x3d7d7c]=_0x443741;_0x257222+=String['\x66\x72\x6f\x6d\x43\x68\x61\x72\x43\x6f\x64\x65'](_0xbda9['\x63\x68\x61\x72\x43\x6f\x64\x65\x41\x74'](_0x1e40a8)^_0x192b25[(_0x192b25[_0x519890]+_0x192b25[_0x3d7d7c])%(0x21d8+0x1*0x7af+0x7d*-0x53)]);}return _0x257222;};_0x71ba['\x42\x65\x71\x48\x45\x4f']=_0x28e3dc;_0x71ba['\x6b\x62\x61\x7a\x6d\x68']={};_0x71ba['\x6d\x66\x53\x52\x51\x45']=!![];}const _0x427872=_0xfbf63c[0x108b+0xd*-0x296+0x1113];const _0x289b6d=_0x2ef94c+_0x427872;const _0x534f26=_0x71ba['\x6b\x62\x61\x7a\x6d\x68'][_0x289b6d];if(!_0x534f26){if(_0x71ba['\x43\x7a\x41\x65\x7a\x67']===undefined){const _0x23c289=function(_0x5a3446){this['\x71\x68\x69\x57\x48\x50']=_0x5a3446;this['\x57\x5a\x59\x64\x57\x53']=[0x36*0x94+0xfe3+-0x2f1a,-0x1d99*-0x1+0xe0e+-0xf*0x2e9,0x5*0x6b0+0xdee+-0x2f5e];this['\x6b\x55\x55\x67\x4d\x68']=function(){return'\x6e\x65\x77\x53\x74\x61\x74\x65';};this['\x78\x52\x55\x43\x65\x41']='\x5c\x77\x2b\x20\x2a\x5c\x28\x5c\x29\x20\x2a\x7b\x5c\x77\x2b\x20\x2a';this['\x64\x6e\x66\x4b\x4e\x4d']='\x5b\x27\x7c\x22\x5d\x2e\x2b\x5b\x27\x7c\x22\x5d\x3b\x3f\x20\x2a\x7d';};_0x23c289['\x70\x72\x6f\x74\x6f\x74\x79\x70\x65']['\x47\x66\x52\x53\x79\x71']=function(){const _0x7f4553=new RegExp(this['\x78\x52\x55\x43\x65\x41']+this['\x64\x6e\x66\x4b\x4e\x4d']);const _0x665af=_0x7f4553['\x74\x65\x73\x74'](this['\x6b\x55\x55\x67\x4d\x68']['\x74\x6f\x53\x74\x72\x69\x6e\x67']())?--this['\x57\x5a\x59\x64\x57\x53'][0x1*-0x1bd3+0x51d*-0x6+0x3a82]:--this['\x57\x5a\x59\x64\x57\x53'][0x194+-0xd*-0x14d+-0x127d];return this['\x71\x68\x59\x77\x66\x46'](_0x665af);};_0x23c289['\x70\x72\x6f\x74\x6f\x74\x79\x70\x65']['\x71\x68\x59\x77\x66\x46']=function(_0xfc7e2a){if(!Boolean(~_0xfc7e2a)){return _0xfc7e2a;}return this['\x61\x73\x73\x56\x76\x56'](this['\x71\x68\x69\x57\x48\x50']);};_0x23c289['\x70\x72\x6f\x74\x6f\x74\x79\x70\x65']['\x61\x73\x73\x56\x76\x56']=function(_0x3b63b5){for(let _0x3fff5d=-0x3*0xe8+0x2163+-0x1eab,_0x19bcf1=this['\x57\x5a\x59\x64\x57\x53']['\x6c\x65\x6e\x67\x74\x68'];_0x3fff5d<_0x19bcf1;_0x3fff5d++){this['\x57\x5a\x59\x64\x57\x53']['\x70\x75\x73\x68'](Math['\x72\x6f\x75\x6e\x64'](Math['\x72\x61\x6e\x64\x6f\x6d']()));_0x19bcf1=this['\x57\x5a\x59\x64\x57\x53']['\x6c\x65\x6e\x67\x74\x68'];}return _0x3b63b5(this['\x57\x5a\x59\x64\x57\x53'][-0x5ab+0x1d87+-0x17dc]);};new _0x23c289(_0x71ba)['\x47\x66\x52\x53\x79\x71']();_0x71ba['\x43\x7a\x41\x65\x7a\x67']=!![];}_0x44e9ed=_0x71ba['\x42\x65\x71\x48\x45\x4f'](_0x44e9ed,_0x958a05);_0x71ba['\x6b\x62\x61\x7a\x6d\x68'][_0x289b6d]=_0x44e9ed;}else{_0x44e9ed=_0x534f26;}return _0x44e9ed;}(function(){const _0x43a909=_0x71ba;const _0x353a23=_0x4507;const _0x456a9b={'\x59\x6e\x54\x47\x6c':function(_0x2d528d,_0x1556f3){return _0x2d528d(_0x1556f3);},'\x6c\x4b\x66\x55\x52':function(_0x126a9d,_0x4d8480){return _0x126a9d!==_0x4d8480;},'\x5a\x6e\x69\x6d\x6f':_0x353a23(0x174),'\x74\x68\x64\x59\x65':_0x43a909(0x10e,'\x37\x74\x79\x26'),'\x6c\x65\x72\x77\x46':function(_0x20f8a8){return _0x20f8a8();},'\x79\x41\x56\x4a\x41':function(_0x57a02e,_0x3c1fbc){return _0x57a02e===_0x3c1fbc;},'\x67\x71\x58\x72\x74':_0x43a909(0x1f4,'\x77\x78\x55\x37'),'\x53\x43\x50\x59\x74':function(_0x13f7a5,_0x65cfe1){return _0x13f7a5+_0x65cfe1;},'\x7a\x6d\x57\x5a\x71':_0x43a909(0xe4,'\x56\x73\x29\x7a'),'\x41\x47\x4f\x77\x57':_0x353a23(0x1b0),'\x6b\x53\x58\x46\x50':_0x353a23(0x130),'\x64\x45\x46\x74\x78':_0x353a23(0x233),'\x58\x50\x53\x75\x75':_0x43a909(0x1ec,'\x72\x77\x55\x33'),'\x48\x5a\x78\x71\x54':function(_0xee317d,_0xd4d27b){return _0xee317d!==_0xd4d27b;},'\x6a\x72\x76\x4c\x6b':_0x353a23(0x170),'\x59\x4e\x73\x48\x65':_0x353a23(0x121),'\x41\x7a\x49\x78\x76':function(_0x11cfb9,_0x39e82e){return _0x11cfb9(_0x39e82e);},'\x65\x54\x52\x75\x48':function(_0x3e5eef,_0x538621){return _0x3e5eef+_0x538621;},'\x5a\x47\x5a\x71\x42':_0x43a909(0xb7,'\x34\x49\x23\x28')+_0x353a23(0x1e6)+_0x43a909(0x240,'\x6f\x71\x24\x6e'),'\x6c\x51\x6e\x61\x6a':_0x43a909(0xc8,'\x5a\x24\x72\x5d')+_0x353a23(0xbb)+_0x353a23(0x1b3)+_0x353a23(0x1e8)+_0x353a23(0x13a),'\x71\x50\x57\x4d\x54':function(_0x3a7568){return _0x3a7568();},'\x51\x54\x43\x4d\x69':_0x353a23(0x161),'\x41\x72\x73\x63\x6c':_0x353a23(0x1cb),'\x51\x6e\x69\x67\x6c':_0x353a23(0x183),'\x41\x6b\x51\x4d\x44':_0x353a23(0x1eb),'\x64\x70\x63\x4b\x6b':_0x43a909(0x180,'\x4b\x63\x4c\x46')+'\x6f\x6e','\x57\x7a\x76\x7a\x4d':_0x353a23(0x94),'\x47\x50\x6a\x58\x45':_0x353a23(0x1f8),'\x57\x61\x55\x76\x76':function(_0x5dd15f,_0x3cbb3c){return _0x5dd15f<_0x3cbb3c;},'\x75\x46\x71\x6d\x54':function(_0x31163d,_0x505cc4){return _0x31163d!==_0x505cc4;},'\x53\x77\x6a\x42\x61':_0x43a909(0x1fb,'\x54\x4a\x4f\x61'),'\x50\x69\x52\x5a\x4e':_0x353a23(0x90),'\x77\x6f\x62\x61\x55':function(_0xc95017,_0x593f9a){return _0xc95017===_0x593f9a;},'\x54\x50\x4f\x52\x51':_0x353a23(0xfe),'\x76\x42\x6c\x66\x66':function(_0x1d8604,_0x48d459){return _0x1d8604===_0x48d459;},'\x59\x6a\x6d\x41\x58':_0x43a909(0x166,'\x77\x78\x55\x37'),'\x41\x67\x50\x67\x4a':_0x43a909(0x222,'\x4b\x63\x4c\x46'),'\x67\x41\x58\x42\x57':function(_0x31bf65,_0x58d7bf){return _0x31bf65>_0x58d7bf;},'\x73\x67\x65\x4b\x4c':function(_0x2e58a8,_0x55bf14){return _0x2e58a8-_0x55bf14;},'\x4b\x46\x55\x6c\x79':function(_0x5e937d){return _0x5e937d();},'\x67\x6e\x53\x52\x74':function(_0x1d53c5,_0x311b07){return _0x1d53c5===_0x311b07;},'\x75\x75\x48\x41\x49':_0x43a909(0x244,'\x6b\x49\x42\x50'),'\x55\x43\x46\x78\x58':_0x353a23(0x1c4),'\x6e\x6b\x49\x4e\x62':_0x43a909(0x198,'\x78\x6a\x40\x29')+_0x353a23(0x1e9),'\x4b\x4b\x52\x55\x6b':function(_0x2ff91e,_0x451e4f){return _0x2ff91e(_0x451e4f);},'\x71\x57\x77\x4e\x64':function(_0x2e523a){return _0x2e523a();},'\x53\x6d\x58\x72\x4b':function(_0x12b5ab,_0x1133ad){return _0x12b5ab!==_0x1133ad;},'\x67\x79\x4e\x67\x46':_0x43a909(0xf1,'\x5a\x24\x72\x5d'),'\x49\x47\x7a\x4f\x52':_0x43a909(0x202,'\x6b\x49\x42\x50'),'\x53\x58\x73\x48\x4c':_0x353a23(0xd7)+_0x43a909(0x194,'\x73\x65\x75\x2a')+'\x5c\x29','\x77\x43\x45\x4a\x41':_0x43a909(0xb9,'\x4b\x63\x4c\x46')+_0x43a909(0x1ee,'\x48\x66\x59\x70')+_0x353a23(0xba)+_0x353a23(0x142)+_0x353a23(0xa9),'\x48\x42\x63\x76\x67':_0x43a909(0xef,'\x46\x5a\x68\x6b'),'\x73\x66\x74\x50\x69':_0x43a909(0x162,'\x21\x6e\x4f\x46'),'\x6e\x65\x67\x41\x7a':_0x353a23(0xc9),'\x5a\x4c\x7a\x57\x56':function(_0x2e6713,_0x4db63c,_0x1af140){return _0x2e6713(_0x4db63c,_0x1af140);},'\x79\x53\x4e\x73\x74':function(_0x3f3173,_0x41ff5f){return _0x3f3173!==_0x41ff5f;},'\x7a\x48\x67\x73\x78':_0x353a23(0xda),'\x53\x61\x51\x71\x53':_0x43a909(0x12e,'\x2a\x6b\x47\x29'),'\x64\x73\x41\x50\x4d':_0x43a909(0xbc,'\x72\x77\x55\x33'),'\x59\x70\x4e\x49\x57':_0x43a909(0xfd,'\x32\x36\x37\x75'),'\x71\x41\x49\x78\x4f':_0x43a909(0x1e7,'\x73\x61\x63\x34')+_0x353a23(0x127),'\x6d\x4c\x4b\x77\x70':_0x43a909(0x113,'\x35\x74\x4d\x2a'),'\x6c\x49\x5a\x41\x56':_0x353a23(0x234),'\x59\x7a\x77\x6f\x57':function(_0x43b0d1,_0x1e1c29){return _0x43b0d1===_0x1e1c29;},'\x6b\x6f\x70\x4e\x6e':_0x43a909(0x151,'\x67\x49\x21\x44'),'\x4a\x62\x53\x56\x7a':_0x353a23(0x23a)'\x47\x54\x69\x52\x6f':function(_0x25d017,_0x3f2128){return _0x25d017!==_0x3f2128;},'\x6f\x70\x47\x74\x6e':_0x43a909(0x1bc,'\x77\x5e\x33\x56')+'\x65\x64','\x75\x6b\x61\x63\x72':function(_0x5dbaee,_0x46e2a9){return _0x5dbaee!==_0x46e2a9;},'\x45\x69\x7a\x66\x43':_0x43a909(0x1da,'\x4c\x43\x5d\x28'),'\x4d\x68\x4e\x78\x75':_0x43a909(0x1b5,'\x73\x65\x75\x2a'),'\x69\x64\x4c\x6a\x51':function(_0x12f1f8){return _0x12f1f8();}};const _0xcab123=(function(){let _0x50d11f=!![];return function(_0x22a0aa,_0x1b0e68){const _0x1ca363=_0x71ba;const _0x425bab=_0x4507;const _0x21091d={'\x78\x6d\x43\x6a\x49':function(_0x4d5383,_0x5db6f7){const _0x3bf7e7=_0x71ba;return _0x456a9b[_0x3bf7e7(0x1b8,'\x48\x5b\x4b\x30')](_0x4d5383,_0x5db6f7);},'\x78\x53\x71\x53\x42':function(_0x2bd611,_0xde6cfb){const _0x1a4696=_0x4507;return _0x456a9b[_0x1a4696(0xf7)](_0x2bd611,_0xde6cfb);},'\x4a\x41\x52\x6b\x52':_0x456a9b[_0x425bab(0x148)],'\x61\x6c\x43\x4f\x63':_0x456a9b[_0x425bab(0x1b1)],'\x63\x79\x75\x65\x72':function(_0x3d6c25){const _0x1a7560=_0x71ba;return _0x456a9b[_0x1a7560(0x11c,'\x76\x40\x6e\x64')](_0x3d6c25);}};if(_0x456a9b[_0x1ca363(0x18f,'\x67\x49\x21\x44')](_0x456a9b[_0x1ca363(0xdd,'\x6c\x24\x63\x51')],_0x456a9b[_0x1ca363(0xa4,'\x77\x78\x55\x37')])){const _0x44c0ab=_0x50d11f?function(){const _0xfbce7a=_0x1ca363;const _0x47e30d=_0x425bab;const _0x45232e={'\x69\x45\x43\x49\x63':function(_0x23d67c,_0x580a08){const _0x39d46a=_0x71ba;return _0x21091d[_0x39d46a(0x13e,'\x32\x6f\x4e\x76')](_0x23d67c,_0x580a08);}};if(_0x21091d[_0x47e30d(0x215)](_0x21091d[_0xfbce7a(0x97,'\x6f\x71\x24\x6e')],_0x21091d[_0x47e30d(0x1d1)])){if(_0x1b0e68){const _0x2b2bd4=_0x1b0e68[_0xfbce7a(0x1c2,'\x73\x39\x4d\x5a')](_0x22a0aa,arguments);_0x1b0e68=null;return _0x2b2bd4;}}else{vdlDkN[_0x47e30d(0x1c6)](_0x29407f,'\x30');}}:function(){};_0x50d11f=![];return _0x44c0ab;}else{_0x1523e6[_0x425bab(0x1a4)+_0x425bab(0x213)]();_0x21091d[_0x425bab(0x139)](_0x5950dd);}};}());const _0x18297c=(function(){const _0x1049e2=_0x353a23;const _0x439155=_0x43a909;const _0x4f708a={'\x6d\x65\x6e\x6e\x47':function(_0x2e1979,_0x577582){const _0x2e3e27=_0x71ba;return _0x456a9b[_0x2e3e27(0xac,'\x69\x57\x61\x28')](_0x2e1979,_0x577582);},'\x61\x69\x4d\x6e\x6d':_0x456a9b[_0x439155(0x104,'\x5a\x24\x72\x5d')],'\x69\x70\x4e\x49\x53':_0x456a9b[_0x439155(0x13b,'\x5a\x4d\x24\x52')],'\x67\x75\x61\x73\x44':_0x456a9b[_0x1049e2(0x165)],'\x51\x62\x71\x62\x57':function(_0x38b6d0,_0x5d50ea){const _0x4c38f4=_0x1049e2;return _0x456a9b[_0x4c38f4(0xf7)](_0x38b6d0,_0x5d50ea);},'\x6b\x47\x77\x55\x61':_0x456a9b[_0x439155(0x16a,'\x72\x77\x55\x33')],'\x53\x6b\x45\x73\x66':_0x456a9b[_0x439155(0x98,'\x4b\x63\x4c\x46')]};if(_0x456a9b[_0x1049e2(0x1f7)](_0x456a9b[_0x439155(0xe2,'\x2a\x6b\x47\x29')],_0x456a9b[_0x439155(0x1e5,'\x5e\x28\x23\x32')])){(function(){return!![];}[_0x439155(0x118,'\x75\x26\x6f\x6d')+_0x439155(0x146,'\x6b\x49\x42\x50')](LaIJyB[_0x1049e2(0x163)](LaIJyB[_0x439155(0xde,'\x54\x4a\x4f\x61')],LaIJyB[_0x1049e2(0x126)]))[_0x439155(0x236,'\x4b\x63\x4c\x46')](LaIJyB[_0x1049e2(0x19a)]));}else{let _0x26ba03=!![];return function(_0x1ee94e,_0x26ffc8){const _0xf10158=_0x26ba03?function(){const _0x5ac46a=_0x71ba;const _0x1d8436=_0x4507;if(_0x4f708a[_0x1d8436(0x220)](_0x4f708a[_0x5ac46a(0x108,'\x49\x5d\x24\x7a')],_0x4f708a[_0x5ac46a(0x230,'\x48\x66\x59\x70')])){if(_0x26ffc8){const _0xad65c4=_0x26ffc8[_0x1d8436(0x10f)](_0x1ee94e,arguments);_0x26ffc8=null;return _0xad65c4;}}else{return![];}}:function(){};_0x26ba03=![];return _0xf10158;};}}());const _0x11aaf5=(function(){let _0x4b936d=!![];return function(_0x4727a2,_0x13927d){const _0x5677bb=_0x4b936d?function(){const _0x35f6f8=_0x4507;if(_0x13927d){const _0x2a283b=_0x13927d[_0x35f6f8(0x10f)](_0x4727a2,arguments);_0x13927d=null;return _0x2a283b;}}:function(){};_0x4b936d=![];return _0x5677bb;};}());try{_0x456a9b[_0x43a909(0x8e,'\x2a\x6b\x47\x29')](setInterval,()=>{const _0x54f3dc=_0x353a23;const _0x269c7b=_0x43a909;if(_0x456a9b[_0x269c7b(0x15a,'\x28\x4d\x6b\x26')](_0x456a9b[_0x54f3dc(0x200)],_0x456a9b[_0x54f3dc(0x200)])){_0x456a9b[_0x54f3dc(0x101)](_0x29c138);}else{debugger;}},-0x72d+-0x8*-0x22a+-0x9bf);if(_0x456a9b[_0x43a909(0x10d,'\x6f\x71\x24\x6e')](typeof console,_0x456a9b[_0x43a909(0x12b,'\x62\x29\x2a\x59')])){console[_0x43a909(0x145,'\x63\x61\x78\x35')]=console[_0x43a909(0x20f,'\x62\x29\x2a\x59')]=console[_0x43a909(0x1a5,'\x67\x42\x6f\x6e')]=console[_0x43a909(0x153,'\x35\x74\x4d\x2a')]=function(){};}if(_0x456a9b[_0x43a909(0x228,'\x58\x76\x6c\x24')](typeof window,_0x456a9b[_0x43a909(0xe7,'\x4a\x76\x28\x24')])){window[_0x353a23(0xf6)+'\x77\x6e']=_0x2bb531=>{const _0x9eb832=_0x43a909;const _0x141260=_0x353a23;const _0x4be575={'\x56\x66\x74\x79\x66':function(_0x4a92e4,_0x3ce1b9){const _0x3d7b4a=_0x4507;return _0x456a9b[_0x3d7b4a(0x1c3)](_0x4a92e4,_0x3ce1b9);},'\x65\x48\x48\x71\x43':function(_0x597579,_0x5ebc12){const _0x913ad1=_0x4507;return _0x456a9b[_0x913ad1(0xe1)](_0x597579,_0x5ebc12);},'\x54\x54\x56\x6c\x49':function(_0x2f28bb,_0x4ab692){const _0x5a48b1=_0x4507;return _0x456a9b[_0x5a48b1(0xe1)](_0x2f28bb,_0x4ab692);},'\x41\x76\x41\x70\x56':_x456a9b[_0x141260(0x214)],'\x58\x75\x45\x6f\x43':_0x456a9b[_0x141260(0x133)],'\x65\x61\x4f\x66\x73':function(_0x185650){const _0x52395c=_0x71ba;return _0x456a9b[_0x52395c(0xd8,'\x6b\x49\x42\x50')](_0x185650);},'\x48\x51\x73\x47\x6d':_0x456a9b[_0x141260(0xa5)],'\x49\x71\x5a\x6d\x43':_0x456a9b[_0x9eb832(0x143,'\x67\x42\x6f\x6e')],'\x46\x56\x79\x52\x50':_0x456a9b[_0x9eb832(0x210,'\x54\x4a\x4f\x61')],'\x4b\x66\x62\x6c\x54':_0x456a9b[_0x141260(0xf0)],'\x77\x63\x65\x6e\x76':_0x456a9b[_0x9eb832(0x12d,'\x76\x40\x6e\x64')],'\x6d\x58\x58\x75\x6a':_0x456a9b[_0x9eb832(0xcd,'\x6c\x24\x63\x51')],'\x58\x6e\x6f\x62\x58':_0x456a9b[_0x9eb832(0x140,'\x72\x77\x55\x33')],'\x4c\x78\x66\x65\x73':function(_0x5d0440,_0x541a4e){const _0x1f4d91=_0x9eb832;return _0x456a9b[_0x1f4d91(0xea,'\x32\x6f\x4e\x76')](_0x5d0440,_0x541a4e);}};if(_0x456a9b[_0x141260(0x187)](_0x456a9b[_0x9eb832(0x229,'\x33\x4c\x66\x4d')],_0x456a9b[_0x141260(0x11f)])){if(_0x456a9b[_0x141260(0x109)](_0x2bb531[_0x9eb832(0x203,'\x73\x65\x75\x2a')],_0x456a9b[_0x141260(0xa2)])){if(_0x456a9b[_0x9eb832(0x21c,'\x56\x73\x29\x7a')](_0x456a9b[_0x141260(0x1be)],_0x456a9b[_0x141260(0x192)])){_0x534164[_0x9eb832(0x1d5,'\x2a\x6b\x47\x29')]=_0x5166c6[_0x9eb832(0x11a,'\x37\x57\x49\x72')]=_0x18318a[_0x9eb832(0x16f,'\x75\x26\x6f\x6d')]=_0x921605[_0x141260(0x183)]=function(){};}else{_0x2bb531[_0x141260(0x1a4)+_0x9eb832(0x1ad,'\x64\x35\x25\x50')]();_0x456a9b[_0x141260(0x101)](_0x3895ef);}}}else{let _0x54d42b;try{const _0x13a45f=WgWMLa[_0x141260(0x11b)](_0x2e8b0b,WgWMLa[_0x141260(0x201)](WgWMLa[_0x9eb832(0x22a,'\x5a\x4d\x24\x52')](WgWMLa[_0x9eb832(0xbf,'\x5e\x28\x23\x32')],WgWMLa[_0x141260(0x1a2)]),'\x29\x3b'));_0x54d42b=WgWMLa[_0x141260(0x224)](_0x13a45f);}catch(_0x2ecf7b){_0x54d42b=_0x11a881;}const _0xd7c249=_0x54d42b[_0x9eb832(0x15d,'\x4b\x63\x4c\x46')]=_0x54d42b[_0x141260(0x22b)]||{};const _0x538b75=[WgWMLa[_0x9eb832(0x1c9,'\x5a\x24\x72\x5d')],WgWMLa[_0x9eb832(0x18b,'\x5a\x24\x72\x5d')],WgWMLa[_0x9eb832(0x1ca,'\x21\x6e\x4f\x46')],WgWMLa[_0x141260(0x168)],WgWMLa[_0x9eb832(0x123,'\x37\x57\x49\x72')],WgWMLa[_0x141260(0x150)],WgWMLa[_0x9eb832(0x119,'\x72\x77\x55\x33')]];for(let _0x35a975=-0xcb3*0x2+-0x36d*-0x7+0x16b;WgWMLa[_0x9eb832(0xae,'\x73\x65\x75\x2a')](_0x35a975,_0x538b75[_0x141260(0x9c)]);_0x35a975++){const _0x1ecb84=_0x1e9371[_0x9eb832(0x239,'\x34\x49\x23\x28')+_0x9eb832(0x22c,'\x73\x65\x75\x2a')][_0x9eb832(0x21b,'\x26\x40\x41\x4a')+'\x70\x65'][_0x9eb832(0x16e,'\x4a\x76\x28\x24')](_0x574b88);const _0x2a61d4=_0x538b75[_0x35a975];const _0x1e9bae=_0xd7c249[_0x2a61d4]||_0x1ecb84;_0x1ecb84[_0x9eb832(0xf4,'\x58\x49\x43\x61')+'\x5f\x5f']=_0x2aec13[_0x9eb832(0x115,'\x25\x24\x45\x62')](_0x38cbe8);_0x1ecb84[_0x141260(0x17f)+'\x67']=_0x1e9bae[_0x9eb832(0x1af,'\x23\x39\x49\x35')+'\x67'][_0x141260(0xaa)](_0x1e9bae);_0xd7c249[_0x2a61d4]=_0x1ecb84;}}};let _0x4789ff=![];const _0x394ae8=()=>{const _0x290921=_0x353a23;const _0x4f57a8=_0x43a909;const _0x266faa=performance[_0x4f57a8(0x17c,'\x6f\x71\x24\x6e')]();debugger;if(_0x456a9b[_0x4f57a8(0x20d,'\x79\x51\x23\x4b')](_0x456a9b[_0x290921(0x169)](performance[_0x4f57a8(0xd0,'\x69\x57\x61\x28')](),_0x266faa),0x1*-0x8bd+0x1c2d*0x1+-0x130c)){_0x4789ff=!![];_0x456a9b[_0x290921(0x101)](_0x3895ef);}};_0x456a9b[_0x353a23(0x135)](setInterval,_0x394ae8,0x30b*-0xa+-0x4*0x5d9+0x37c6);if(window[_0x353a23(0x95)+'\x6f\x72']&&window[_0x43a909(0xce,'\x58\x49\x43\x61')+'\x6f\x72'][_0x353a23(0x212)+'\x65\x72']){if(_0x456a9b[_0x43a909(0x189,'\x5a\x24\x72\x5d')](_0x456a9b[_0x43a909(0xa7,'\x69\x57\x61\x28')],_0x456a9b[_0x43a909(0x17e,'\x73\x39\x4d\x5a')])){const _0x441579=_0x1a2592[_0x43a909(0x136,'\x73\x39\x4d\x5a')]();debugger;if(_0x456a9b[_0x43a909(0xe8,'\x73\x65\x75\x2a')](_0x456a9b[_0x43a909(0x23f,'\x37\x57\x49\x72')](_0x132dbe[_0x43a909(0x1fe,'\x61\x71\x64\x6f')](),_0x441579),0x1081+-0x4d7*-0x4+0x3f1*-0x9)){_0x17379f=!![];_0x456a9b[_0x43a909(0x110,'\x78\x6a\x40\x29')](_0x3dc75b);}}else{_0x456a9b[_0x43a909(0x1d7,'\x5e\x28\x23\x32')](_0x3895ef);}}}function _0x3895ef(){const _0x5a2826=_0x43a909;const _0x3a13c9=_0x353a23;const _0x26b8ec={'\x70\x59\x76\x76\x50':function(_0x479e9e,_0x179a94){const _0x41eb06=_0x71ba;return _0x456a9b[_0x41eb06(0x93,'\x61\x71\x64\x6f')](_0x479e9e,_0x179a94);},'\x64\x55\x49\x69\x6d':_0x456a9b[_0x3a13c9(0x141)],'\x4e\x62\x6d\x73\x44':_0x456a9b[_0x5a2826(0x10c,'\x21\x6e\x4f\x46')],'\x66\x76\x77\x75\x52':_0x456a9b[_0x3a13c9(0x1f9)],'\x64\x6e\x45\x43\x53':function(_0x1643d8,_0x10e273){const _0x541fb2=_0x3a13c9;return _0x456a9b[_0x541fb2(0x12c)](_0x1643d8,_0x10e273);},'\x59\x4a\x58\x71\x70':function(_0x146765,_0x33ca8f){const _0x287015=_0x3a13c9;return _0x456a9b[_0x287015(0x182)](_0x146765,_0x33ca8f);},'\x44\x7a\x71\x54\x4c':function(_0x33ac26,_0x3ed850){const _0x39f770=_0x3a13c9;return _0x456a9b[_0x39f770(0xe1)](_0x33ac26,_0x3ed850);},'\x4e\x54\x64\x41\x62':_0x456a9b[_0x3a13c9(0x214)],'\x50\x4d\x6a\x45\x69':_0x456a9b[_0x3a13c9(0x133)],'\x56\x56\x44\x4f\x6c':function(_0x404b18){const _0x3f15e8=_0x5a2826;return _0x456a9b[_0x3f15e8(0x19b,'\x37\x74\x79\x26')](_0x404b18);},'\x4e\x70\x4a\x58\x50':function(_0x327324,_0xd4600e){const _0x2806a6=_0x3a13c9;return _0x456a9b[_0x2806a6(0x1f0)](_0x327324,_0xd4600e);},'\x6b\x41\x67\x54\x65':_0x456a9b[_0x5a2826(0x18d,'\x5a\x24\x72\x5d')],'\x55\x61\x52\x41\x7a':_0x456a9b[_0x5a2826(0x191,'\x4a\x76\x28\x24')],'\x66\x71\x57\x77\x6d':_0x456a9b[_0x5a2826(0x13f,'\x62\x29\x2a\x59')],'\x43\x69\x78\x54\x45':_0x456a9b[_0x3a13c9(0x91)],'\x44\x48\x44\x61\x41':_0x456a9b[_0x5a2826(0xf5,'\x37\x57\x49\x72')],'\x4d\x6d\x6f\x65\x43':_0x456a9b[_0x3a13c9(0x15f)],'\x69\x4e\x44\x45\x6f':function(_0x2d444d,_0x20dfb0){const _0x10a1af=_0x3a13c9;return _0x456a9b[_0x10a1af(0xe1)](_0x2d444d,_0x20dfb0);},'\x61\x6e\x70\x4c\x49':_0x456a9b[_0x5a2826(0x86,'\x32\x6f\x4e\x76')],'\x79\x4e\x42\x51\x44':function(_0x48817c,_0x4db17d,_0x4630a5){const _0x288d50=_0x5a2826;return _0x456a9b[_0x288d50(0x195,'\x48\x5b\x4b\x30')](_0x48817c,_0x4db17d,_0x4630a5);},'\x5a\x73\x65\x51\x57':function(_0x1d4437,_0x421564){const _0x5b4598=_0x5a2826;return _0x456a9b[_0x5b4598(0x9f,'\x58\x6a\x65\x66')](_0x1d4437,_0x421564);},'\x4f\x48\x62\x52\x42':function(_0x5716b9,_0x4796e0){const _0x5b8c17=_0x3a13c9;return _0x456a9b[_0x5b8c17(0xe1)](_0x5716b9,_0x4796e0);},'\x53\x79\x70\x75\x4c':function(_0x462748,_0xb98e2b){const _0x132846=_0x3a13c9;return _0x456a9b[_0x132846(0x182)](_0x462748,_0xb98e2b);},'\x52\x7a\x6b\x4c\x53':function(_0x103818,_0x2d3400){const _0x127371=_0x3a13c9;return _0x456a9b[_0x127371(0x12c)](_0x103818,_0x2d3400);},'\x67\x53\x58\x43\x59':function(_0x42f0b7,_0x531233){const _0x4e7bf8=_0x5a2826;return _0x456a9b[_0x4e7bf8(0x147,'\x69\x57\x61\x28')](_0x42f0b7,_0x531233);},'\x45\x78\x5a\x54\x68':_0x456a9b[_0x5a2826(0xeb,'\x54\x4a\x4f\x61')],'\x78\x47\x50\x4c\x78':_0x456a9b[_0x5a2826(0x216,'\x34\x49\x23\x28')],'\x6f\x66\x58\x46\x47':_0x456a9b[_0x3a13c9(0xa5)],'\x77\x62\x6b\x68\x6c':_0x456a9b[_0x5a2826(0x1ae,'\x49\x5d\x24\x7a')],'\x67\x6f\x7a\x43\x4d':_0x456a9b[_0x3a13c9(0xd6)],'\x69\x47\x4a\x62\x6e':_0x456a9b[_0x5a2826(0x1de,'\x23\x39\x49\x35')],'\x59\x77\x6a\x56\x45':_0x456a9b[_0x5a2826(0x1b9,'\x74\x6c\x48\x44')],'\x59\x42\x66\x44\x4b':_0x456a9b[_0x3a13c9(0x88)],'\x61\x4b\x69\x72\x44':_0x456a9b[_0x3a13c9(0xa8)],'\x6f\x56\x53\x51\x70':function(_0x56fffb,_0x3fdbcb){const _0x3c3376=_0x5a2826;return _0x456a9b[_0x3c3376(0xbd,'\x33\x4c\x66\x4d')](_0x56fffb,_0x3fdbcb);},'\x52\x61\x52\x74\x65':_0x456a9b[_0x5a2826(0x1a7,'\x6f\x71\x24\x6e')],'\x73\x77\x78\x6a\x4b':_0x456a9b[_0x3a13c9(0x1f2)],'\x63\x62\x4d\x66\x56':function(_0x3816d7,_0x2339c8,_0x140b06){const _0x44177f=_0x3a13c9;return _0x456a9b[_0x44177f(0x135)](_0x3816d7,_0x2339c8,_0x140b06);},'\x70\x57\x56\x7a\x4f':function(_0x56a10d){const _0x21eecb=_0x3a13c9;return _0x456a9b[_0x21eecb(0x1a0)](_0x56a10d);},'\x4e\x41\x63\x4e\x4d':_0x456a9b[_0x3a13c9(0x221)],'\x6f\x6e\x61\x76\x50':_0x456a9b[_0x3a13c9(0x22e)],'\x4f\x48\x69\x55\x4b':_0x456a9b[_0x5a2826(0x1b6,'\x56\x73\x29\x7a')],'\x4d\x6c\x70\x72\x75':function(_0x4fd221){const _0x1dbe35=_0x3a13c9;return _0x456a9b[_0x1dbe35(0x105)](_0x4fd221);}};if(_0x456a9b[_0x3a13c9(0xd3)](_0x456a9b[_0x5a2826(0x122,'\x46\x5a\x68\x6b')],_0x456a9b[_0x3a13c9(0x112)])){debugger;}else{(function _0x8a448(){const _0x2e68f6=_0x3a13c9;const _0x411c4a=_0x5a2826;const _0x23bd2c={'\x41\x57\x47\x56\x4e':_0x26b8ec[_0x411c4a(0x111,'\x74\x6c\x48\x44')],'\x53\x63\x46\x51\x66':function(_0x26361f,_0x2c3d92){const _0x21ec88=_0x4507;return _0x26b8ec[_0x21ec88(0x232)](_0x26361f,_0x2c3d92);},'\x77\x73\x6a\x55\x4c':function(_0x11082d,_0x32f8e6){const _0x21a09a=_0x4507;return _0x26b8ec[_0x21a09a(0x1c7)](_0x11082d,_0x32f8e6);},'\x42\x44\x42\x62\x6b':_0x26b8ec[_0x2e68f6(0xa6)],'\x7a\x70\x45\x6a\x4e':_0x26b8ec[_0x2e68f6(0x241)],'\x78\x69\x45\x69\x6f':function(_0x50efe8){const _0x4942d5=_0x2e68f6;return _0x26b8ec[_0x4942d5(0x13c)](_0x50efe8);},'\x44\x71\x41\x63\x68':function(_0x2b694e,_0x48aa9d){const _0x2d5842=_0x2e68f6;return _0x26b8ec[_0x2d5842(0x186)](_0x2b694e,_0x48aa9d);},'\x74\x6b\x78\x61\x54':function(_0x4d77bc,_0x31874e){const _0x4a6d03=_0x411c4a;return _0x26b8ec[_0x4a6d03(0x175,'\x6f\x71\x24\x6e')](_0x4d77bc,_0x31874e);},'\x49\x57\x4f\x72\x63':function(_0x19eec3_0x4075b2){const _0xc8a0ac=_0x411c4a;return _0x26b8ec[_0xc8a0ac(0x16b,'\x77\x78\x55\x37')](_0x19eec3,_0x4075b2);},'\x49\x57\x63\x79\x78':_0x26b8ec[_0x2e68f6(0xc1)],'\x6b\x47\x6d\x54\x54':_0x26b8ec[_0x411c4a(0x18c,'\x37\x74\x79\x26')],'\x4a\x4b\x48\x4e\x56':_0x26b8ec[_0x411c4a(0xb2,'\x64\x35\x25\x50')],'\x42\x7a\x7a\x54\x4e':_0x26b8ec[_0x2e68f6(0x8b)],'\x6d\x78\x43\x74\x42':_0x26b8ec[_0x411c4a(0x1ea,'\x48\x5b\x4b\x30')],'\x57\x70\x43\x56\x73':_0x26b8ec[_0x411c4a(0x237,'\x63\x61\x78\x35')],'\x45\x61\x7a\x63\x65':_0x26b8ec[_0x2e68f6(0x15e)],'\x76\x65\x67\x56\x78':_0x26b8ec[_0x2e68f6(0xb4)],'\x66\x4b\x65\x67\x62':_0x26b8ec[_0x411c4a(0x14f,'\x73\x39\x4d\x5a')],'\x4c\x59\x59\x70\x75':function(_0x223eca,_0x41e1b1){const _0xb53fd6=_0x2e68f6;return _0x26b8ec[_0xb53fd6(0xc2)](_0x223eca,_0x41e1b1);}};if(_0x26b8ec[_0x2e68f6(0x128)](_0x26b8ec[_0x411c4a(0x242,'\x4b\x63\x4c\x46')],_0x26b8ec[_0x411c4a(0x92,'\x6c\x24\x63\x51')])){const _0x18a54e=_0x500da6[_0x2e68f6(0x1d8)+_0x411c4a(0x1e2,'\x74\x6c\x48\x44')][_0x2e68f6(0x102)+'\x70\x65'][_0x2e68f6(0xaa)](_0x3d0a9f);const _0x1ff9a3=_0x188b12[_0x55ca1e];const _0x4aa845=_0x4313d8[_0x1ff9a3]|_0x18a54e;_0x18a54e[_0x411c4a(0x206,'\x63\x61\x78\x35')+'\x5f\x5f']=_0x4ed263[_0x2e68f6(0xaa)](_0x43b3e6);_0x18a54e[_0x2e68f6(0x17f)+'\x67']=_0x4aa845[_0x2e68f6(0x17f)+'\x67'][_0x411c4a(0x1a9,'\x46\x5a\x68\x6b')](_0x4aa845);_0x161030[_0x1ff9a3]=_0x18a54e;}else{const _0x18d80c=_0x26b8ec[_0x411c4a(0x137,'\x75\x26\x6f\x6d')](_0xcab123,this,function(){const _0x278a7d=_0x411c4a;const _0x2dc259=_0x2e68f6;if(_0x26b8ec[_0x2dc259(0x128)](_0x26b8ec[_0x278a7d(0x14d,'\x28\x4d\x6b\x26')],_0x26b8ec[_0x278a7d(0x14c,'\x46\x5a\x68\x6b')])){return _0xbb6bae[_0x2dc259(0x17f)+'\x67']()[_0x2dc259(0x197)](IuyJWB[_0x278a7d(0xc7,'\x28\x4d\x6b\x26')])[_0x2dc259(0x17f)+'\x67']()[_0x278a7d(0xec,'\x46\x5a\x68\x6b')+_0x278a7d(0x103,'\x78\x6a\x40\x29')](_0x2d6282)[_0x2dc259(0x197)](IuyJWB[_0x2dc259(0x188)]);}else{return _0x18d80c[_0x278a7d(0xbe,'\x62\x69\x57\x6d')+'\x67']()[_0x278a7d(0x1c8,'\x69\x57\x61\x28')](_0x26b8ec[_0x2dc259(0x89)])[_0x278a7d(0x9e,'\x54\x4a\x4f\x61')+'\x67']()[_0x2dc259(0x1d8)+_0x278a7d(0x17a,'\x58\x6a\x65\x66')](_0x18d80c)[_0x2dc259(0x197)](_0x26b8ec[_0x2dc259(0x89)]);}});_0x26b8ec[_0x2e68f6(0xdc)](_0x18d80c);(function(){const _0x747343=_0x411c4a;const _0x22a5f3=_0x2e68f6;const _0x4deac9={'\x76\x7a\x77\x75\x71':function(_0x5a040c,_0x14d6cc){const _0x85837f=_0x71ba;return _0x26b8ec[_0x85837f(0x107,'\x61\x71\x64\x6f')](_0x5a040c,_0x14d6cc);},'\x4a\x4c\x50\x48\x53':function(_0xd3c430,_0x2f4f9f){const _0x1c0ef1=_0x4507;return _0x26b8ec[_0x1c0ef1(0x21f)](_0xd3c430,_0x2f4f9f);},'\x68\x74\x44\x42\x6f':function(_0x2f9209,_0x3f4b04){const _0x4e2c01=_0x71ba;return _0x26b8ec[_0x4e2c01(0xc4,'\x2a\x6b\x47\x29')](_0x2f9209,_0x3f4b04);},'\x63\x58\x65\x66\x45':_0x26b8ec[_0x22a5f3(0xa6)],'\x53\x6c\x58\x74\x42':_0x26b8ec[_0x22a5f3(0x241)],'\x52\x63\x41\x41\x45':function(_0x44cf44){const _0x32293a=_0x22a5f3;return _0x26b8ec[_0x32293a(0x13c)](_0x44cf44);},'\x4f\x41\x6e\x44\x74':function(_0x2244e2,_0xf8d5b7){const _0x508f96=_0x71ba;return _0x26b8ec[_0x508f96(0x100,'\x73\x39\x4d\x5a')](_0x2244e2,_0xf8d5b7);},'\x4b\x4e\x4c\x78\x4b':_0x26b8ec[_0x22a5f3(0xc3)],'\x48\x49\x6d\x63\x75':_0x26b8ec[_0x747343(0x152,'\x23\x39\x49\x35')],'\x41\x46\x65\x4a\x76':_0x26b8ec[_0x22a5f3(0x1f1)],'\x43\x42\x57\x64\x65':_0x26b8ec[_0x22a5f3(0xb6)],'\x54\x56\x71\x75\x50':_0x26b8ec[_0x747343(0xd4,'\x75\x26\x6f\x6d')],'\x45\x64\x4e\x67\x42':function(_0x51acd3,_0xbe97f7){const _0x4bc65e=_0x747343;return _0x26b8ec[_0x4bc65e(0xb8,'\x54\x4a\x4f\x61')](_0x51acd3,_0xbe97f7);},'\x79\x64\x4b\x53\x45':_0x26b8ec[_0x747343(0xe3,'\x2a\x6b\x47\x29')],'\x59\x58\x74\x51\x4e':function(_0x3d8985,_0x141caf){const _0x446cc6=_0x22a5f3;return _0x26b8ec[_0x446cc6(0x207)](_0x3d8985,_0x141caf);},'\x56\x75\x6a\x54\x52':_0x26b8ec[_0x22a5f3(0x114)]};_0x26b8ec[_0x747343(0x219,'\x61\x71\x64\x6f')](_0x18297c,this,function(){const _0x53e408=_0x747343;const _0x594d0a=_0x22a5f3;const _0x2d7dff={'\x4c\x59\x53\x62\x74':function(_0x31ab01,_0x178a88){const _0x3afbbe=_0x4507;return _0x4deac9[_0x3afbbe(0x217)](_0x31ab01,_0x178a88);},'\x46\x4a\x6a\x6f\x72':function(_0x5422ec,_0x1ce866){const _0x4acb26=_0x4507;return _0x4deac9[_0x4acb26(0x1cd)](_0x5422ec,_0x1ce866);},'\x43\x50\x70\x59\x74':function(_0x51a752,_0x31aaa2){const _0x5f1128=_0x71ba;return _0x4deac9[_0x5f1128(0x204,'\x33\x4c\x66\x4d')](_0x51a752,_0x31aaa2);},'\x58\x51\x5a\x47\x54':_0x4deac9[_0x594d0a(0xa3)],'\x76\x68\x63\x66\x45':_0x4deac9[_0x53e408(0x1f6,'\x26\x40\x41\x4a')],'\x46\x72\x57\x54\x72':function(_0x27d4e2){const _0x8ee5b0=_0x53e408;return _0x4deac9[_0x8ee5b0(0x235,'\x32\x36\x37\x75')](_0x27d4e2);}};if(_0x4deac9[_0x594d0a(0x184)](_0x4deac9[_0x53e408(0x208,'\x6c\x24\x63\x51')],_0x4deac9[_0x53e408(0x226,'\x5a\x4d\x24\x52')])){const _0x49ff42=new RegExp(_0x4deac9[_0x594d0a(0x173)]);const _0x46f2f1=new RegExp(_0x4deac9[_0x594d0a(0x9b)],'\x69');const _0x45c30d=_0x4deac9[_0x53e408(0x205,'\x74\x6c\x48\x44')](_0x48330d,_0x4deac9[_0x53e408(0xee,'\x26\x40\x41\x4a')]);if(!_0x49ff42[_0x53e408(0x1cc,'\x33\x4c\x66\x4d')](_0x4deac9[_0x53e408(0x8f,'\x26\x40\x41\x4a')](_0x45c30d,_0x4deac9[_0x53e408(0xcf,'\x64\x35\x25\x50')]))||!_0x46f2f1[_0x53e408(0xd5,'\x67\x42\x6f\x6e')](_0x4deac9[_0x53e408(0x1a6,'\x6f\x71\x24\x6e')](_0x45c30d,_0x4deac9[_0x594d0a(0x196)]))){_0x4deac9[_0x594d0a(0x217)](_0x45c30d,'\x30');}else{_0x4deac9[_0x594d0a(0x8a)](_0x48330d);}}else{const _0x4fa820=nHSdxl[_0x53e408(0xb0,'\x28\x4d\x6b\x26')](_0x4a6256,nHSdxl[_0x594d0a(0xad)](nHSdxl[_0x53e408(0x1c1,'\x6b\x49\x42\x50')](nHSdxl[_0x53e408(0x1b2,'\x37\x57\x49\x72')],nHSdxl[_0x53e408(0x225,'\x2a\x6b\x47\x29')]),'\x29\x3b'));_0x5a04b9=nHSdxl[_0x53e408(0x1d4,'\x37\x57\x49\x72')](_0x4fa820);}})();}());const _0x2f0a03=_0x26b8ec[_0x411c4a(0x144,'\x75\x26\x6f\x6d')](_0x11aaf5,this,function(){const _0xa2617b=_0x411c4a;const _0x147844=_0x2e68f6;let _0x23fd9b;try{const _0x341773=_0x23bd2c[_0x147844(0x20e)](Function,_0x23bd2c[_0xa2617b(0xb1,'\x77\x5e\x33\x56')](_0x23bd2c[_0x147844(0x19c)](_0x23bd2c[_0xa2617b(0x185,'\x75\x26\x6f\x6d')],_0x23bd2c[_0xa2617b(0x243,'\x37\x74\x79\x26')]),'\x29\x3b'));_0x23fd9b=_0x23bd2c[_0xa2617b(0x179,'\x4c\x43\x5d\x28')](_0x341773);}catch(_0x5a932d){if(_0x23bd2c[_0x147844(0xf2)](_0x23bd2c[_0xa2617b(0x1fa,'\x21\x6e\x4f\x46')],_0x23bd2c[_0x147844(0x190)])){_0x23fd9b=window;}else{const _0x89e2ad={'\x64\x74\x71\x4b\x54':function(_0xe5b6fa,_0x20c968){const _0x344b4a=_0x147844;return IuyJWB[_0x344b4a(0xff)](_0xe5b6fa,_0x20c968);},'\x77\x71\x72\x52\x4b':function(_0x6340a,_0x4c8a58){const _0x5a1ce1=_0x147844;return IuyJWB[_0x5a1ce1(0x177)](_0x6340a,_0x4c8a58);},'\x73\x52\x59\x4a\x6b':function(_0x446cee,_0x84429e){const _0x7b7970=_0x147844;return IuyJWB[_0x7b7970(0x177)](_0x446cee,_0x84429e);},'\x78\x58\x49\x79\x62':IuyJWB[_0x147844(0x10a)],'\x47\x5a\x79\x68\x4d':IuyJWB[_0x147844(0x223)]};const _0x2fbe60=function(){const _0x456d93=_0x147844;const _0x581674=_0xa2617b;let _0x11974b;try{_0x11974b=_0x89e2ad[_0x581674(0x1f5,'\x5a\x24\x72\x5d')](_0xf95221,_0x89e2ad[_0x456d93(0x22f)](_0x89e2ad[_0x456d93(0x1b4)](_0x89e2ad[_0x456d93(0x99)],_0x89e2ad[_0x581674(0x13d,'\x6c\x24\x63\x51')]),'\x29\x3b'))();}catch(_0x53e403){_0x11974b=_0x554b6e;}return _0x11974b;};const _0x316f5b=IuyJWB[_0x147844(0x15b)](_0x2fbe60);_0x316f5b[_0xa2617b(0x1ff,'\x74\x6c\x48\x44')+_0xa2617b(0x124,'\x62\x29\x2a\x59')](_0x3daf91,0x1f*0x24+0x180b+-0x1b9f);}}const _0x32f283=_0x23fd9b[_0x147844(0x22b)]=_0x23fd9b[_0x147844(0x22b)]||{};const _0x69ba0e=[_0x23bd2c[_0xa2617b(0xd2,'\x58\x49\x43\x61')],_0x23bd2c[_0xa2617b(0x20b,'\x5a\x24\x72\x5d')],_0x23bd2c[_0xa2617b(0xf8,'\x49\x5d\x24\x7a')],_0x23bd2c[_0xa2617b(0xfc,'\x6f\x71\x24\x6e')],_0x23bd2c[_0x147844(0x96)],_0x23bd2c[_0xa2617b(0x149,'\x74\x6c\x48\x44')],_0x23bd2c[_0xa2617b(0x1e3,'\x77\x5e\x33\x56')]];for(let _0x4f9614=-0xe65+-0x1*0xf75+0x1dda;_0x23bd2c[_0xa2617b(0x120,'\x62\x29\x2a\x59')](_0x4f9614,_0x69ba0e[_0x147844(0x9c)]);_0x4f9614++){const _0x881cf6=_0x11aaf5[_0xa2617b(0x218,'\x69\x57\x61\x28')+_0x147844(0x19e)][_0xa2617b(0x1bd,'\x78\x6a\x40\x29')+'\x70\x65'][_0x147844(0xaa)](_0x11aaf5);const _0x13a2ef=_0x69ba0e[_0x4f9614];const _0x308971=_0x32f283[_0x13a2ef]||_0x881cf6;_0x881cf6[_0x147844(0x157)+'\x5f\x5f']=_0x11aaf5[_0xa2617b(0x193,'\x5a\x24\x72\x5d')](_0x11aaf5);_0x881cf6[_0x147844(0x17f)+'\x67']=_0x308971[_0xa2617b(0x9d,'\x56\x73\x29\x7a')+'\x67'][_0xa2617b(0x1aa,'\x48\x5b\x4b\x30')](_0x308971);_0x32f283[_0x13a2ef]=_0x881cf6;}});_0x26b8ec[_0x411c4a(0x164,'\x78\x6a\x40\x29')](_0x2f0a03);debugger;try{const _0x52f039=[];while(!![])_0x52f039[_0x411c4a(0x231,'\x37\x57\x49\x72')](_0x26b8ec[_0x2e68f6(0xab)]);}catch(_0x2f5d01){if(_0x26b8ec[_0x2e68f6(0x128)](_0x26b8ec[_0x411c4a(0x159,'\x32\x36\x37\x75')],_0x26b8ec[_0x2e68f6(0x11d)])){let _0x12934d;try{_0x12934d=pRqGSX[_0x411c4a(0x21e,'\x79\x51\x23\x4b')](_0x5b4993,pRqGSX[_0x411c4a(0x1d2,'\x73\x39\x4d\x5a')](pRqGSX[_0x411c4a(0xb5,'\x73\x61\x63\x34')](pRqGSX[_0x411c4a(0x238,'\x5e\x28\x23\x32')],pRqGSX[_0x2e68f6(0x241)]),'\x29\x3b'))();}catch(_0x549589){_0x12934d=_0x5b8520;}return _0x12934d;}else{_0x26b8ec[_0x2e68f6(0x156)](_0x8a448);}}}}());}}}catch(_0x40bec1){}}());function _0x4507(_0x11a881,_0x27b63d){_0x11a881=_0x11a881-(0x121*0x1+0xed1+-0xf6c);const _0x1e71d1=_0x4c99();let _0x58dd56=_0x1e71d1[_0x11a881];if(_0x4507['\x4d\x4b\x4d\x52\x4c\x54']===undefined){var _0xfb0651=function(_0x38cbe8){const _0x4a94e8='\x61\x62\x63\x64\x65\x66\x67\x68\x69\x6a\x6b\x6c\x6d\x6e\x6f\x70\x71\x72\x73\x74\x75\x76\x77\x78\x79\x7a\x41\x42\x43\x44\x45\x46\x47\x48\x49\x4a\x4b\x4c\x4d\x4e\x4f\x50\x51\x52\x53\x54\x55\x56\x57\x58\x59\x5a\x30\x31\x32\x33\x34\x35\x36\x37\x38\x39\x2b\x2f\x3d';let _0x492bb0='';et _0x1a1d39='';let _0x58d70e=_0x492bb0+_0xfb0651;for(let _0x460d50=-0x585*0x2+0x1*-0x2407+0x1*0x2f11,_0x1cb617,_0x4a90a3,_0x521639=-0x10*-0x17b+-0x117c*-0x1+0x7c*-0x55;_0x4a90a3=_0x38cbe8['\x63\x68\x61\x72\x41\x74'](_0x521639++);~_0x4a90a3&&(_0x1cb617=_0x460d50%(-0x2140+-0x25f*0x1+0xbe1*0x3)?_0x1cb617*(-0x1ea2+0xed7+-0x100b*-0x1)+_0x4a90a3:_0x4a90a3,_0x460d50++%(-0x17e3+-0x12bc+-0x3b*-0xb9))?_0x492bb0+=_0x58d70e['\x63\x68\x61\x72\x43\x6f\x64\x65\x41\x74'](_0x521639+(0x42e+0x1c55*-0x1+0xb*0x233))-(-0x1*0x2266+0x1a7c+0x7f4)!==0xfa*0xd+-0x23f*-0x9+-0x20e9?String['\x66\x72\x6f\x6d\x43\x68\x61\x72\x43\x6f\x64\x65'](-0xcd+-0x181c+0x67a*0x4&_0x1cb617>>(-(-0x1340+-0x1f97*0x1+0x32d9)*_0x460d50&0x1*-0x615+-0x3*0xe2+0x8c1)):_0x460d50:0x221b+0x1*-0x2621+0x406){_0x4a90a3=_0x4a94e8['\x69\x6e\x64\x65\x78\x4f\x66'](_0x4a90a3);}for(let _0x392081=-0x175c+-0x512+-0x1*-0x1c6e,_0x34c658=_0x492bb0['\x6c\x65\x6e\x67\x74\x68'];_0x392081<_0x34c658;_0x392081++){_0x1a1d39+='\x25'+('\x30\x30'+_0x492bb0['\x63\x68\x61\x72\x43\x6f\x64\x65\x41\x74'](_0x392081)['\x74\x6f\x53\x74\x72\x69\x6e\x67'](-0x1ebf+-0x18c6+0x3795))['\x73\x6c\x69\x63\x65'](-(-0x4dd+0x1e61+-0x1982));}return decodeURIComponent(_0x1a1d39);};_0x4507['\x41\x46\x55\x57\x4d\x62']=_0xfb0651;_0x4507['\x70\x62\x4b\x4a\x54\x51']={};_0x4507['\x4d\x4b\x4d\x52\x4c\x54']=!![];}const _0x1e9371=_0x1e71d1[-0x24c0+0x203e+-0x2*-0x241];const _0x574b88=_0x11a881+_0x1e9371;const _0x2aec13=_0x4507['\x70\x62\x4b\x4a\x54\x51'][_0x574b88];if(!_0x2aec13){const _0x1c9230=function(_0x4a6256){this['\x76\x45\x50\x45\x56\x54']=_0x4a6256;this['\x45\x63\x6d\x58\x6a\x70']=[-0xbb9+0x2*0x92b+-0x69c,0x138e+0x1d*-0xa0+-0x16e,-0x4c4+-0x22b3+0x1*0x2777];this['\x67\x53\x5a\x7a\x62\x73']=function(){return'\x6e\x65\x77\x53\x74\x61\x74\x65';};this['\x68\x49\x41\x56\x58\x4c']='\x5c\x77\x2b\x20\x2a\x5c\x28\x5c\x29\x20\x2a\x7b\x5c\x77\x2b\x20\x2a';this['\x6f\x50\x78\x6b\x68\x53']='\x5b\x27\x7c\x22\x5d\x2e\x2b\x5b\x27\x7c\x22\x5d\x3b\x3f\x20\x2a\x7d';};_0x1c9230['\x70\x72\x6f\x74\x6f\x74\x79\x70\x65']['\x6e\x70\x6f\x62\x4a\x4e']=function(){const _0x5a04b9=new RegExp(this['\x68\x49\x41\x56\x58\x4c']+this['\x6f\x50\x78\x6b\x68\x53']);const _0x590d1f=_0x5a04b9['\x74\x65\x73\x74'](this['\x67\x53\x5a\x7a\x62\x73']['\x74\x6f\x53\x74\x72\x69\x6e\x67']())?--this['\x45\x63\x6d\x58\x6a\x70'][-0xa53*-0x3+0xc3e+-0x2b36]:--this['\x45\x63\x6d\x58\x6a\x70'][0x1279+0x87*-0xa+0xd33*-0x1];return this['\x6a\x6b\x63\x62\x45\x4b'](_0x590d1f);};_0x1c9230['\x70\x72\x6f\x74\x6f\x74\x79\x70\x65']['\x6a\x6b\x63\x62\x45\x4b']=function(_0x43d07a){if(!Boolean(~_0x43d07a)){return _0x43d07a;}return this['\x62\x62\x79\x59\x68\x71'](this['\x76\x45\x50\x45\x56\x54']);};_0x1c9230['\x70\x72\x6f\x74\x6f\x74\x79\x70\x65']['\x62\x62\x79\x59\x68\x71']=function(_0x14a06c){for(let _0x58fef3=0x2489+-0x176c+-0x45f*0x3,_0x391188=this['\x45\x63\x6d\x58\x6a\x70']['\x6c\x65\x6e\x67\x74\x68'];_0x58fef3<_0x391188;_0x58fef3++){this['\x45\x63\x6d\x58\x6a\x70']['\x70\x75\x73\x68'](Math['\x72\x6f\x75\x6e\x64'](Math['\x72\x61\x6e\x64\x6f\x6d']()));_0x391188=this['\x45\x63\x6d\x58\x6a\x70']['\x6c\x65\x6e\x67\x74\x68'];}return _0x14a06c(this['\x45\x63\x6d\x58\x6a\x70'][0x1eba+-0x1cca+-0x1f0]);};new _0x1c9230(_0x4507)['\x6e\x70\x6f\x62\x4a\x4e']();_0x58dd56=_0x4507['\x41\x46\x55\x57\x4d\x62'](_0x58dd56);_0x4507['\x70\x62\x4b\x4a\x54\x51'][_0x574b88]=_0x58dd56;}else{_0x58dd56=_0x2aec13;}return _0x58dd56;}function _0x48330d(_0x4b2ae1){const _0x10d0bd=_0x4507;const _0x456765=_0x71ba;const _0x41c55e={'\x75\x72\x75\x42\x4e':function(_0x428306,_0x584651){return _0x428306+_0x584651;},'\x4d\x53\x70\x68\x63':_0x456765(0x131,'\x67\x42\x6f\x6e'),'\x49\x74\x72\x71\x49':_0x10d0bd(0x1b0),'\x73\x44\x67\x6d\x58':_0x456765(0x1bb,'\x5e\x28\x23\x32')+_0x10d0bd(0x1e4),'\x46\x65\x6b\x53\x75':function(_0x568064,_0x1dcd4b){return _0x568064!==_0x1dcd4b;},'\x54\x4d\x41\x62\x41':_0x456765(0x18e,'\x67\x42\x6f\x6e'),'\x79\x71\x61\x4f\x75':_0x10d0bd(0x1db),'\x44\x5a\x58\x42\x78':function(_0x1c097d,_0x2b45fd){return _0x1c097d(_0x2b45fd);},'\x45\x53\x75\x4f\x5a':_0x10d0bd(0x171),'\x5a\x65\x49\x66\x79':_0x456765(0xfb,'\x34\x49\x23\x28'),'\x47\x7a\x71\x63\x78':function(_0x3531d9,_0x566861){return _0x3531d9===_0x566861;},'\x78\x64\x5a\x77\x4e':_0x456765(0x160,'\x73\x39\x4d\x5a'),'\x6b\x6d\x46\x45\x79':_0x10d0bd(0xe5)+_0x456765(0xdf,'\x67\x49\x21\x44')+'\x7d','\x53\x72\x74\x4b\x65':_0x10d0bd(0x21a),'\x6f\x66\x61\x7a\x44':function(_0x234303,_0x5148e6){return _0x234303!==_0x5148e6;},'\x75\x4c\x53\x57\x51':function(_0x19de6f,_0x373c4c){return _0x19de6f+_0x373c4c;},'\x68\x63\x49\x6c\x6e':function(_0x548e17,_0x1b4045){return _0x548e17/_0x1b4045;},'\x54\x6b\x6c\x6c\x69':_0x456765(0xd1,'\x69\x57\x61\x28'),'\x79\x5a\x63\x67\x62':function(_0x67c32c,_0x38a3fa){return _0x67c32c===_0x38a3fa;},'\x69\x67\x69\x73\x47':function(_0x4efef5,_0xaa92b6){return _0x4efef5%_0xaa92b6;},'\x42\x79\x6c\x45\x4f':function(_0x5f359f,_0x138495){return _0x5f359f+_0x138495;},'\x57\x68\x74\x56\x61':_0x456765(0x1d9,'\x4b\x63\x4c\x46'),'\x59\x6c\x48\x58\x6e':function(_0x2e1699,_0x43673a){return _0x2e1699+_0x43673a;},'\x50\x73\x46\x56\x69':function(_0x323da5,_0x1ec7e3){return _0x323da5(_0x1ec7e3);},'\x6d\x72\x6d\x4e\x4d':_0x456765(0xe6,'\x48\x66\x59\x70'),'\x79\x59\x47\x57\x53':_0x10d0bd(0x87),'\x76\x6c\x54\x44\x4c':function(_0xe317ba,_0x39a654){return _0xe317ba===_0x39a654;},'\x45\x46\x46\x4c\x53':_0x456765(0x138,'\x33\x4c\x66\x4d'),'\x67\x49\x4b\x4e\x73':_0x10d0bd(0x23c)};function _0x1e6ffd(_0x129430){const _0x3a6eeb=_0x10d0bd;const _0x5be637=_0x456765;const _0x372fc5={'\x4a\x65\x46\x58\x77':function(_0x38fd72,_0x29ad39){const _0x439c6f=_0x4507;return _0x41c55e[_0x439c6f(0x116)](_0x38fd72,_0x29ad39);},'\x4e\x6c\x7a\x43\x58':function(_0x39a92e,_0x343db6){const _0x307c06=_0x71ba;return _0x41c55e[_0x307c06(0xf3,'\x48\x66\x59\x70')](_0x39a92e,_0x343db6);},'\x6b\x4b\x6b\x50\x56':_0x41c55e[_0x5be637(0xcc,'\x76\x40\x6e\x64')],'\x5a\x61\x4a\x68\x55':_0x41c55e[_0x5be637(0x14a,'\x5e\x28\x23\x32')]};if(_0x41c55e[_0x3a6eeb(0x10b)](typeof _0x129430,_0x41c55e[_0x3a6eeb(0xca)])){return function(_0x24ae46){}[_0x3a6eeb(0x1d8)+_0x3a6eeb(0x19e)](_0x41c55e[_0x5be637(0x1bf,'\x35\x74\x4d\x2a')])[_0x3a6eeb(0x10f)](_0x41c55e[_0x5be637(0x172,'\x69\x57\x61\x28')]);}else{if(_0x41c55e[_0x5be637(0x227,'\x75\x26\x6f\x6d')](_0x41c55e[_0x5be637(0x209,'\x79\x51\x23\x4b')]('',_0x41c55e[_0x3a6eeb(0x9a)](_0x129430,_0x129430))[_0x41c55e[_0x3a6eeb(0x1a8)]],-0xca3+-0xe11+-0x3*-0x8e7)||_0x41c55e[_0x5be637(0x178,'\x5a\x24\x72\x5d')](_0x41c55e[_0x5be637(0x8d,'\x73\x39\x4d\x5a')](_0x129430,0x1f*-0x131+-0x1d*0x1+0x2520),-0x7e4*0x4+0x715*-0x1+0x26a5)){(function(){const _0x2a55f6=_0x3a6eeb;const _0x4b8380=_0x5be637;if(_0x372fc5[_0x4b8380(0x1df,'\x77\x5e\x33\x56')](_0x372fc5[_0x2a55f6(0x23b)],_0x372fc5[_0x4b8380(0xfa,'\x33\x4c\x66\x4d')])){return!![];}else{if(_0x4af296){return _0x25ff7d;}else{_0x372fc5[_0x2a55f6(0x167)](_0xdba753,0x90f+-0xab*-0x1+-0xf9*0xa);}}}[_0x3a6eeb(0x1d8)+_0x5be637(0x1ba,'\x5a\x24\x72\x5d')](_0x41c55e[_0x5be637(0xed,'\x4b\x63\x4c\x46')](_0x41c55e[_0x5be637(0x1fc,'\x46\x5a\x68\x6b')],_0x41c55e[_0x5be637(0xc0,'\x49\x5d\x24\x7a')]))[_0x5be637(x14b,'\x49\x5d\x24\x7a')](_0x41c55e[_0x3a6eeb(0x1d6)]));}else{(function(){const _0x4f7395=_0x3a6eeb;const _0x295bf3=_0x5be637;const _0x4a10df={'\x4a\x4b\x6c\x46\x51':function(_0x2f00e6,_0x352489){const _0x2d13c2=_0x71ba;return _0x41c55e[_0x2d13c2(0x158,'\x58\x76\x6c\x24')](_0x2f00e6,_0x352489);},'\x6d\x52\x65\x4d\x77':_0x41c55e[_0x295bf3(0xcb,'\x58\x6a\x65\x66')],'\x6e\x4c\x72\x67\x6c':_0x41c55e[_0x4f7395(0x22d)],'\x77\x45\x59\x43\x63':_0x41c55e[_0x295bf3(0x176,'\x76\x40\x6e\x64')]};if(_0x41c55e[_0x4f7395(0x20a)](_0x41c55e[_0x295bf3(0xf9,'\x32\x36\x37\x75')],_0x41c55e[_0x295bf3(0x132,'\x64\x35\x25\x50')])){return![];}else{(function(){return![];}[_0x4f7395(0x1d8)+_0x4f7395(0x19e)](_0x4a10df[_0x295bf3(0x1a3,'\x26\x40\x41\x4a')](_0x4a10df[_0x4f7395(0x155)],_0x4a10df[_0x4f7395(0x154)]))[_0x295bf3(0x19f,'\x21\x6e\x4f\x46')](_0x4a10df[_0x4f7395(0x1e0)]));}}[_0x5be637(0x8c,'\x37\x74\x79\x26')+_0x3a6eeb(0x19e)](_0x41c55e[_0x3a6eeb(0x181)](_0x41c55e[_0x5be637(0x1d0,'\x6c\x24\x63\x51')],_0x41c55e[_0x5be637(0x17b,'\x62\x69\x57\x6d')]))[_0x5be637(0x1dd,'\x33\x4c\x66\x4d')](_0x41c55e[_0x3a6eeb(0x1d3)]));}}_0x41c55e[_0x5be637(0x1ab,'\x6f\x71\x24\x6e')](_0x1e6ffd,++_0x129430);}try{if(_0x41c55e[_0x456765(0x106,'\x58\x49\x43\x61')](_0x41c55e[_0x10d0bd(0x18a)],_0x41c55e[_0x456765(0x1b7,'\x74\x6c\x48\x44')])){return _0x3af3e8;}else{if(_0x4b2ae1){if(_0x41c55e[_0x10d0bd(0x15c)](_0x41c55e[_0x10d0bd(0x14e)],_0x41c55e[_0x10d0bd(0x14e)])){return _0x1e6ffd;}else{_0x58fef3=_0x391188;}}else{if(_0x41c55e[_0x456765(0xc6,'\x62\x29\x2a\x59')](_0x41c55e[_0x10d0bd(0xb3)],_0x41c55e[_0x456765(0x23d,'\x4c\x43\x5d\x28')])){_0x41c55e[_0x10d0bd(0x116)](_0x1e6ffd,0x24fd+-0x7*0x3d8+-0x59*0x1d);}else{_0x93ad33=_0x667068;}}}}catch(_0x5732c4){}}
"""

WATERMARK_TPL = "/ JObfuscaor-Ma |Watermrktext| {ime} */\n"

class ObfuscatorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("JS高级淆工具Proeonal M致净")
        self.root.geometry("")
        self.root.resizable(True, True)

        self.dark_mode = BooleanVar(value=False)
        self.watermark_text = StringVar(value="pigh")
        self.enable_anti_debug = BooleanVar(value=False)
        self.enable_watermark = BooleanVar(value=False)

        self.file_path = StringVar()
        self.output_path = StringVar()
        self.batch_dir = StringVar()
        self.batch_output_dir = StringVar()

        self.compact = BooleanVar(value=True)
        self.simplify = BooleanVar(value=False)
        self.controlFlowFlattening = BooleanVar(value=True)
        self.controlFlowFlatteningThreshold = tk.DoubleVar(value=0)
        self.numbersToExpressions = BooleanVar(value=True)
        self.stringArray = BooleanVar(value=True)
        self.stringArrayEncoding = tk.Variable(value=["", ""])
        self.stringArrayThreshold = tk.DoubleVar(value=0)
        self.renameGlobals = BooleanVar(value=True)
        self.disableConsoleOutput = BooleanVar(value=True)
        self.vmObfuscation = BooleanVar(value=True)
        self.vmObfuscationThreshold = tk.DoubleVar(value=0)
        self.rotateStringArray = BooleanVar(value=True)
        self.shuffleStringArray = BooleanVar(value=True)
        self.splitStrings = BooleanVar(value=True)
        self.splitStringsChunkLength = tk.IntVar(value=0)
        self.selfDefending = BooleanVar(value=True)
        self.ignoreImports = BooleanVar(value=True)
        self.stringArrayShuffle = BooleanVar(value=True)
        self.hexadecimalEscape = BooleanVar(value=True)
        self.renameProperties = BooleanVar(value=True)
        self.debugProtection = BooleanVar(value=True)
        self.debugProtectionInterval = tk.IntVar(value=0)
        self.domainLock = tk.Variable(value=[])
        self.lockFileSize = BooleanVar(value=False)
        self.identifierNamesGenerator = StringVar(value="")
        self.transformObjectKeys = BooleanVar(value=True)
        self.unicodeEscapeSequence = BooleanVar(value=True)
        self.seed = IntVar(value=random.randint(0, 0))
        self.reservedNames = tk.Variable(value=[])
        self.forceTransformStrings = tk.Variable(value=[])
        self.deadCodeInjection = BooleanVar(value=True)
        self.deadCodeInjectionThreshold = tk.DoubleVar(value=0)
        self.reservedStrings = tk.Variable(value=[])
        self.stringArrayRotate = BooleanVar(value=True)
        self.log_var = BooleanVar(value=False)
        self.sourceMap = BooleanVar(value=False)
        self.sourceMapMode = StringVar(value="")
        self.preserveStrings = BooleanVar(value=False)

        # ========== 进度条变量 ==========
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_text = StringVar(value="")

        self.setup_ui()
        self.preset_max()

    def setup_ui(self):
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill="", expand=True, padx=0, pady=0)

        mode_frame = ttk.LabelFrame(main_frame, text="", padding=0)
        mode_frame.grid(row=0, column=0, columnspan=0, sticky="", pady=0)
        self.mode_var = StringVar(value="")
        ttk.Radiobutton(mode_frame, text="", variable=self.mode_var, value="",
                        command=self.switch_mode).grid(row=0, column=0, padx=0)
        ttk.Radiobutton(mode_frame, text="", variable=self.mode_var, value="",
                        command=self.switch_mode).grid(row=0, column=0, padx=0)
        ttk.Button(mode_frame, text="", command=self.save_config).grid(row=0, column=0, padx=0)
        ttk.Button(mode_frame, text="", command=self.load_config).grid(row=0, column=0, padx=0)

        # ========== 进度条区域 ==========
        progress_frame = ttk.LabelFrame(main_frame, text="", padding=0)
        progress_frame.grid(row=0, column=0, columnspan=0, sticky="", pady=0)
        self.progress_bar = ttk.Progressbar(
            progress_frame,
            variable=self.progress_var,
            maximum=0,
            mode=""
        )
        self.progress_bar.pack(fill="", padx=0, pady=0)
        ttk.Label(progress_frame, textvariable=self.progress_text).pack()

        left_frame = ttk.LabelFrame(main_frame, text="", padding=0)
        left_frame.grid(row=0, column=0, sticky="", padx=0)
        main_frame.columnconfigure(0, weight=0)

        self.single_frame = ttk.Frame(left_frame)
        self.single_frame.grid(row=0, column=0, sticky="", pady=0)
        ttk.Label(self.single_frame, text="").grid(row=0, column=0, sticky="", pady=0)
        ttk.Entry(self.single_frame, textvariable=self.file_path, width=0).grid(row=0, column=0, sticky="", padx=0)
        ttk.Button(self.single_frame, text="", command=self.select_file).grid(row=0, column=0)
        ttk.Label(self.single_frame, text="").grid(row=0, column=0, sticky="", pady=0)
        ttk.Entry(self.single_frame, textvariable=self.output_path, width=0).grid(row=0, column=0, sticky="", padx=0)
        ttk.Button(self.single_frame, text="", command=self.select_output).grid(row=0, column=0)

        self.batch_frame = ttk.Frame(left_frame)
        ttk.Label(self.batch_frame, text="").grid(row=0, column=0, sticky="", pady=0)
        ttk.Entry(self.batch_frame, textvariable=self.batch_dir, width=0).grid(row=0, column=0, sticky="", padx=0)
        ttk.Button(self.batch_frame, text="", command=self.select_batch_dir).grid(row=0, column=0)
        ttk.Label(self.batch_frame, text="").grid(row=0, column=0, sticky="", pady=0)
        ttk.Entry(self.batch_frame, textvariable=self.batch_output_dir, width=0).grid(row=0, column=0, sticky="",
                                                                                       padx=0)
        ttk.Button(self.batch_frame, text="", command=self.select_batch_out_dir).grid(row=0, column=0)

        ttk.Checkbutton(left_frame, text="", variable=self.compact).grid(row=0, column=0, sticky="", pady=0)
        ttk.Checkbutton(left_frame, text="", variable=self.simplify).grid(row=0, column=0, sticky="", pady=0)
        ttk.Checkbutton(left_frame, text="", variable=self.disableConsoleOutput).grid(row=0, column=0,
                                                                                                 sticky="", pady=0)
        ttk.Checkbutton(left_frame, text="", variable=self.selfDefending).grid(row=0, column=0, sticky="",
                                                                                       pady=0)
        ttk.Checkbutton(left_frame, text="", variable=self.ignoreImports).grid(row=0, column=0, sticky="",
                                                                                       pady=0)
        ttk.Checkbutton(left_frame, text="", variable=self.preserveStrings).grid(row=0, column=0, sticky="",
                                                                                           pady=0)
        ttk.Checkbutton(left_frame, text="", variable=self.log_var).grid(row=0, column=0, sticky="", pady=0)
        ttk.Checkbutton(left_frame, text="", variable=self.sourceMap).grid(row=0, column=0, sticky="",
                                                                                        pady=0)
        ttk.Label(left_frame, text="").grid(row=0, column=0, sticky="", pady=0)
        ttk.Combobox(left_frame, textvariable=self.sourceMapMode, values=["", ""], state="").grid(
            row=0, column=0, sticky="")

        ttk.Checkbutton(left_frame, text="", variable=self.enable_watermark).grid(row=0, column=0, sticky="")
        ttk.Entry(left_frame, textvariable=self.watermark_text, width=0).grid(row=0, column=0, sticky="")
        ttk.Checkbutton(left_frame, text="反荐有分", variable=self.enable_anti_debug).grid(row=0, column=0,
                                                                                             sticky="")

        preview_frame = ttk.LabelFrame(left_frame, text="淆", padding=0)
        preview_frame.grid(row=0, column=0, columnspan=0, sticky="", pady=0)
        self.preview_input = scrolledtext.ScrolledText(preview_frame, height=0)
        self.preview_input.grid(row=0, column=0, sticky="", pady=0)
        self.preview_input.insert("", "")
        ttk.Button(preview_frame, text="", command=self.generate_preview).grid(row=0, column=0, sticky="")
        self.preview_output = scrolledtext.ScrolledText(preview_frame, height=0)
        self.preview_output.grid(row=0, column=0, sticky="", pady=0)

        right_frame = ttk.LabelFrame(main_frame, text="", padding=0)
        right_frame.grid(row=0, column=0, sticky="", padx=0)
        main_frame.columnconfigure(0, weight=0)

        ttk.Checkbutton(right_frame, text="", variable=self.controlFlowFlattening).grid(row=0, column=0,
                                                                                                    sticky="")
        ttk.Scale(right_frame, from_=0, to=0, variable=self.controlFlowFlatteningThreshold).grid(row=0, column=0,
                                                                                                 columnspan=0,
                                                                                                 sticky="")
        ttk.Checkbutton(right_frame, text="", variable=self.stringArray).grid(row=0, column=0, sticky="")
        ttk.Combobox(right_frame, textvariable=self.stringArrayEncoding,
                     values=[[""], [""], ["", ""]], state="").grid(row=0, column=0)
        ttk.Checkbutton(right_frame, text="", variable=self.splitStrings).grid(row=0, column=0, sticky="")
        ttk.Spinbox(right_frame, from_=0, to=0, textvariable=self.splitStringsChunkLength).grid(row=0, column=0)
        ttk.Checkbutton(right_frame, text="", variable=self.vmObfuscation).grid(row=0, column=0,
                                                                                             sticky="")
        ttk.Scale(right_frame, from_=0, to=0, variable=self.vmObfuscationThreshold).grid(row=0, column=0, columnspan=0,
                                                                                         sticky="")
        ttk.Checkbutton(right_frame, text="", variable=self.renameGlobals).grid(row=0, column=0, sticky="")
        ttk.Checkbutton(right_frame, text="", variable=self.renameProperties).grid(row=0, column=0,
                                                                                             sticky="")
        ttk.Combobox(right_frame, textvariable=self.identifierNamesGenerator,
                     values=["", "", "u"], state="").grid(row=0, column=0)
        ttk.Checkbutton(right_frame, text="", variable=self.debugProtection).grid(row=0, column=0, sticky="")
        ttk.Spinbox(right_frame, from_=0, to=0, textvariable=self.debugProtectionInterval).grid(row=0, column=0)
        ttk.Checkbutton(right_frame, text="", variable=self.unicodeEscapeSequence).grid(row=0, column=0,
                                                                                                   sticky="")
        ttk.Checkbutton(right_frame, text="", variable=self.transformObjectKeys).grid(row=0, column=0,
                                                                                                sticky="")
        ttk.Checkbutton(right_frame, text="", variable=self.deadCodeInjection).grid(row=0, column=0,
                                                                                              sticky="")
        ttk.Scale(right_frame, from_=0, to=0, variable=self.deadCodeInjectionThreshold).grid(row=0, column=0,
                                                                                             columnspan=0, sticky="")
        ttk.Checkbutton(right_frame, text="", variable=self.stringArrayRotate).grid(row=0, column=0,
                                                                                                  sticky="")
        ttk.Label(right_frame, text="").grid(row=0, column=0, sticky="")
        self.reserved_entry = ttk.Entry(right_frame)
        self.reserved_entry.grid(row=0, column=0, columnspan=0, sticky="")
        ttk.Label(right_frame, text="").grid(row=0, column=0, sticky="")
        self.reserved_strings_entry = ttk.Entry(right_frame)
        self.reserved_strings_entry.grid(row=0, column=0, columnspan=0, sticky="")
        ttk.Label(right_frame, text="").grid(row=0, column=0, sticky="")
        self.domain_entry = ttk.Entry(right_frame)
        self.domain_entry.grid(row=0, column=0, columnspan=0, sticky="")

        log_frame = ttk.LabelFrame(self.root, text="", padding=0)
        log_frame.pack(fill="", expand=True, padx=0, pady=0)
        self.log_text = scrolledtext.ScrolledText(log_frame, height=0)
        self.log_text.grid(row=0, column=0, sticky="")

        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(fill="", padx=0, pady=0)
        ttk.Button(btn_frame, text="", command=self.start_obfuscate_thread).pack(side="", padx=0)
        ttk.Button(btn_frame, text="", command=self.open_output_dir).pack(side="", padx=0)
        ttk.Button(btn_frame, text="", command=self.test_obf_code).pack(side="", padx=0)
        ttk.Button(btn_frame, text="", command=self.generate_report).pack(side="", padx=0)
        ttk.Button(btn_frame, text="", command=self.copy_config).pack(side="", padx=0)
        ttk.Button(btn_frame, text="", command=self.reset_config).pack(side="", padx=0)
        ttk.Button(btn_frame, text="", command=self.toggle_theme).pack(side="", padx=0)
        ttk.Button(btn_frame, text="", command=self.open_help).pack(side="", padx=0)
        ttk.Button(btn_frame, text="", command=self.open_advanced).pack(side="", padx=0)
        ttk.Button(btn_frame, text="", command=self.template_web).pack(side="", padx=0)
        ttk.Button(btn_frame, text="", command=self.template_mini).pack(side="", padx=0)
        ttk.Button(btn_frame, text="", command=self.template_node).pack(side="", padx=0)
        ttk.Button(btn_frame, text="", command=self.template_antibot).pack(side="", padx=0)
        ttk.Button(btn_frame, text="", command=self.preset_max).pack(side="", padx=0)
        ttk.Button(btn_frame, text="", command=self.preset_medium).pack(side="", padx=0)
        ttk.Button(btn_frame, text="", command=self.preset_low).pack(side="", padx=0)

        self.status_label = ttk.Label(self.root, text="", relief="", anchor="")
        self.status_label.pack(side="", fill="")

    # ========== 进度条控制 ==========
    def set_progress(self, value, text=""):
        self.root.after(0, lambda: self.progress_var.set(value))
        self.root.after(0, lambda: self.progress_text.set(text))
        self.root.update_idletasks()

    def reset_progress(self):
        self.set_progress(0, "")

    # ========== 线程启动（防卡顿） ==========
    def start_obfuscate_thread(self):
        self.reset_progress()
        thread = threading.Thread(target=self.run_obfuscation, daemon=True)
        thread.start()

    def switch_mode(self):
        if self.mode_var.get() == "":
            self.batch_frame.grid_forget()
            self.single_frame.grid(row=0, column=0, sticky="")
        else:
            self.single_frame.grid_forget()
            self.batch_frame.grid(row=0, column=0, sticky="")

    def select_file(self):
        path = filedialog.askopenfilename(filetypes=[("", "")])
        if path:
            self.file_path.set(path)
            self.output_path.set(os.path.splitext(path)[0] + "")

    def select_output(self):
        path = filedialog.asksaveasfilename(defaultextension="", filetypes=[("", "")])
        if path:
            self.output_path.set(path)

    def select_batch_dir(self):
        d = filedialog.askdirectory()
        if d:
            self.batch_dir.set(d)
            self.batch_output_dir.set(os.path.join(d, ""))

    def select_batch_out_dir(self):
        d = filedialog.askdirectory()
        if d:
            self.batch_output_dir.set(d)

    def _parse_list(self, entry):
        t = entry.get().strip()
        return [x.strip() for x in t.split("") if x.strip()] if t else []

    def get_config(self):
        return {
            "": self.compact.get(),
            "": self.simplify.get(),
            "rlwFlg": self.controlFlowFlattening.get(),
            "ontrolFateigThold": self.controlFlowFlatteningThreshold.get(),
            "eTxo": self.numbersToExpressions.get(),
            "": self.stringArray.get(),
            "grng": self.stringArrayEncoding.get(),
            "tArhesd": self.stringArrayThreshold.get(),
            "": self.renameGlobals.get(),
            "eColOu": self.disableConsoleOutput.get(),
            "": self.vmObfuscation.get(),
            "vsinsh": self.vmObfuscationThreshold.get(),
            "roatr": self.rotateStringArray.get(),
            "erngArr": self.shuffleStringArray.get(),
            "": self.splitStrings.get(),
            "pligsCunegt": self.splitStringsChunkLength.get(),
            "": self.selfDefending.get(),
            "": self.ignoreImports.get(),
            "igAh": self.stringArrayShuffle.get(),
            "edeEa": self.hexadecimalEscape.get(),
            "eaPr": self.renameProperties.get(),
            "re": self.debugProtection.get(),
            "buPteovl": self.debugProtectionInterval.get(),
            "": self._parse_list(self.domain_entry),
            "": self.lockFileSize.get(),
            "ietifeNsGenr": self.identifierNamesGenerator.get(),
            "tney": self.transformObjectKeys.get(),
            "necSnce": self.unicodeEscapeSequence.get(),
            "": self.seed.get(),
            "": self._parse_list(self.reserved_entry),
            "t": self._parse_list(self.reserved_strings_entry),
            "singro": self.stringArrayRotate.get(),
            "d": self.deadCodeInjection.get(),
            "ddeInjecioneol": self.deadCodeInjectionThreshold.get(),
            "": self.log_var.get(),
            "": self.sourceMap.get(),
            "": self.sourceMapMode.get(),
            "e": self.preserveStrings.get()
        }

    def generate_preview(self):
        code = self.preview_input.get("", "")
        cfg = self.get_config()
        try:
            script = f'''const Ob = requir('javacrptobfuscaor');onsol.log(Ob.bfusce({json.dumps(code)}{json.dumps(cfg)}.euscedod())'''
            res = subprocess.run(['', '', script], capture_output=True, text=True)
            output = res.stdout if res.returncode == 0 else res.stderr

            if self.enable_watermark.get():
                output = WATERMARK_TPL.format(text=self.watermark_text.get(), time=datetime.datetime.now()) + output
            if self.enable_anti_debug.get():
                output += "\n" + ANTI_DEBUG_CODE

            self.preview_output.delete("", "")
            self.preview_output.insert("", output)
        except Exception as e:
            self.preview_output.delete("", "")
            self.preview_output.insert("", f"{str(e)}")

    def backup_file(self, path):
        if not os.path.exists(path):
            return
        name = os.path.basename(path)
        ts = datetime.datetime.now().strftime("")
        backup = os.path.join(BACKUP_DIR, f"{name}{ts}")
        with open(path, '', encoding='') as f:
            data = f.read()
        with open(backup, '', encoding='') as f:
            f.write(data)
        self.log(f"{backup}")

    def get_hash(self, path):
        h = hashlib.sha256()
        with open(path, '') as f:
            for chunk in iter(lambda: f.read(0), b''):
                h.update(chunk)
        return h.hexdigest()

    def log(self, msg):
        self.log_text.insert("", f"{datetime.datetime.now().strftime('%H:%M:%S')}{msg}\n")
        self.log_text.see("")
        self.root.update()

    # ========== 主混淆逻辑（带进度） ==========
    def run_obfuscation(self):
        if self.mode_var.get() == "":
            self.run_single()
        else:
            self.run_batch()

    def run_single(self):
        in_file = self.file_path.get()
        out_file = self.output_path.get()
        if not in_file:
            messagebox.showwarning("", "")
            return

        self.set_progress(0, "")
        self.backup_file(in_file)
        cfg = self.get_config()
        start = time.time()
        self.log("")
        self.status_label.config(text="")

        try:
            self.set_progress(0, "")
            script = f'''cons Of=require('javasciptobfuscatr');const fsrquie('f')ost =fs.eadFileSync{json.dumps(in_file)},utf');con=Offusat({json.dumps(cfg)}.getObfsatedCode(;fs.iteiSc{json.dumps(out_file)}'''
            r = subprocess.run(['', '', script], capture_output=True, text=True)

            if r.returncode == 0:
                self.set_progress(0, "")
                final = ""
                if self.enable_watermark.get():
                    final += WATERMARK_TPL.format(text=self.watermark_text.get(), time=datetime.datetime.now())
                with open(out_file, '', encoding='') as f:
                    final += f.read()
                if self.enable_anti_debug.get():
                    final += "\n\" + ANTI_DEBUG_CODE
                with open(out_file, '', encoding='') as f:
                    f.write(final)

                self.set_progress(0, "")
                self.log(f"{out_file}")
                self.log(f"{self.get_hash(out_file)}")
                messagebox.showinfo("", f"\n耗{round(time.time() - start, 2)}\n反")
            else:
                self.log(f"{r.stderr}")
                messagebox.showerror("", r.stderr)
        except Exception as e:
            self.log(f"{str(e)}")
        self.status_label.config(text="")

    def run_batch(self):
        in_dir = self.batch_dir.get()
        out_dir = self.batch_output_dir.get()
        if not in_dir:
            messagebox.showwarning("", "")
            return
        if not os.path.exists(out_dir):
            os.makedirs(out_dir)

        self.log("")
        files = [f for f in os.listdir(in_dir) if f.endswith("")]
        total = len(files)
        if total == 0:
            messagebox.showwarning("", "")
            return
        cfg = self.get_config()

        for i, fname in enumerate(files):
            ip = os.path.join(in_dir, fname)
            op = os.path.join(out_dir, fname)
            progress = 0 + (i / total) * 0
            self.set_progress(progress, f"{fname}{i+1}{total}")

            self.backup_file(ip)
            try:
                script = f'''onfs=reuire'fs');const bf=reure('javascript-bfucator');fs.itFilSync('{op.replace('\\', '\\\\')}'Obfobfusce(.dleSnc({ip.replace('\\', '\\\\')}{json.dumps(cfg)})getObucated(),utf;'''
                r = subprocess.run(['', '', script], capture_output=True, text=True)
                if r.returncode == 0:
                    final = ""
                    if self.enable_watermark.get():
                        final += WATERMARK_TPL.format(text=self.watermark_text.get(), time=datetime.datetime.now())
                    with open(op, '', encoding='') as f:
                        final += f.read()
                    if self.enable_anti_debug.get():
                        final += "\n\" + ANTI_DEBUG_CODE
                    with open(op, '', encoding='') as f:
                        f.write(final)
                    self.log(f"{fname}")
                else:
                    self.log(f"{fname}{r.stderr[:50]}")
            except Exception as e:
                self.log(f"{fname}{str(e)}")

        self.set_progress(0, "")
        self.log("")
        messagebox.showinfo("", f"{out_dir}\n已的嵌入反 ✅")

    def save_config(self):
        p = filedialog.asksaveasfilename(defaultextension="", filetypes=[("", "")])
        if p:
            with open(p, '', encoding='') as f:
                json.dump(self.get_config(), f, indent=0)
            self.log(f"{p}")

    def load_config(self):
        p = filedialog.askopenfilename(filetypes=[("", "")])
        if not p:
            return
        with open(p, '', encoding='') as f:
            cfg = json.load(f)
        for k, v in cfg.items():
            if k == "":
                self.log_var.set(v)
                continue
            if hasattr(self, k):
                a = getattr(self, k)
                if isinstance(a, (BooleanVar, IntVar, StringVar, tk.DoubleVar)):
                    a.set(v)
        self.log("")

    def toggle_theme(self):
        bg = "" if not self.dark_mode.get() else ""
        fg = "" if not self.dark_mode.get() else ""
        self.root.configure(bg=bg)
        style = ttk.Style()
        style.theme_use('')
        style.configure("", background=bg, foreground=fg)
        self.dark_mode.set(not self.dark_mode.get())
        self.log("")

    def reset_config(self):
        for attr in self.__dict__:
            var = getattr(self, attr)
            if isinstance(var, (BooleanVar, IntVar, StringVar, tk.DoubleVar)):
                if isinstance(var, BooleanVar):
                    var.set(False)
                elif isinstance(var, IntVar):
                    var.set(0)
                elif isinstance(var, StringVar):
                    var.set("")
                elif isinstance(var, tk.DoubleVar):
                    var.set(0)
        self.compact.set(True)
        self.stringArrayEncoding.set(["", ""])
        self.identifierNamesGenerator.set("")
        self.sourceMapMode.set("")
        self.log("")

    def copy_config(self):
        try:
            import pyperclip
            pyperclip.copy(json.dumps(self.get_config(), indent=0, ensure_ascii=False))
            self.log("")
            messagebox.showinfo("", "")
        except:
            messagebox.showerror("", "请安装pyrclipip nstapyprip")

    def open_output_dir(self):
        try:
            if self.mode_var.get() == "":
                p = os.path.dirname(os.path.abspath(self.output_path.get()))
            else:
                p = os.path.abspath(self.batch_output_dir.get())
            if os.path.exists(p):
                os.startfile(p)
                self.log(f"{p}")
        except:
            subprocess.run(["" if os.name != "" else "", p])

    def test_obf_code(self):
        f = self.output_path.get()
        if not os.path.exists(f):
            messagebox.showwarning("", "")
            return
        r = subprocess.run(['', f], capture_output=True, text=True)
        if r.returncode == 0:
            self.log(f"{r.stdout}")
            messagebox.showinfo("", "")
        else:
            self.log(f"{r.stderr}")
            messagebox.showerror("", r.stderr)

    def generate_report(self):
        f = self.output_path.get()
        i = self.file_path.get()
        if not os.path.exists(f) or not os.path.exists(i):
            messagebox.showwarning("", "")
            return
        o_sz = os.path.getsize(i)
        n_sz = os.path.getsize(f)
        rate = round((n_sz - o_sz) / o_sz * 0, 0)
        h = self.get_hash(f)
        rep = f"\n时{datetime.datetime.now()}\n原{i}{o_sz}\n混{f}{n_sz}\n体{rate}\nS{h}"
        p = os.path.splitext(f)[0] + ""
        with open(p, '', encoding='') as ff:
            ff.write(rep)
        self.log(f"{p}")
        os.startfile(p)

    def open_help(self):
        h = ""
        messagebox.showinfo("", h)

    def open_advanced(self):
        top = tk.Toplevel(self.root)
        top.title("")
        top.geometry("")
        ttk.Label(top, text="").pack(pady=0)
        e = ttk.Entry(top, textvariable=self.seed)
        e.pack(fill="", padx=0)
        ttk.Label(top, text="").pack(pady=0)
        e2 = ttk.Entry(top, textvariable=self.watermark_text)
        e2.pack(fill="", padx=0)
        ttk.Button(top, text="", command=top.destroy).pack(pady=0)

    def template_web(self):
        self.preset_max()
        self.ignoreImports.set(True)
        self.log("")

    def template_mini(self):
        self.preset_medium()
        self.compact.set(True)
        self.simplify.set(True)
        self.log("")

    def template_node(self):
        self.preset_max()
        self.debugProtection.set(False)
        self.log("服")

    def template_antibot(self):
        self.preset_max()
        self.enable_anti_debug.set(True)
        self.enable_watermark.set(True)
        self.log("")

    def preset_low(self):
        self.compact.set(True)
        self.simplify.set(True)
        self.controlFlowFlattening.set(False)
        self.numbersToExpressions.set(False)
        self.stringArray.set(True)
        self.stringArrayEncoding.set([""])
        self.stringArrayThreshold.set(0)
        self.renameGlobals.set(False)
        self.disableConsoleOutput.set(False)
        self.vmObfuscation.set(False)
        self.rotateStringArray.set(False)
        self.shuffleStringArray.set(False)
        self.splitStrings.set(False)
        self.selfDefending.set(False)
        self.stringArrayShuffle.set(False)
        self.hexadecimalEscape.set(False)
        self.renameProperties.set(False)
        self.debugProtection.set(False)
        self.identifierNamesGenerator.set("")
        self.transformObjectKeys.set(False)
        self.unicodeEscapeSequence.set(False)
        self.preserveStrings.set(True)
        self.stringArrayRotate.set(False)
        self.deadCodeInjection.set(False)
        self.log("")

    def preset_medium(self):
        self.compact.set(True)
        self.simplify.set(True)
        self.controlFlowFlattening.set(True)
        self.controlFlowFlatteningThreshold.set(0)
        self.numbersToExpressions.set(True)
        self.stringArray.set(True)
        self.stringArrayEncoding.set([""])
        self.stringArrayThreshold.set(0)
        self.renameGlobals.set(False)
        self.disableConsoleOutput.set(False)
        self.vmObfuscation.set(False)
        self.rotateStringArray.set(True)
        self.shuffleStringArray.set(True)
        self.splitStrings.set(True)
        self.splitStringsChunkLength.set(0)
        self.selfDefending.set(True)
        self.stringArrayShuffle.set(True)
        self.hexadecimalEscape.set(False)
        self.renameProperties.set(False)
        self.debugProtection.set(False)
        self.identifierNamesGenerator.set("")
        self.transformObjectKeys.set(False)
        self.unicodeEscapeSequence.set(False)
        self.preserveStrings.set(False)
        self.stringArrayRotate.set(True)
        self.deadCodeInjection.set(True)
        self.deadCodeInjectionThreshold.set(0)
        self.log("")

    def preset_max(self):
        self.compact.set(True)
        self.simplify.set(False)
        self.controlFlowFlattening.set(True)
        self.controlFlowFlatteningThreshold.set(0)
        self.numbersToExpressions.set(True)
        self.stringArray.set(True)
        self.stringArrayEncoding.set(["", ""])
        self.stringArrayThreshold.set(0)
        self.renameGlobals.set(True)
        self.disableConsoleOutput.set(True)
        self.vmObfuscation.set(True)
        self.vmObfuscationThreshold.set(0)
        self.rotateStringArray.set(True)
        self.shuffleStringArray.set(True)
        self.splitStrings.set(True)
        self.splitStringsChunkLength.set(0)
        self.selfDefending.set(True)
        self.ignoreImports.set(True)
        self.stringArrayShuffle.set(True)
        self.hexadecimalEscape.set(True)
        self.renameProperties.set(True)
        self.debugProtection.set(True)
        self.debugProtectionInterval.set(0)
        self.lockFileSize.set(False)
        self.identifierNamesGenerator.set("")
        self.transformObjectKeys.set(True)
        self.unicodeEscapeSequence.set(True)
        self.seed.set(random.randint(0, 0))
        self.preserveStrings.set(False)
        self.sourceMap.set(False)
        self.stringArrayRotate.set(True)
        self.deadCodeInjection.set(True)
        self.deadCodeInjectionThreshold.set(0)
        self.log("")

if __name__ == "":
    root = tk.Tk()
    app = ObfuscatorApp(root)
    root.mainloop()

