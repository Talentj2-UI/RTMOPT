# -*- coding: utf-8 -*-
from __future__ import print_function
import ctypes, os, sys, traceback
from ctypes import c_void_p, c_char_p, c_int

work = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\ve_work"
vdb_path = r"D:\08-Benchmark\01-Composites\01-RTM\01-Visual-RTM-2018\DATA_Case01\Reference\Case_01b.vdb"
out_dir = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe"

# Ensure flat utlsym.res
res = os.path.join(work, "vdb_res", "utlsym.res")
flat = os.path.join(work, "utlsym.res")
if os.path.isfile(res) and not os.path.isfile(flat):
    import shutil
    shutil.copy2(res, flat)

os.environ["PATH"] = work + os.pathsep + os.environ.get("PATH", "")
os.environ["VISTA_APPL_DIR"] = work + os.sep
os.environ["VISTA_RES_DIR"] = work + os.sep
os.environ["UNIT_RES_DIR"] = work + os.sep
os.chdir(work)
print("cwd", work)
print("utlsym flat", os.path.isfile(flat), "vdb.dll", os.path.isfile(os.path.join(work, "vdb.dll")))

# Use kernel32 AddDllDirectory if available
try:
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.SetDllDirectoryW(work)
except Exception as e:
    print("SetDllDirectory", e)

vdb = ctypes.CDLL(os.path.join(work, "vdb.dll"))
print("loaded vdb.dll")

def try_call(label, fn):
    try:
        r = fn()
        print(label, "->", hex(r) if isinstance(r, int) and r > 0xFFFF else r)
        return r
    except Exception as e:
        print(label, "EXC", e)
        traceback.print_exc()
        return None

vdb.InitVistaDB.restype = c_int
vdb.InitVistaDB.argtypes = []
try_call("InitVistaDB", lambda: vdb.InitVistaDB())

vdb.InitVistaDataBase.restype = c_int
vdb.InitVistaDataBase.argtypes = []
try_call("InitVistaDataBase", lambda: vdb.InitVistaDataBase())

vdb.VdbCreateNewModel.restype = c_void_p
vdb.VdbCreateNewModel.argtypes = []
model = try_call("VdbCreateNewModel", lambda: vdb.VdbCreateNewModel())

path_b = vdb_path.encode("ascii")
vdb.VdbImportModel.restype = c_void_p
vdb.VdbImportModel.argtypes = [c_char_p]
m2 = try_call("VdbImportModel", lambda: vdb.VdbImportModel(path_b))

vdb.VdbLoadFile.restype = c_int
vdb.VdbLoadFile.argtypes = [c_char_p]
try_call("VdbLoadFile(path)", lambda: vdb.VdbLoadFile(path_b))

vdb.VdbGetCurrentModel.restype = c_void_p
vdb.VdbGetCurrentModel.argtypes = []
cur = try_call("VdbGetCurrentModel", lambda: vdb.VdbGetCurrentModel())

active = m2 or cur or model
print("active model", hex(active) if active else None)

if active:
    out_pc = os.path.join(out_dir, "mesh_export.pc")
    out_b = out_pc.encode("ascii")
    # ExportElementsInPCFormat
    try:
        vdb.VdbExportElementsInPCFormat.restype = c_int
        vdb.VdbExportElementsInPCFormat.argtypes = [c_void_p, c_char_p]
        rc = vdb.VdbExportElementsInPCFormat(active, out_b)
        print("ExportPC", rc, "exists", os.path.isfile(out_pc), "size", os.path.getsize(out_pc) if os.path.isfile(out_pc) else 0)
    except Exception as e:
        print("ExportPC EXC", e)

    try:
        vdb.VdbExportFile.restype = c_int
        vdb.VdbExportFile.argtypes = [c_void_p, c_char_p]
        out2 = os.path.join(out_dir, "mesh_export2.pc").encode("ascii")
        rc = vdb.VdbExportFile(active, out2)
        print("ExportFile", rc)
    except Exception as e:
        print("ExportFile EXC", e)

    # VdbGetExtents
    try:
        class Point(ctypes.Structure):
            _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double), ("z", ctypes.c_double)]
        # unknown signature - skip
    except Exception:
        pass

print("done")
