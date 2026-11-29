# -*- coding: utf-8 -*-
from __future__ import print_function
import ctypes, os, sys, shutil, traceback
from ctypes import c_void_p, c_char_p, c_int, c_double, POINTER, byref, Structure

dll_dir = r"C:\Program Files\ESI Group\PAM-COMPOSITES\2018.0\PAM-RTM\DMP\datacast_vdb"
vdb_path = r"D:\08-Benchmark\01-Composites\01-RTM\01-Visual-RTM-2018\DATA_Case01\Reference\Case_01b.vdb"
out_dir = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe"
work = os.path.join(out_dir, "ve_work")
if not os.path.isdir(work):
    os.makedirs(work)

# Stage DLLs + resources into a writable work dir (Program Files may be locked)
needed = [
    "vdb.dll", "genutl.dll", "mathutl.dll", "nlib.dll", "dpu.dll",
    "systusdm.dll", "xmlparser.dll", "xerces-c_3_1.dll", "XercesWrap.dll",
    "zlib1.dll", "zlib.dll", "msvcr100.dll", "msvcp100.dll", "vcomp100.dll",
    "libmmd.dll", "svml_dispmd.dll", "hd423m.dll", "hm423m.dll",
]
for name in needed:
    src = os.path.join(dll_dir, name)
    dst = os.path.join(work, name)
    if os.path.isfile(src) and (not os.path.isfile(dst) or os.path.getsize(dst) != os.path.getsize(src)):
        print("copy", name)
        shutil.copy2(src, dst)

# resources: put utlsym.res etc in work and work/vdb_res
res_src = os.path.join(dll_dir, "vdb_res")
res_dst = os.path.join(work, "vdb_res")
if not os.path.isdir(res_dst):
    os.makedirs(res_dst)
for name in os.listdir(res_src):
    s = os.path.join(res_src, name)
    if os.path.isfile(s):
        shutil.copy2(s, os.path.join(res_dst, name))
        shutil.copy2(s, os.path.join(work, name))  # also flat

os.environ["PATH"] = work + os.pathsep + dll_dir + os.pathsep + os.environ.get("PATH", "")
os.environ["VISTA_APPL_DIR"] = work
os.environ["VISTA_RES_DIR"] = work
os.environ["UNIT_RES_DIR"] = work
os.chdir(work)
print("cwd", os.getcwd(), "utlsym", os.path.isfile("utlsym.res"))

print("Load vdb.dll")
vdb = ctypes.CDLL(os.path.join(work, "vdb.dll"))

def try_call(label, fn):
    try:
        r = fn()
        print(label, "->", r)
        return r
    except Exception as e:
        print(label, "EXC", e)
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
# Load
vdb.VdbLoadFile.restype = c_int
vdb.VdbLoadFile.argtypes = [c_char_p]
try_call("VdbLoadFile(path)", lambda: vdb.VdbLoadFile(path_b))

if model:
    vdb.VdbLoadFile.argtypes = [c_void_p, c_char_p]
    try_call("VdbLoadFile(model,path)", lambda: vdb.VdbLoadFile(model, path_b))

vdb.VdbImportModel.restype = c_void_p
vdb.VdbImportModel.argtypes = [c_char_p]
m2 = try_call("VdbImportModel", lambda: vdb.VdbImportModel(path_b))

# Get current model
vdb.VdbGetCurrentModel.restype = c_void_p
vdb.VdbGetCurrentModel.argtypes = []
cur = try_call("VdbGetCurrentModel", lambda: vdb.VdbGetCurrentModel())

# Try export PC if we have a model
active = m2 or cur or model
if active:
    out_pc = os.path.join(out_dir, "mesh_export.pc").encode("ascii")
    # guess signatures
    for label, setup, call in [
        ("ExportPC(model,path)",
         lambda: (setattr(vdb.VdbExportElementsInPCFormat, 'restype', c_int) or
                  setattr(vdb.VdbExportElementsInPCFormat, 'argtypes', [c_void_p, c_char_p])),
         lambda: vdb.VdbExportElementsInPCFormat(active, out_pc)),
        ("ExportFile(model,path)",
         lambda: (setattr(vdb.VdbExportFile, 'restype', c_int) or
                  setattr(vdb.VdbExportFile, 'argtypes', [c_void_p, c_char_p])),
         lambda: vdb.VdbExportFile(active, out_pc)),
    ]:
        try:
            setup()
            print(label, "->", call())
            print(" exists", os.path.isfile(out_pc.decode()))
        except Exception as e:
            print(label, "EXC", e)

print("done")
