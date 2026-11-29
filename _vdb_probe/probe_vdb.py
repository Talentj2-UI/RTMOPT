import ctypes, os, sys, traceback
from ctypes import c_void_p, c_char_p, c_int, c_double, POINTER, byref

dll_dir = r"C:\Program Files\ESI Group\PAM-COMPOSITES\2018.0\PAM-RTM\DMP\datacast_vdb"
vdb_path = r"D:\08-Benchmark\01-Composites\01-RTM\01-Visual-RTM-2018\DATA_Case01\Reference\Case_01b.vdb"
os.environ["PATH"] = dll_dir + os.pathsep + os.environ.get("PATH","")
os.environ["VISTA_APPL_DIR"] = dll_dir
os.environ["VISTA_RES_DIR"] = dll_dir
os.environ["UNIT_RES_DIR"] = dll_dir
os.chdir(dll_dir)

print("Loading vdb.dll...")
vdb = ctypes.CDLL(os.path.join(dll_dir, "vdb.dll"))
print("loaded")

# Try undecorated exports
for name in ["VdbCreateNewModel", "VdbCreateModel", "VdbLoadFile", "VdbImportModel",
             "VdbImportModelNoAppend", "VdbGetCurrentModel", "VdbGetObjectList",
             "VdbGetNodesFromObjects", "FeElmGetNodes", "VdbExportFile", "VdbExportModel",
             "VdbExportElementsInPCFormat", "ModelCreate", "DbsSaveToFile"]:
    try:
        fn = getattr(vdb, name)
        print(f"  export {name} -> {fn}")
    except AttributeError as e:
        print(f"  MISSING {name}")

# VdbCreateNewModel: ModelDB* ()
vdb.VdbCreateNewModel.restype = c_void_p
vdb.VdbCreateNewModel.argtypes = []
try:
    model = vdb.VdbCreateNewModel()
    print("VdbCreateNewModel ->", hex(model) if model else model)
except Exception:
    traceback.print_exc()

# VdbLoadFile - guess signatures
# common: int VdbLoadFile(ModelDB*, char* path) or ModelDB* VdbLoadFile(char*)
vdb.VdbLoadFile.restype = c_int
candidates = [
    ([c_void_p, c_char_p], "int(Model*, path)"),
    ([c_char_p], "int(path)"),
    ([c_char_p, c_void_p], "int(path, Model*)"),
    ([c_void_p, c_char_p, c_int], "int(Model*, path, int)"),
]
path_b = vdb_path.encode("ascii")
for args, desc in candidates:
    try:
        vdb.VdbLoadFile.argtypes = args
        if len(args)==1:
            rc = vdb.VdbLoadFile(path_b)
        elif len(args)==2 and args[0]==c_void_p:
            rc = vdb.VdbLoadFile(model, path_b)
        elif len(args)==2 and args[0]==c_char_p:
            rc = vdb.VdbLoadFile(path_b, model)
        else:
            rc = vdb.VdbLoadFile(model, path_b, 0)
        print(f"VdbLoadFile {desc} -> {rc}")
    except Exception as e:
        print(f"VdbLoadFile {desc} EXC: {e}")

# VdbImportModel guess: ModelDB* VdbImportModel(char*) or int VdbImportModel(char*, ...)
vdb.VdbImportModel.restype = c_void_p
for args, desc in [([c_char_p], "Model*(path)"), ([c_char_p, c_int], "Model*(path,int)"), ([c_void_p, c_char_p], "Model*(model,path)")]:
    try:
        vdb.VdbImportModel.argtypes = args
        if len(args)==1:
            m2 = vdb.VdbImportModel(path_b)
        elif args[0]==c_char_p:
            m2 = vdb.VdbImportModel(path_b, 0)
        else:
            m2 = vdb.VdbImportModel(model, path_b)
        print(f"VdbImportModel {desc} -> {hex(m2) if m2 else m2}")
    except Exception as e:
        print(f"VdbImportModel {desc} EXC: {e}")
