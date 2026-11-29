import sys, os, traceback
out = r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\export_result.txt"
def log(m):
  with open(out,"a") as f: f.write(str(m)+"\n"); f.flush()
  print(m); sys.stdout.flush()
open(out,"w").write("start\n")
try:
  import VistaDb
  log("VistaDb ok")
  names=[n for n in dir(VistaDb) if not n.startswith("_")]
  keys=("Load","Export","Import","Node","Mesh","Part","Model","Open","Get","Coord","File","Create","Save","Read")
  for n in names:
    if any(k.lower() in n.lower() for k in keys):
      log(n)
  log("TOTAL %d"%len(names))
  vdb=r"D:\08-Benchmark\01-Composites\01-RTM\01-Visual-RTM-2018\DATA_Case01\Reference\01b\Case_01b.vdb"
  # try common load APIs
  for api in ["LoadFile","OpenFile","ImportFile","ImportModel","ReadFile","VdbLoadFile"]:
    if hasattr(VistaDb, api):
      log("trying "+api)
      try:
        fn=getattr(VistaDb, api)
        r=fn(vdb)
        log("%s -> %r"%(api,r))
      except Exception as e:
        log("%s EXC %s"%(api,e))
        try:
          r=fn(vdb,0)
          log("%s(path,0) -> %r"%(api,r))
        except Exception as e2:
          log("%s(path,0) EXC %s"%(api,e2))
  if hasattr(VistaDb, "GetCurrentModel"):
    m=VistaDb.GetCurrentModel()
    log("GetCurrentModel %r"%m)
  # dump all names if few interesting
  if len(names)<200:
    for n in names: log("ALL:"+n)
except Exception:
  log(traceback.format_exc())
log("DONE")