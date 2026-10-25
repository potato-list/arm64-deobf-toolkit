from miasm.analysis.binary import Container
from miasm.analysis.machine import Machine
from miasm.core.locationdb import LocationDB
from miasm.ir.symbexec import SymbolicExecutionEngine


soPath = "libsgmainso-6.7.260202.so"
loc_db = LocationDB()
container = Container.from_stream(open(soPath, "rb"), loc_db)
machine = Machine("aarch64l")

start_addr = 0x1256A0

mdis = machine.dis_engine(container.bin_stream, loc_db=loc_db)
asm_cfg = mdis.dis_multiblock(start_addr)
ira = machine.ira(mdis.loc_db)
ir_cfg = ira.new_ircfg_from_asmcfg(asm_cfg)
sb = SymbolicExecutionEngine(ira)
sb.run_at(ir_cfg, start_addr, step=True)












