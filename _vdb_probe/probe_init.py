# -*- coding: utf-8 -*-
from __future__ import print_function
import ctypes, os, sys, traceback
from ctypes import c_void_p, c_char_p, c_int, POINTER, byref

dll_dir = r"C:\Program Files\ESI Group\PAM-COMPOSITES\2018.0\PAM-RTM\DMP\datacast_vdb"
vdb_path = r"D:\08-Benchmark\01-Composites\01-RTM\01-Visual-RTM-2018\DATA_Case01\Reference\Case_01b.vdb"
out_dir = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe"

os.environ["PATH"] = dll_dir + os.pathsep + os.environ.get("PATH", "")
os.environ["VISTA_APPL_DIR"] = dll_dir
os.environ["VISTA_RES_DIR"] = dll_dir
os.environ["UNIT_RES_DIR"] = dll_dir
# also point to vdb_res if present
res = os.path.join(dll_dir, "vdb_res")
if os.path.isdir(res):
    os.environ["VISTA_RES_DIR"] = res
os.chdir(dll_dir)

print("Loading...")
vdb = ctypes.CDLL(os.path.join(dll_dir, "vdb.dll"))

# Try InitVistaDB / InitVistaDataBase
for name in ["InitVistaDB", "InitVistaDataBase", "ApplReadInitFile"]:
    try:
        fn = getattr(vdb, name)
        print("found", name, fn)
    except AttributeError:
        print("missing", name)

# InitVistaDB - guess void or int ()
try:
    vdb.InitVistaDB.restype = c_int
    vdb.InitVistaDB.argtypes = []
    rc = vdb.InitVistaDB()
    print("InitVistaDB() ->", rc)
except Exception:
    traceback.print_exc()

try:
    vdb.InitVistaDataBase.restype = c_int
    vdb.InitVistaDataBase.argtypes = []
    rc = vdb.InitVistaDataBase()
    print("InitVistaDataBase() ->", rc)
except Exception:
    traceback.print_exc()

# After init, try create + load
try:
    vdb.VdbCreateNewModel.restype = c_void_p
    vdb.VdbCreateNewModel.argtypes = []
    model = vdb.VdbCreateNewModel()
    print("VdbCreateNewModel ->", hex(model) if model else model)
except Exception:
    traceback.print_exc()
    model = None

path_b = vdb_path.encode("ascii")
# VdbLoadFile
for args, label, call in [
    ([c_char_p], "path", lambda: vdb.VdbLoadFile(path_b)),
    ([c_void_p, c_char_p], "model,path", lambda: vdb.VdbLoadFile(model, path_b)),
]:
    try:
        vdb.VdbLoadFile.restype = c_int
        vdb.VdbLoadFile.argtypes = args
        if "model" in label and not model:
            print("skip", label)
            continue
        rc = call()
        print("VdbLoadFile", label, "->", rc)
    except Exception as e:
        print("VdbLoadFile", label, "EXC", e)

# VdbImportModel
try:
    vdb.VdbImportModel.restype = c_void_p
    vdb.VdbImportModel.argtypes = [c_char_p]
    m2 = vdb.VdbImportModel(path_b)
    print("VdbImportModel(path) ->", hex(m2) if m2 else m2)
except Exception as e:
    print("VdbImportModel EXC", e)

# VdbExportElementsInPCFormat / VdbExportFile
export_pc = os.path.join(out_dir, "export.pc").encode("ascii")
export_vdb = os.path.join(out_dir, "export_out.vdb").encode("ascii")
for name in ["VdbExportElementsInPCFormat", "VdbExportFile", "VdbExportModel", "DbsSaveToFile"]:
    try:
        fn = getattr(vdb, name)
        print("have", name)
    except AttributeError:
        pass
