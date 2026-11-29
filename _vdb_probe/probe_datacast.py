# -*- coding: utf-8 -*-
from __future__ import print_function
import ctypes, os, sys, traceback
from ctypes import c_void_p, c_char_p, c_int

dll_dir = r"C:\Program Files\ESI Group\PAM-COMPOSITES\2018.0\PAM-RTM\DMP\datacast_vdb"
work = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\ve_work"
vdb_path = r"D:\08-Benchmark\01-Composites\01-RTM\01-Visual-RTM-2018\DATA_Case01\Reference\Case_01b.vdb"
# datacast expects prefix without extension?
prefix = vdb_path[:-4]  # Case_01b
out_dir = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe"

os.environ["PATH"] = dll_dir + os.pathsep + work + os.pathsep + os.environ.get("PATH", "")
os.environ["VISTA_APPL_DIR"] = work + os.sep
os.environ["VISTA_RES_DIR"] = work + os.sep
os.environ["UNIT_RES_DIR"] = work + os.sep
os.chdir(work)

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.SetDllDirectoryW(dll_dir)

# Load datacast.dll which may init properly
print("load datacast")
dc = ctypes.CDLL(os.path.join(dll_dir, "datacast.dll"))
print("exports try ExecuteDatacast / ExportUNFFile")

# From dumpbin: ExecuteDatacast, ExportUNFFile
# usage from earlier: datacast.exe vdb_file_prefix version<20180> options<-d -l -u -v -coin>
# Try ExecuteDatacast(char* prefix, int version, char* options) or similar

dc.ExecuteDatacast.restype = c_int
candidates = [
    ([c_char_p, c_int, c_char_p],
     lambda: dc.ExecuteDatacast(prefix.encode("ascii"), 20180, b"-d -l -u -v")),
    ([c_char_p, c_char_p, c_char_p],
     lambda: dc.ExecuteDatacast(prefix.encode("ascii"), b"20180", b"-d -l -u -v")),
    ([c_char_p, c_int],
     lambda: dc.ExecuteDatacast(prefix.encode("ascii"), 20180)),
    ([c_char_p],
     lambda: dc.ExecuteDatacast(prefix.encode("ascii"))),
    ([c_int, c_char_p, c_char_p, c_char_p],
     lambda: dc.ExecuteDatacast(4, prefix.encode("ascii"), b"20180", b"-v")),
]

for args, call in candidates:
    try:
        dc.ExecuteDatacast.argtypes = args
        rc = call()
        print("ExecuteDatacast", [a.__name__ for a in args], "->", rc)
    except Exception as e:
        print("ExecuteDatacast", [a.__name__ for a in args], "EXC", e)

# ExportUNFFile
dc.ExportUNFFile.restype = c_int
out_unf = os.path.join(out_dir, "from_vdb.unf")
for args, call in [
    ([c_char_p, c_char_p], lambda: dc.ExportUNFFile(vdb_path.encode("ascii"), out_unf.encode("ascii"))),
    ([c_char_p, c_char_p, c_int], lambda: dc.ExportUNFFile(vdb_path.encode("ascii"), out_unf.encode("ascii"), 20180)),
    ([c_char_p], lambda: dc.ExportUNFFile(vdb_path.encode("ascii"))),
]:
    try:
        dc.ExportUNFFile.argtypes = args
        rc = call()
        print("ExportUNFFile", [a.__name__ for a in args], "->", rc, "exists", os.path.isfile(out_unf))
    except Exception as e:
        print("ExportUNFFile EXC", e)

print("done")
