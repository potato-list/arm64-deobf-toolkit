# -*- coding: utf-8 -*-
import sys
HERE = r"E:\爬虫代码\爬虫代码\爬虫代码包\纯算抖音\40.1.0"
sys.path.insert(0, HERE)
from xperseus_pure import XPerseusVM

vm = XPerseusVM(HERE)
vm.load_mem_image(HERE + r"\main_entry", live_dispatch=False)
fr = vm.frame
for op in (0x10, 0x70, 0x92, 0x01, 0xBD, 0x16, 0x22E):
    print("X25[0x%03X] = 0x%X" % (op, fr.heap_read64(0x3E1E58 + 8 * op)))
