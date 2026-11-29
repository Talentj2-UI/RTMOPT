import sys
sys.stdout = open(r"D:\07-Nanjing\08-RTM\PrePoMax-master-1128-Fine\_vdb_probe\sdk_out.txt", "w")
sys.stderr = sys.stdout
import VistaDb
names=[n for n in dir(VistaDb) if not n.startswith("_")]
keys=("Load","Export","Import","Node","Mesh","Part","Model","Open","Get","Coord","File","Create","Save")
for n in names:
  if any(k.lower() in n.lower() for k in keys):
    print(n)
print("TOTAL", len(names))
print("DONE")
sys.stdout.flush()