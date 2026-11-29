import sys, os, traceback
out = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\mesh_dump.txt"
unv = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\Case_01b_from_vdb.unv"
logf = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\mesh_log.txt"
def log(m):
  with open(logf,"a") as f: f.write(str(m)+"\n"); f.flush()
  print(m); sys.stdout.flush()
open(logf,"w").write("start\n")
import VistaDb
vdb=r"D:\08-Benchmark\01-Composites\01-RTM\01-Visual-RTM-2018\DATA_Case01\Reference\01b\Case_01b.vdb"
log("LoadFile...")
model, extra = VistaDb.LoadFile(vdb, 0)
log("model=%r extra=%r"%(model, extra))
model = VistaDb.GetCurrentModel()
log("current=%r"%model)

# Extents
try:
  ext = VistaDb.ModelGetExtents(model)
  log("extents %r"% (ext,))
except Exception as e:
  log("extents EXC %s"%e)

# Try ExportFile / ExportModel to nas/pc/unv
for fmt_name, path, args in [
  ("ExportFile nas", r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\out.nas", None),
  ("ExportModel pc", r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\out.pc", None),
]:
  pass

# Probe ExportFile signatures
try:
  # From ExportMesh.py: VExpMngr.ExportFile(path, Format) Format 1=nas 5=pc
  # VistaDb.ExportFile?
  log("ExportFile doc try")
  try:
    r = VistaDb.ExportFile(r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\out.nas", 1)
    log("ExportFile(path,1) -> %r exists=%s"%(r, os.path.isfile(r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\out.nas")))
  except Exception as e:
    log("ExportFile(path,1) EXC %s"%e)
  try:
    r = VistaDb.ExportFile(model, r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\out2.nas", 1)
    log("ExportFile(model,path,1) -> %r"% (r,))
  except Exception as e:
    log("ExportFile(model,path,1) EXC %s"%e)
  try:
    r = VistaDb.ExportModel(model, r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\out3.pc")
    log("ExportModel -> %r"% (r,))
  except Exception as e:
    log("ExportModel EXC %s"%e)
except Exception as e:
  log(traceback.format_exc())

# Get nodes
try:
  nodes = VistaDb.ModelGetActiveNodes(model)
  log("active nodes type %s len? %r"%(type(nodes), nodes if not hasattr(nodes,'__len__') else len(nodes)))
except Exception as e:
  log("ModelGetActiveNodes EXC %s"%e)
  try:
    nodes = VistaDb.GetObjectList(model, "NODE")
    log("GetObjectList NODE %r"%type(nodes))
  except Exception as e2:
    log("GetObjectList EXC %s"%e2)

# ModelGetObjectList
for cls in ["NODE", "Node", "FeNode", "SHELL", "ELEMENT", "PART", "FePart"]:
  try:
    lst = VistaDb.ModelGetObjectList(model, cls)
    n = len(lst) if hasattr(lst,'__len__') else lst
    log("ModelGetObjectList(%s) -> %s count=%r"%(cls, type(lst), n))
  except Exception as e:
    try:
      lst = VistaDb.GetObjectListFromType(model, cls)
      n = len(lst) if hasattr(lst,'__len__') else lst
      log("GetObjectListFromType(%s) -> count=%r"%(cls, n))
    except Exception as e2:
      log("list %s fail %s | %s"%(cls, e, e2))

# GetEntityList
for cls in ["NODE", "ELEMENT", "PART"]:
  try:
    lst = VistaDb.GetEntityList(model, cls)
    log("GetEntityList(%s) %r"%(cls, len(lst) if hasattr(lst,'__len__') else lst))
  except Exception as e:
    log("GetEntityList %s EXC %s"%(cls,e))

# Part names
try:
  names = VistaDb.ModelGetPartNames(model)
  log("part names %r"% (names,))
except Exception as e:
  log("part names EXC %s"%e)

try:
  pids = VistaDb.ModelGetPartIds(model)
  log("part ids %r"% (pids,))
except Exception as e:
  log("part ids EXC %s"%e)

log("DONE")