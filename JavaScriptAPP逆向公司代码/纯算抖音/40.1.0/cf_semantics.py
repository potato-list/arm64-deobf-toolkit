# -*- coding: utf-8 -*-
"""M0 CF 语义库: CF 地址 -> Python 实现映射。

协议 (sub_358E14 / sub_2E6694 汇编确认):
  进入: sec64_a[frame[0]] = (i64)(i32)frame.pc   # PC 存档
  M0:   CF(frame)  ->  frame.pc = (u32)sec64_a[frame[0]]  # PC 恢复
  slot 读取: sub_2E5D1C(a1,n) = *(frame + 0x6070 + 8*n)
  slot 写入: sub_2E5D28(a1,n,v) = *(frame + 0x6070 + 8*n) = v

std::string 对象布局 (off_3CDC38 vtable):
  +0x00 vtable, +0x08 cap, +0x0C size(u32), +0x10 data_ptr
  (sub_272F88 构造: cap=len+1, size=len, data=malloc(len+1))
"""
import struct

# ---- 语义 ID ----
S_CLEAR = "clear"          # slot8 对象析构/清空
S_INIT_EMPTY = "init"      # slot8 = 新空串
S_FILL = "fill"            # slot8 = bytes([slot9&0xFF]) * slot10
S_FROM_CSTR = "cstr"       # slot8 = string(以 slot9 为 data 指针的 C 串)
S_COPY = "copy"            # slot8 = string 拷贝自 slot9 对象
S_1CHAR = "chr1"           # slot8 = string(chr(slot9&0xFF))
S_MOVE = "move"            # slot6 = move_assign(slot8 <- slot9)
S_MEMMOVE = "memmove"      # slot6 = memmove(slot8, slot9, slot10)
S_RAND = "rand"            # slot6 = rand()
S_MAPGET = "map_get"       # slot6 = map_find(slot8, slot9) or 694367
S_BOOL8 = "bool_28d7a0"    # slot6 = f(slot9)&1 (经 slot8 obj)
S_BOOL9 = "bool_177f58"    # slot6 = f(slot8)&1
S_MEMSET = "memset_g"      # slot[f4] = memset(slot[f1], slot[f1+1], slot[f1+2])
S_MGR = "mgr_17b894"       # slot6 = manager(slot8)
S_DUAL = "dual_2d1330"     # slot6,slot7 = f(slot8,slot9,slot10)
S_APPEND = "app_2733c4"    # sub_2733C4(slot9, slot10)
S_HASH = "hash_176b38"     # sub_176B38(slot8)
S_UNK_177F84 = "u177f84"   # slot6 = f(slot8, slot9)
S_UNK_2D1038 = "u2d1038"   # slot6 = f(slot8, slot9)
S_NESTVM = "nest_vm"       # sub_2D7204 嵌套 VM (slot19=X8...)
S_SINGLETON_A = "singleton_a"  # sub_17700C: slot6 = qword_458880 (惰性 hdr16+buf320)
S_SINGLETON_B = "singleton_b"  # sub_17C078: slot6 = qword_458AD0 (惰性 hdr16+buf160)
S_FETCH_ADD = "fetch_add"      # 0x33CBB0: ptr=slot[f1] 地址, old=*ptr, *ptr+=slot[f1+1], slot[f4]=old
S_LOCK = "lock_3aa7b8"         # sub_3AA7B8: 单线程 mutex lock, slot6=1
S_UNLOCK = "unlock_3aa910"     # sub_3AA910: 单线程 mutex unlock, no-op
S_CXAATEXIT = "atexit"         # __cxa_atexit: 注册忽略, slot6=0

