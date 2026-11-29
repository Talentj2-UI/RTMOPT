# -*- coding: utf-8 -*-
from __future__ import print_function
import struct, os, re
import numpy as np
import h5py

ref = r'D:\08-Benchmark\01-Composites\01-RTM\01-Visual-RTM-2018\DATA_Case01\Reference'
vdb_path = os.path.join(ref, 'Case_01b.vdb')
data = open(vdb_path, 'rb').read()

# Ground truth from erfh5 for validation only (not for import)
with h5py.File(os.path.join(ref, 'Case_01b_RESULT.erfh5'), 'r') as f:
    z = list(f['post/constant/entityresults/NODE/COORDINATE'].keys())[0]
    coords = f['post/constant/entityresults/NODE/COORDINATE'][z]['erfblock']['res'][:].astype(np.float64)
    ent = f['post/constant/entityresults/NODE/COORDINATE'][z]['erfblock']['entid'][:].astype(np.int32)
    ic = f['post/constant/connectivities/SHELL/erfblock/ic'][:].astype(np.int32)
    idele = f['post/constant/connectivities/SHELL/erfblock/idele'][:].astype(np.int32)
    pid = f['post/constant/connectivities/SHELL/erfblock/pid'][:].astype(np.int32)

print('truth nodes', len(coords), 'elems', len(ic), 'pids', sorted(set(pid.tolist())))

# Locate PART_1 / PART_2 / PART_3 / Resin / Vent_1 occurrences
for name in [b'PART_1', b'PART_2', b'PART_3', b'Resin', b'Vent_1', b'Resin_New_1', b'USER_Vent_1']:
    hits = []
    p = 0
    while True:
        p = data.find(name, p)
        if p < 0:
            break
        hits.append(p)
        p += 1
        if len(hits) > 15:
            break
    print(name, 'hits', hits[:10], 'n', len(hits))
    if hits:
        off = hits[-1]  # often last is instance
        chunk = data[max(0, off - 64):off + 80]
        print('  around last:', ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk))
        print('  i32', [struct.unpack_from('<i', chunk, i)[0] for i in range(0, min(len(chunk), 64), 4)])

# FePart_NAME schema vs instances
p = data.find(b'FePart_NAME')
print('\nFePart_NAME first', p)
# find all
ps = []
pp = 0
while True:
    pp = data.find(b'FePart_NAME', pp)
    if pp < 0:
        break
    ps.append(pp)
    pp += 1
print('FePart_NAME count', len(ps), 'offsets', ps[:5], '...', ps[-3:])

# FeTria_NODE2 region - dump structure
p = data.find(b'FeTria_NODE2')
print('\nFeTria_NODE2', p)
print(' nearby', ''.join(chr(b) if 32 <= b < 127 else '.' for b in data[p:p+200]))

# Look for object id table: many FeNode instances might be referenced by 8-byte pointers
# Search for packed node id sequence 5001,5002,5003...
seq = np.arange(5001, 5021, dtype=np.int32).tobytes()
print('node id seq 5001..5020 hit', data.find(seq))
seq2 = np.arange(5001, 5011, dtype=np.int32).tobytes()
print('node id seq 5001..5010 hit', data.find(seq2))

# Element ids
eseq = idele[:20].astype(np.int32).tobytes()
print('elem id first20 hit', data.find(eseq))
print('elem id first5 hit', data.find(idele[:5].astype(np.int32).tobytes()))

# Try finding connectivity as erf node ids for first triangle
row = ic[0]
print('first elem nodes', row, 'eid', idele[0], 'pid', pid[0])
print('conn as i32 hit', data.find(row.astype(np.int32).tobytes()))
print('conn first3 hit', data.find(row[:3].astype(np.int32).tobytes()))
