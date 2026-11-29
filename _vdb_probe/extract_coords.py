# -*- coding: utf-8 -*-
from __future__ import print_function
import ctypes, os, sys, traceback
from ctypes import c_void_p, c_char_p, c_int, c_double, POINTER

dll_dir = r"C:\Program Files\ESI Group\PAM-COMPOSITES\2018.0\PAM-RTM\DMP\datacast_vdb"
work = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\ve_work"
prefix = os.path.join(work, "T13")
out_dir = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe"

os.environ["PATH"] = dll_dir + os.pathsep + work + os.pathsep + os.environ.get("PATH", "")
os.environ["VISTA_APPL_DIR"] = work + os.sep
os.environ["VISTA_RES_DIR"] = work + os.sep
os.environ["UNIT_RES_DIR"] = work + os.sep
os.chdir(work)
ctypes.WinDLL("kernel32").SetDllDirectoryW(dll_dir)

dc = ctypes.CDLL(os.path.join(dll_dir, "datacast.dll"))
vdb = ctypes.CDLL(os.path.join(dll_dir, "vdb.dll"))

print("ExecuteDatacast...")
sys.stdout.flush()
dc.ExecuteDatacast.restype = c_int
dc.ExecuteDatacast.argtypes = [c_char_p, c_int, c_char_p]
rc = dc.ExecuteDatacast(prefix.encode("ascii"), 20180, b"-d -v")
print("ExecuteDatacast rc", rc); sys.stdout.flush()

vdb.VdbGetCurrentModel.restype = c_void_p
vdb.VdbGetCurrentModel.argtypes = []
cur = vdb.VdbGetCurrentModel()
print("current model", hex(cur or 0)); sys.stdout.flush()

if cur:
    try:
        vdb.ModelHasAnySecureNode.restype = c_int
        vdb.ModelHasAnySecureNode.argtypes = [c_void_p]
        print("ModelHasAnySecureNode", vdb.ModelHasAnySecureNode(cur))
    except Exception as e:
        print("secure", e)

    # FeModelGetExtents - might take model and fill doubles
    try:
        extents = (c_double * 6)()
        vdb.FeModelGetExtents.restype = c_int
        vdb.FeModelGetExtents.argtypes = [c_void_p, POINTER(c_double)]
        r = vdb.FeModelGetExtents(cur, extents)
        print("FeModelGetExtents", r, list(extents))
    except Exception as e:
        print("FeModelGetExtents", e)

    try:
        extents = (c_double * 6)()
        vdb.VdbGetExtents.restype = c_int
        vdb.VdbGetExtents.argtypes = [c_void_p, POINTER(c_double)]
        r = vdb.VdbGetExtents(cur, extents)
        print("VdbGetExtents", r, list(extents))
    except Exception as e:
        print("VdbGetExtents", e)

    out_pc = os.path.join(out_dir, "mesh.pc")
    try:
        vdb.VdbExportElementsInPCFormat.restype = c_int
        vdb.VdbExportElementsInPCFormat.argtypes = [c_void_p, c_char_p]
        r = vdb.VdbExportElementsInPCFormat(cur, out_pc.encode("ascii"))
        print("ExportPC", r, os.path.isfile(out_pc), os.path.getsize(out_pc) if os.path.isfile(out_pc) else 0)
        if os.path.isfile(out_pc) and os.path.getsize(out_pc) > 0:
            print(open(out_pc, "rb").read(300))
    except Exception as e:
        print("ExportPC", e)
        traceback.print_exc()

    out_nas = os.path.join(out_dir, "mesh.nas")
    try:
        vdb.VdbExportFile.restype = c_int
        # try (model, path, format)
        vdb.VdbExportFile.argtypes = [c_void_p, c_char_p, c_int]
        for fmt in range(0, 8):
            path = out_nas + (".%d" % fmt)
            r = vdb.VdbExportFile(cur, path.encode("ascii"), fmt)
            exists = os.path.isfile(path)
            sz = os.path.getsize(path) if exists else 0
            print("ExportFile fmt", fmt, "rc", r, "sz", sz)
            if sz > 100:
                print(open(path, "rb").read(200))
                break
    except Exception as e:
        print("ExportFile", e)
        traceback.print_exc()

print("done"); sys.stdout.flush()
