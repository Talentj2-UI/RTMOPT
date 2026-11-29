print('hello from sdk')
import sys
print(sys.version)
print(sys.path[:5])
try:
  import VistaDb
  print('VistaDb', VistaDb)
except Exception as e:
  print('VistaDb fail', e)
try:
  import VExpMngr
  print('VExpMngr', VExpMngr)
except Exception as e:
  print('VExpMngr fail', e)
