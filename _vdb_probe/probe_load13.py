# -*- coding: utf-8 -*-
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

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.SetDllDirectoryW(dll_dir)
vdb = ctypes.CDLL(os.path.join(dll_dir, "vdb.dll"))

sys.stdout.write("InitVistaDB\n"); sys.stdout.flush()
vdb.InitVistaDB.restype = c_void_p
vdb.InitVistaDB.argtypes = []
print("init", hex(vdb.InitVistaDB() or 0))

sys.stdout.write("CreateNewModel\n"); sys.stdout.flush()
vdb.VdbCreateNewModel.restype = c_void_p
vdb.VdbCreateNewModel.argtypes = []
model = vdb.VdbCreateNewModel()
print("model", hex(model or 0))

path_b = v13.encode("ascii")

# ONLY try the most likely LoadFile signature once
sys.stdout.write("VdbLoadFile(model, path)\n"); sys.stdout.flush()
vdb.VdbLoadFile.restype = c_int
vdb.VdbLoadFile.argtypes = [c_void_p, c_char_p]
try:
    rc = vdb.VdbLoadFile(model, path_b)
    print("LoadFile rc", rc)
except Exception as e:
    print("LoadFile EXC", e)
    traceback.print_exc()
    # try ImportModelNoAppend as only other attempt
    sys.stdout.write("ImportModelNoAppend\n"); sys.stdout.flush()
    try:
        vdb.VdbImportModelNoAppend.restype = c_void_p
        vdb.VdbImportModelNoAppend.argtypes = [c_char_p]
        m2 = vdb.VdbImportModelNoAppend(path_b)
        print("NoAppend", hex(m2 or 0))
        if m2:
            model = m2
    except Exception as e2:
        print("NoAppend EXC", e2)
        traceback.print_exc()

sys.stdout.write("GetCurrentModel\n"); sys.stdout.flush()
vdb.VdbGetCurrentModel.restype = c_void_p
vdb.VdbGetCurrentModel.argtypes = []
cur = vdb.VdbGetCurrentModel()
print("current", hex(cur or 0))
active = cur or model

sys.stdout.write("ExportPC\n"); sys.stdout.flush()
try:
    vdb.VdbExportElementsInPCFormat.restype = c_int
    vdb.VdbExportElementsInPCFormat.argtypes = [c_void_p, c_char_p]
    rc = vdb.VdbExportElementsInPCFormat(active, out_pc.encode("ascii"))
    print("ExportPC", rc, "exists", os.path.isfile(out_pc),
          "size", os.path.getsize(out_pc) if os.path.isfile(out_pc) else 0)
except Exception as e:
    print("ExportPC EXC", e)
    traceback.print_exc()

try:
    vdb.VdbExportModel.restype = c_int
    vdb.VdbExportModel.argtypes = [c_void_p, c_char_p]
    out2 = out_pc.replace(".pc", "2.pc")
    rc = vdb.VdbExportModel(active, out2.encode("ascii"))
    print("ExportModel", rc, os.path.isfile(out2))
except Exception as e:
    print("ExportModel EXC", e)

print("done")
