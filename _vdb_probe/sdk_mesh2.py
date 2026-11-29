import sys, os, traceback
logf = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\mesh_log2.txt"
def log(m):
  with open(logf,"a") as f: f.write(str(m)+"\n"); f.flush()
  print(m); sys.stdout.flush()
open(logf,"w").write("start\n")
import VistaDb

# Try both VDB files
files=[
  r"D:\08-Benchmark\01-Composites\01-RTM\01-Visual-RTM-2018\DATA_Case01\Reference\01b\Case_01b.vdb",
  r"D:\08-Benchmark\01-Composites\01-RTM\01-Visual-RTM-2018\DATA_Case01\Reference\Case_01b.vdb",
]
vdb=files[0]
log("loading "+vdb)
# try different load flags
for flag in [0,1,2,5,10,67]:
  try:
    r=VistaDb.LoadFile(vdb, flag)
    m=VistaDb.GetCurrentModel()
    names=None
    try: names=VistaDb.ModelGetPartNames(m)
    except: pass
    ext=None
    try: ext=VistaDb.ModelGetExtents(m)
    except: pass
    log("flag %s -> %r parts=%r ext=%r"%(flag, r[0] if isinstance(r,tuple) else r, names, ext))
  except Exception as e:
    log("flag %s EXC %s"%(flag,e))

m=VistaDb.GetCurrentModel()
log("inspect ModelGetObjectList NODE")
lst=VistaDb.ModelGetObjectList(m, "NODE")
log("raw %r"% (lst,))
log("types %s"% [type(x).__name__ for x in lst])
for i,x in enumerate(lst):
  log("  [%d]=%r"% (i,x))
  if hasattr(x,'__len__') and not isinstance(x,(str,bytes)):
    try:
      log("  len=%d first=%r"% (len(x), x[0] if len(x)>0 else None))
    except: pass

log("inspect ModelGetActiveNodes")
an=VistaDb.ModelGetActiveNodes(m)
log("raw %r"% (an,))
for i,x in enumerate(an):
  log("  [%d] type=%s repr=%r"% (i, type(x).__name__, x if not hasattr(x,'__len__') or isinstance(x,(str,bytes)) else (len(x), x[:2] if len(x)>0 else None)))

# ExportModel 3 args
outpc=r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\out.pc"
for args in [
  (m, outpc, 0),
  (m, outpc, 1),
  (m, outpc, 5),
  (outpc, 5, 0),
  (m, outpc, True),
]:
  try:
    r=VistaDb.ExportModel(*args)
    log("ExportModel%s -> %r exists=%s sz=%s"% (args[1:], r, os.path.isfile(outpc), os.path.getsize(outpc) if os.path.isfile(outpc) else 0))
    if os.path.isfile(outpc) and os.path.getsize(outpc)>0:
      break
  except Exception as e:
    log("ExportModel%s EXC %s"% (args[1:], e))

# ExportFile 4 args
outnas=r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\out.nas"
for args in [
  (m, outnas, 1, 0),
  (outnas, 1, 0, 0),
  (m, outnas, 1, False),
  (m, outnas, 5, 0),
]:
  try:
    r=VistaDb.ExportFile(*args)
    log("ExportFile%s -> %r exists=%s sz=%s"% (args[1:], r, os.path.isfile(outnas), os.path.getsize(outnas) if os.path.isfile(outnas) else 0))
    if os.path.isfile(outnas) and os.path.getsize(outnas)>0:
      break
  except Exception as e:
    log("ExportFile%s EXC %s"% (args[1:], e))

# GetAttribute on first node if we have nodes
try:
  nodes = lst[1] if len(lst)>1 else None
  if nodes and len(nodes)>0:
    n0=nodes[0]
    log("node0 %r"%n0)
    for attr in ["X","Y","Z","FeNode_NODE_ATTR_X","NODE_ATTR_X","Id","ID"]:
      try:
        v=VistaDb.GetAttribute(n0, attr)
        log("GetAttribute(%s)=%r"%(attr,v))
      except Exception as e:
        log("GetAttribute(%s) EXC %s"%(attr,e))
    try:
      log("GetId %r"% VistaDb.GetId(n0))
    except Exception as e:
      log("GetId EXC %s"%e)
    try:
      log("GetVgPoint3Value %r"% VistaDb.GetVgPoint3Value(n0))
    except Exception as e:
      log("GetVgPoint3Value EXC %s"%e)
except Exception as e:
  log("node attr EXC %s"%e)
  log(traceback.format_exc())

log("DONE")