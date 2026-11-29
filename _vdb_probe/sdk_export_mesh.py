import sys, os
logf = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\mesh_log3.txt"
def log(m):
  with open(logf,"a") as f: f.write(str(m)+"\n"); f.flush()
  print(m); sys.stdout.flush()
open(logf,"w").write("start\n")
import VistaDb
vdb=r"D:\08-Benchmark\01-Composites\01-RTM\01-Visual-RTM-2018\DATA_Case01\Reference\01b\Case_01b.vdb"
model, err = VistaDb.LoadFile(vdb, 0)
log("loaded %r err=%r"%(model,err))
model = VistaDb.GetCurrentModel()
log("parts %r"% (VistaDb.ModelGetPartNames(model),))

out_dir=r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe"
opts="Solver files=Yes;Block prompt=Yes;Expand Range=No;Replace PYVAR by Value=No"

# Export as NAS (1) and PC (5)
for fmt, ext in [(1,"nas"), (5,"pc"), (0,"vdb"), (2,"inp"), (3,"unv"), (4,"bdf"), (6,"key"), (7,"dyn"), (8,"k")]:
  path=os.path.join(out_dir, "exp.%s"%ext)
  try:
    if os.path.isfile(path): os.remove(path)
  except: pass
  try:
    VistaDb.ModelSetExportKeyWordOrder(model, 0)
  except Exception as e:
    log("SetExportKeyWordOrder EXC %s"%e)
  try:
    VistaDb.ModelSetExportStateAsNoInclude(model, 1)
  except Exception as e:
    log("SetExportState EXC %s"%e)
  try:
    r=VistaDb.ExportFile(model, path, fmt, opts)
    sz=os.path.getsize(path) if os.path.isfile(path) else 0
    log("ExportFile fmt=%s -> %r sz=%s"%(fmt,r,sz))
    if sz>0:
      with open(path,"rb") as f: log("  head="+repr(f.read(200)))
  except Exception as e:
    log("ExportFile fmt=%s EXC %s"%(fmt,e))

# Also ExportModel
path=os.path.join(out_dir,"exp_model.pc")
try:
  r=VistaDb.ExportModel(model, path, 0)
  sz=os.path.getsize(path) if os.path.isfile(path) else 0
  log("ExportModel -> %r sz=%s"%(r,sz))
except Exception as e:
  log("ExportModel EXC %s"%e)

# Try PartGetUniqueNodes / PartGetStatistics for first part
try:
  parts = VistaDb.ModelGetObjectList(model, "PART")
  log("PART list raw types=%s"%([type(x).__name__ for x in parts],))
  log("PART list %r"% (parts,))
  plist = parts[1] if len(parts)==2 else parts
  log("plist len %s"%len(plist))
  p0=plist[0]
  log("p0 %r name=%r"% (p0, VistaDb.PartGetName(p0)))
  try:
    st=VistaDb.PartGetStatistics(p0)
    log("stats %r"% (st,))
  except Exception as e:
    log("stats EXC %s"%e)
  try:
    nodes=VistaDb.PartGetUniqueNodes(p0)
    log("unique nodes type=%s len=%s"% (type(nodes), len(nodes) if hasattr(nodes,"__len__") else nodes))
    if hasattr(nodes,"__len__") and len(nodes)>0:
      n0=nodes[0] if not isinstance(nodes,tuple) else (nodes[1][0] if len(nodes)>1 and hasattr(nodes[1],"__len__") else nodes[0])
      log("n0 %r"%n0)
      # try reading coords via GetDoubleValue / GetVgPoint3Value / hash
      for api in ["GetVgPoint3Value","GetDoubleValue","GetFloatValue","GetId"]:
        try:
          if api=="GetDoubleValue":
            for a in ["X","Y","Z"]:
              log("%s(%s)=%r"%(api,a, getattr(VistaDb,api)(n0,a)))
          else:
            log("%s=%r"%(api, getattr(VistaDb,api)(n0)))
        except Exception as e:
          log("%s EXC %s"%(api,e))
  except Exception as e:
    log("unique nodes EXC %s"%e)
except Exception as e:
  log("parts EXC %s"%e)
  import traceback; log(traceback.format_exc())

log("DONE")