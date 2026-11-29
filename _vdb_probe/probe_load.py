# -*- coding: utf-8 -*-
from __future__ import print_function
import ctypes, os, sys, traceback
from ctypes import c_void_p, c_char_p, c_int, c_double, POINTER, byref

dll_dir = r"C:\Program Files\ESI Group\PAM-COMPOSITES\2018.0\PAM-RTM\DMP\datacast_vdb"
work = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\ve_work"
vdb_path = r"D:\08-Benchmark\01-Composites\01-RTM\01-Visual-RTM-2018\DATA_Case01\Reference\Case_01b.vdb"
out_dir = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe"
v13 = r"D:\08-Benchmark\01-Composites\01-RTM\01-Visual-RTM-2018\DATA_Case01\Reference\01b\Case_01b.vdb"

os.environ["PATH"] = dll_dir + os.pathsep + work + os.pathsep + os.environ.get("PATH", "")
os.environ["VISTA_APPL_DIR"] = work + os.sep
os.environ["VISTA_RES_DIR"] = work + os.sep
os.environ["UNIT_RES_DIR"] = work + os.sep
os.chdir(work)

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.SetDllDirectoryW(dll_dir)
vdb = ctypes.CDLL(os.path.join(dll_dir, "vdb.dll"))

vdb.InitVistaDB.restype = c_void_p
vdb.InitVistaDB.argtypes = []
init = vdb.InitVistaDB()
print("InitVistaDB", hex(init) if init else init)

vdb.VdbCreateNewModel.restype = c_void_p
vdb.VdbCreateNewModel.argtypes = []
model = vdb.VdbCreateNewModel()
print("model", hex(model) if model else model)

path_b = vdb_path.encode("ascii")
path13 = v13.encode("ascii")

def attempt(label, fn):
    try:
        r = fn()
        print("OK", label, "->", hex(r) if isinstance(r, int) and abs(r) > 0xFFFF else r)
        return r
    except Exception as e:
        print("FAIL", label, ":", e)
        return None

# VdbLoadFile variants
vdb.VdbLoadFile.restype = c_int
for args, call in [
    ([c_void_p, c_char_p], lambda: vdb.VdbLoadFile(model, path_b)),
    ([c_char_p, c_void_p], lambda: vdb.VdbLoadFile(path_b, model)),
    ([c_void_p, c_char_p, c_int], lambda: vdb.VdbLoadFile(model, path_b, 0)),
    ([c_void_p, c_char_p, c_int], lambda: vdb.VdbLoadFile(model, path_b, 1)),
]:
    vdb.VdbLoadFile.argtypes = args
    attempt("VdbLoadFile%s" % [a.__name__ for a in args], call)

# VdbImportModelNoAppend
try:
    vdb.VdbImportModelNoAppend.restype = c_void_p
    vdb.VdbImportModelNoAppend.argtypes = [c_char_p]
    attempt("ImportNoAppend(path)", lambda: vdb.VdbImportModelNoAppend(path_b))
except Exception as e:
    print("NoAppend setup", e)

try:
    vdb.VdbImportModelNoAppend.argtypes = [c_void_p, c_char_p]
    attempt("ImportNoAppend(model,path)", lambda: vdb.VdbImportModelNoAppend(model, path_b))
except Exception as e:
    print(e)

# ImportModelFile
try:
    vdb.ImportModelFile.restype = c_int
    vdb.ImportModelFile.argtypes = [c_void_p, c_char_p]
    attempt("ImportModelFile(model,path)", lambda: vdb.ImportModelFile(model, path_b))
except Exception as e:
    print("ImportModelFile", e)

try:
    vdb.ImportModelFile.argtypes = [c_char_p]
    attempt("ImportModelFile(path)", lambda: vdb.ImportModelFile(path_b))
except Exception as e:
    print(e)

# VdbImportModelWithOptions - unknown options struct; try NULLs
try:
    vdb.VdbImportModelWithOptions.restype = c_void_p
    # guess: path, model, options ptr, flags
    vdb.VdbImportModelWithOptions.argtypes = [c_char_p, c_void_p, c_void_p, c_int]
    attempt("WithOptions(path,model,0,0)", lambda: vdb.VdbImportModelWithOptions(path_b, model, None, 0))
except Exception as e:
    print("WithOptions", e)

try:
    vdb.VdbImportModelWithOptions.argtypes = [c_void_p, c_char_p, c_int]
    attempt("WithOptions(model,path,0)", lambda: vdb.VdbImportModelWithOptions(model, path_b, 0))
except Exception as e:
    print(e)

# ModelCreate then load?
try:
    vdb.ModelCreate.restype = c_void_p
    vdb.ModelCreate.argtypes = [c_char_p]
    m3 = attempt("ModelCreate(path)", lambda: vdb.ModelCreate(path_b))
except Exception as e:
    print("ModelCreate", e)

try:
    vdb.ModelCreate.argtypes = []
    m4 = attempt("ModelCreate()", lambda: vdb.ModelCreate())
except Exception as e:
    print(e)

# DbsSaveToFile - need loaded model first
# VdbReloadModel
try:
    vdb.VdbReloadModel.restype = c_int
    vdb.VdbReloadModel.argtypes = [c_void_p, c_char_p]
    attempt("ReloadModel", lambda: vdb.VdbReloadModel(model, path_b))
except Exception as e:
    print("Reload", e)

# VbVdbImportModel
try:
    vdb.VbVdbImportModel.restype = c_void_p
    vdb.VbVdbImportModel.argtypes = [c_char_p]
    attempt("VbVdbImportModel", lambda: vdb.VbVdbImportModel(path_b))
except Exception as e:
    print("Vb", e)

# Try ApplicationInitGivenSatelliteDM
try:
    vdb.ApplicationInitGivenSatelliteDM.restype = c_int
    vdb.ApplicationInitGivenSatelliteDM.argtypes = [c_void_p]
    attempt("AppInit(0)", lambda: vdb.ApplicationInitGivenSatelliteDM(None))
except Exception as e:
    print("AppInit", e)

print("current model check")
vdb.VdbGetCurrentModel.restype = c_void_p
vdb.VdbGetCurrentModel.argtypes = []
attempt("GetCurrent", lambda: vdb.VdbGetCurrentModel())

# VdbGetExtents on empty model
try:
    vdb.VdbGetExtents.restype = c_int
    # unknown
except Exception:
    pass

print("done")
