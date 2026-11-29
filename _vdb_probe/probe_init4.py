# -*- coding: utf-8 -*-
from __future__ import print_function
import ctypes, os, sys, traceback
from ctypes import c_void_p, c_char_p, c_int

dll_dir = r"C:\Program Files\ESI Group\PAM-COMPOSITES\2018.0\PAM-RTM\DMP\datacast_vdb"
work = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\ve_work"
vdb_path = r"D:\08-Benchmark\01-Composites\01-RTM\01-Visual-RTM-2018\DATA_Case01\Reference\Case_01b.vdb"

# Use original DLL dir on PATH; resources from work (writable, has flat utlsym)
os.environ["PATH"] = dll_dir + os.pathsep + work + os.pathsep + os.environ.get("PATH", "")
# Point RES to work which has utlsym.res at root AND vdb_res/
os.environ["VISTA_APPL_DIR"] = work + os.sep
os.environ["VISTA_RES_DIR"] = work + os.sep
os.environ["UNIT_RES_DIR"] = work + os.sep
os.chdir(work)
sys.stdout.write("start cwd=%s utlsym=%s\n" % (os.getcwd(), os.path.isfile("utlsym.res")))
sys.stdout.flush()

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.SetDllDirectoryW(dll_dir)

sys.stdout.write("loading dll...\n"); sys.stdout.flush()
vdb = ctypes.CDLL(os.path.join(dll_dir, "vdb.dll"))
sys.stdout.write("loaded\n"); sys.stdout.flush()

vdb.InitVistaDB.restype = c_int
vdb.InitVistaDB.argtypes = []
sys.stdout.write("InitVistaDB...\n"); sys.stdout.flush()
try:
    rc = vdb.InitVistaDB()
    sys.stdout.write("InitVistaDB -> %s\n" % rc); sys.stdout.flush()
except Exception:
    traceback.print_exc()

vdb.VdbCreateNewModel.restype = c_void_p
vdb.VdbCreateNewModel.argtypes = []
sys.stdout.write("VdbCreateNewModel...\n"); sys.stdout.flush()
try:
    model = vdb.VdbCreateNewModel()
    sys.stdout.write("model -> %s\n" % (hex(model) if model else model)); sys.stdout.flush()
except Exception:
    traceback.print_exc()
    model = None

sys.stdout.write("VdbImportModel...\n"); sys.stdout.flush()
vdb.VdbImportModel.restype = c_void_p
vdb.VdbImportModel.argtypes = [c_char_p]
try:
    m2 = vdb.VdbImportModel(vdb_path.encode("ascii"))
    sys.stdout.write("import -> %s\n" % (hex(m2) if m2 else m2)); sys.stdout.flush()
except Exception:
    traceback.print_exc()

sys.stdout.write("done\n"); sys.stdout.flush()
