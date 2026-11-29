# -*- coding: utf-8 -*-
"""One-shot: InitVistaDB -> CreateModel -> LoadFile(13.5 vdb) -> Export PC."""
from __future__ import print_function
import ctypes, os, sys, traceback
from ctypes import c_void_p, c_char_p, c_int

dll_dir = r"C:\Program Files\ESI Group\PAM-COMPOSITES\2018.0\PAM-RTM\DMP\datacast_vdb"
work = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\ve_work"
v13 = r"D:\08-Benchmark\01-Composites\01-RTM\01-Visual-RTM-2018\DATA_Case01\Reference\01b\Case_01b.vdb"
out_pc = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\mesh.pc"

os.environ["PATH"] = dll_dir + os.pathsep + work + os.pathsep + os.environ.get("PATH", "")
os.environ["VISTA_APPL_DIR"] = work + os.sep
os.environ["VISTA_RES_DIR"] = work + os.sep
os.environ["UNIT_RES_DIR"] = work + os.sep
os.chdir(work)

sys.stdout.write("SetDllDirectory\n"); sys.stdout.flush()
ctypes.WinDLL("kernel32").SetDllDirectoryW(dll_dir)

sys.stdout.write("CDLL\n"); sys.stdout.flush()
vdb = ctypes.CDLL(os.path.join(dll_dir, "vdb.dll"))
sys.stdout.write("loaded\n"); sys.stdout.flush()

vdb.InitVistaDB.restype = c_void_p
vdb.InitVistaDB.argtypes = []
sys.stdout.write("InitVistaDB\n"); sys.stdout.flush()
init = vdb.InitVistaDB()
sys.stdout.write("init=%s\n" % hex(init or 0)); sys.stdout.flush()

vdb.VdbCreateNewModel.restype = c_void_p
vdb.VdbCreateNewModel.argtypes = []
model = vdb.VdbCreateNewModel()
sys.stdout.write("model=%s\n" % hex(model or 0)); sys.stdout.flush()

# Try LoadFile
vdb.VdbLoadFile.restype = c_int
vdb.VdbLoadFile.argtypes = [c_void_p, c_char_p]
sys.stdout.write("LoadFile\n"); sys.stdout.flush()
try:
    rc = vdb.VdbLoadFile(model, v13.encode("ascii"))
    sys.stdout.write("LoadFile rc=%s\n" % rc); sys.stdout.flush()
except Exception:
    traceback.print_exc()
    sys.stdout.write("trying ImportModelNoAppend\n"); sys.stdout.flush()
    vdb.VdbImportModelNoAppend.restype = c_void_p
    vdb.VdbImportModelNoAppend.argtypes = [c_char_p]
    model = vdb.VdbImportModelNoAppend(v13.encode("ascii"))
    sys.stdout.write("NoAppend model=%s\n" % hex(model or 0)); sys.stdout.flush()

vdb.VdbGetCurrentModel.restype = c_void_p
vdb.VdbGetCurrentModel.argtypes = []
cur = vdb.VdbGetCurrentModel()
sys.stdout.write("current=%s\n" % hex(cur or 0)); sys.stdout.flush()
active = cur or model

vdb.VdbExportElementsInPCFormat.restype = c_int
vdb.VdbExportElementsInPCFormat.argtypes = [c_void_p, c_char_p]
sys.stdout.write("ExportPC\n"); sys.stdout.flush()
rc = vdb.VdbExportElementsInPCFormat(active, out_pc.encode("ascii"))
sys.stdout.write("ExportPC rc=%s exists=%s\n" % (rc, os.path.isfile(out_pc))); sys.stdout.flush()
if os.path.isfile(out_pc):
    sys.stdout.write("size=%s\n" % os.path.getsize(out_pc)); sys.stdout.flush()
    with open(out_pc, "rb") as f:
        sys.stdout.write(f.read(500).decode("ascii", "replace") + "\n"); sys.stdout.flush()
sys.stdout.write("done\n"); sys.stdout.flush()
