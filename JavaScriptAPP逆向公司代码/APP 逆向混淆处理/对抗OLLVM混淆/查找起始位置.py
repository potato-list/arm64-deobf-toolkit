import loguru
from miasm.analysis.binary import Container
from miasm.analysis.machine import Machine
from miasm.core.locationdb import LocationDB
from funcEngine import FuncExecutionEngine
soPath = r"E:\爬虫代码\爬虫代码\爬虫代码包\爬虫核心代码包（新版）\js代码包\APP 逆向混淆处理\对抗OLLVM混淆\libmetasec_ml.so"
loc_db = LocationDB()
container = Container.from_stream(open(soPath, "rb"), loc_db)
machine = Machine("aarch64l")
start_addr = 0x2E01B8
mdis = machine.dis_engine(container.bin_stream, loc_db=loc_db)
ira = machine.ira(mdis.loc_db)
STACK_BASE = 0x10000000
STACK_SIZE = 0x10000
sb = FuncExecutionEngine(ira)
sb.run_at_into_func(mdis, ira, start_addr, step=True)
print(sb)



# python 查找起始位置.py > 日志.txt