# ---- 2026-09-04 新增: golden 主路径 pc>=209 缺失 CF ----
S_SPPTR_COPY = "spptr_copy"   # sub_2D1280: shared_ptr 拷贝 (dst[0]=src[0], dst[1]=src[1], ++ctrl)
S_GUARD_GET = "guard_get"     # sub_298068/sub_297D10: 混淆VM, slot6=slot8
S_VOID = "void"              # 无 slot 变化的 CF (构造/析构/写内存等)
S_MAP_FIND = "map_find"       # sub_281798: hash map find-or-insert, miss=0
S_CAS8 = "cas8"              # sub_3C0F50: 1-byte atomic CAS (参数化 f1/f4)
S_CAS64 = "cas64"            # sub_3C1250: 64-bit atomic CAS (参数化 f1/f4)
S_SINGLETON_C = "singleton_c" # sub_2BA118: 全局单例 slot6=*(0x4669C8)
S_TIME_SEC = "time_sec"       # sub_298BB0: time()/1000 -> slot6=entry_time
S_BOOL1 = "bool1"            # sub_2D4748: slot6=1

# CF 地址 -> 语义 (从反编译; 同模板多地址)
CF_SEM = {
    # string_clear (sub_2730FC)
    0x2D9C48: S_CLEAR, 0x2D79AC: S_CLEAR, 0x2DD60C: S_CLEAR,
    0x2D1CF0: S_CLEAR, 0x2DCA64: S_CLEAR,
    # string_init_empty (sub_272DF0)
    0x2DA0B8: S_INIT_EMPTY, 0x2DD688: S_INIT_EMPTY, 0x2D7CE8: S_INIT_EMPTY,
    # string_fill (sub_272EB8)
    0x2D9FC8: S_FILL, 0x2DD470: S_FILL,
    # string_from_cstr (sub_272F88)
    0x2D9C0C: S_FROM_CSTR, 0x2D1EEC: S_FROM_CSTR,
    0x2D7944: S_FROM_CSTR, 0x2DDA64: S_FROM_CSTR,
    # string_copy (sub_273024)
    0x2D1B38: S_COPY, 0x2DC908: S_COPY,
    # string_1char (sub_272F30)
    0x2D7C38: S_1CHAR,
    # string move-assign (sub_196E74)
    0x2DA0D0: S_MOVE, 0x2DD624: S_MOVE,
    # memmove (sub_3A6080)
    0x2DA9B0: S_MEMMOVE, 0x2DD4C0: S_MEMMOVE, 0x2D5940: S_MEMMOVE,
    # rand (sub_2998AC)
    0x2DA19C: S_RAND, 0x2DD7BC: S_RAND,
    # map get (sub_281700)
    0x2D9BC0: S_MAPGET,
    # bool ops
    0x2DA2E0: S_BOOL8, 0x2D9CBC: S_BOOL9,
    # memset 通用 (frame 参数化)
    0x33C3B4: S_MEMSET,
    # manager (sub_17B894)
    0x2DA984: S_MGR,
    # dual out (sub_2D1330)
    0x2D7C74: S_DUAL,
    # append-ish (sub_2733C4)
    0x2DD5BC: S_APPEND,
    # hash-ish (sub_176B38)
    0x2DD670: S_HASH, 0x2D9D24: S_HASH, 0x2DC944: S_HASH,
    # unknown (已移除 stub 映射, 走 replay)
    # 0x2D9CE8: S_UNK_177F84,   # 不在主路径, 保留 stub
    # 0x2D2130: S_UNK_2D1038,   # hash map find, golden 有 replay, 走 replay
    # 嵌套 VM (sub_2D7204)
    0x2DA11C: S_NESTVM,
    # ---- 2026-09-04 新增: golden trace 主路径 CF (sub_2E5D1C=读slot n, sub_2E5D28=写slot n) ----
    # 单例 B: sub_17C078 惰性创建 hdr(16)+buf(160 清零)+refcnt(4)=1, qword_458AD0=hdr
    #   golden pc=77: slot6=0x3006A560 (_ALLOC_BASE 起首次分配), buf=0x3006A590
    0x2D1DB0: S_SINGLETON_B,
    # 单例 A: sub_17700C 惰性创建 hdr(16)+buf(320), qword_458880=hdr
    #   golden pc=237/333: slot6=0x30001230 (image 已初始化, 读全局即精确复现)
    0x2D1FA8: S_SINGLETON_A,
    # 原子 fetch-add: sub_3C1860(slot[f1+1], *(u64*)slot[f1]) -> old; slot[f4]=old
    0x33CBB0: S_FETCH_ADD,
    # string move-assign (sub_196E74) 另一 thunk
    0x2D1CA4: S_MOVE,
    # string fill (sub_272EB8) 另一 thunk (obj=slot8, ch=slot9, n=slot10)
    0x2D1B74: S_FILL,
    # string 1char (sub_272F30) 另一 thunk
    0x2D2570: S_1CHAR,
    # string init_empty (sub_272DF0) 另一 thunk
    0x2D1BC4: S_INIT_EMPTY,
    # hash (sub_176B38) 另一 thunk
    0x2D1C28: S_HASH,
    # 单线程锁原语 (sub_3AA7B8 恒成功 / sub_3AA910 no-op / __cxa_atexit 忽略)
    0x2D21F4: S_LOCK,
    0x2D2220: S_UNLOCK,
    0x2D2274: S_CXAATEXIT,
    # ---- 2026-09-04 新增: golden 主路径 pc>=209 缺失 CF ----
    # shared_ptr 拷贝 (sub_2D1280 via thunk 0x2D23E0): dst[0]=src[0], dst[1]=src[1], ++ctrl
    0x2D23E0: S_SPPTR_COPY,
    # guard_get (sub_298068 via 0x2D1EA0, sub_297D10 via 0x2D2048): slot6=slot8
    0x2D1EA0: S_GUARD_GET, 0x2D2048: S_GUARD_GET,
    # void (无 slot 变化): 构造/析构/async/写内存
    0x2D1F28: S_VOID,   # sub_289210 task ctor
    0x2D1D5C: S_VOID,   # sub_2C8AE8
    0x2D20E0: S_VOID,   # sub_281BBC async
    0x2D268C: S_VOID,   # sub_2D1A04 string format
    0x2D2534: S_VOID,   # sub_1976F4 string find
    0x2D2238: S_VOID,   # loc_1943A0 spptr release
    0x2D1B00: S_VOID,   # sub_28FA00 spptr copy to X8
    0x2D1C40: S_VOID,   # loc_192840 spptr release
    0x2D1D74: S_VOID,   # sub_2D0760 obj reset (写内存)
    0x2D238C: S_VOID,   # sub_17FF48 spptr release
    0x2D2018: S_VOID,   # sub_2893D4 dtor
    0x2D2030: S_VOID,   # sub_176BF8 spptr release+get
    # 0x2D2300: time_ms (sub_2C8B78), 走 replay (运行时值无法纯算)
    0x2D2620: S_VOID,   # sub_2BBC44
    0x2D1D08: S_VOID,   # sub_2D8890 async task
    0x2D1D44: S_VOID,   # sub_2D0708 multi-string dtor
    # map find (sub_281798 via 0x2D1FCC): slot6=0 (miss)
    0x2D1FCC: S_MAP_FIND,
    # atomic CAS 8-bit (sub_3C0F50 via 0x33C8C4): 参数化 f1/f4
    0x33C8C4: S_CAS8,
    # atomic CAS 64-bit (sub_3C1250 via 0x33C99C): 参数化 f1/f4
    0x33C99C: S_CAS64,
    # singleton C (sub_2BA118 via 0x2D1AB0): slot6=*(0x466000+314*8)=*(0x4669C8)
    0x2D1AB0: S_SINGLETON_C,
    # time sec (sub_298BB0 via 0x2D1AD4): slot6=entry_time_int
    0x2D1AD4: S_TIME_SEC,
    # bool1 (sub_2D4748 via 0x2D1BDC): slot6=1
    0x2D1BDC: S_BOOL1,
}

# 未覆盖 CF 的默认处理
UNKNOWN = "unknown"
