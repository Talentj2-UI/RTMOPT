# -*- coding: utf-8 -*-
from __future__ import print_function
import ctypes, os, sys, traceback
from ctypes import c_void_p, c_char_p, c_int, c_double, POINTER

dll_dir = r"C:\Program Files\ESI Group\PAM-COMPOSITES\2018.0\PAM-RTM\DMP\datacast_vdb"
work = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\ve_work"
v13 = r"D:\08-Benchmark\01-Composites\01-RTM\01-Visual-RTM-2018\DATA_Case01\Reference\01b\Case_01b.vdb"
out_pc = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\mesh.pc"
prefix = v13[:-4]

os.environ["PATH"] = dll_dir + os.pathsep + work + os.pathsep + os.environ.get("PATH", "")
os.environ["VISTA_APPL_DIR"] = work + os.sep
os.environ["VISTA_RES_DIR"] = work + os.sep
os.environ["UNIT_RES_DIR"] = work + os.sep
os.chdir(work)
ctypes.WinDLL("kernel32").SetDllDirectoryW(dll_dir)

# Load datacast first (pulls in deps / inits differently), then vdb
sys.stdout.write("load datacast.dll\n"); sys.stdout.flush()
dc = ctypes.CDLL(os.path.join(dll_dir, "datacast.dll"))
sys.stdout.write("load vdb.dll\n"); sys.stdout.flush()
vdb = ctypes.CDLL(os.path.join(dll_dir, "vdb.dll"))

# ApplicationInitGivenSatelliteDM
sys.stdout.write("AppInit\n"); sys.stdout.flush()
try:
    vdb.ApplicationInitGivenSatelliteDM.restype = c_int
    vdb.ApplicationInitGivenSatelliteDM.argtypes = [c_void_p]
    print("AppInit", vdb.ApplicationInitGivenSatelliteDM(None))
except Exception:
    traceback.print_exc()

sys.stdout.write("InitVistaDB\n"); sys.stdout.flush()
vdb.InitVistaDB.restype = c_void_p
vdb.InitVistaDB.argtypes = []
print("InitVistaDB", hex(vdb.InitVistaDB() or 0))

sys.stdout.write("InitVistaDataBase\n"); sys.stdout.flush()
try:
    vdb.InitVistaDataBase.restype = c_int
    vdb.InitVistaDataBase.argtypes = []
    print("InitVistaDataBase", vdb.InitVistaDataBase())
except Exception:
    traceback.print_exc()

# ExecuteDatacast does full pipeline including load - call it for -d
sys.stdout.write("ExecuteDatacast\n"); sys.stdout.flush()
dc.ExecuteDatacast.restype = c_int
dc.ExecuteDatacast.argtypes = [c_char_p, c_int, c_char_p]
rc = dc.ExecuteDatacast(prefix.encode("ascii"), 20180, b"-d")
print("ExecuteDatacast", rc)

# After datacast, get current model and export PC
vdb.VdbGetCurrentModel.restype = c_void_p
vdb.VdbGetCurrentModel.argtypes = []
cur = vdb.VdbGetCurrentModel()
print("current after datacast", hex(cur or 0))

if cur:
    vdb.VdbExportElementsInPCFormat.restype = c_int
    vdb.VdbExportElementsInPCFormat.argtypes = [c_void_p, c_char_p]
    rc = vdb.VdbExportElementsInPCFormat(cur, out_pc.encode("ascii"))
    print("ExportPC", rc, os.path.isfile(out_pc))
    if os.path.isfile(out_pc):
        print("size", os.path.getsize(out_pc))
        print(open(out_pc, "rb").read(800))

# Also try ExportUNFFile from datacast
sys.stdout.write("ExportUNFFile\n"); sys.stdout.flush()
try:
    dc.ExportUNFFile.restype = c_int
    dc.ExportUNFFile.argtypes = [c_char_p, c_char_p]
    out_unf = out_pc.replace(".pc", "_exp.unf")
    print("ExportUNF", dc.ExportUNFFile(v13.encode("ascii"), out_unf.encode("ascii")), os.path.isfile(out_unf))
except Exception:
    traceback.print_exc()

print("done")
