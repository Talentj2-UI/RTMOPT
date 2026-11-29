# -*- coding: utf-8 -*-
from __future__ import print_function
import struct, os, collections
import numpy as np
import h5py

ref = r'D:\08-Benchmark\01-Composites\01-RTM\01-Visual-RTM-2018\DATA_Case01\Reference'
unf_path = os.path.join(ref, r'01b\Case_01bg.unf')
data = open(unf_path, 'rb').read()
print('size', len(data))
print('header16', data[:16], data[:16].hex())

with h5py.File(os.path.join(ref, 'Case_01b_RESULT.erfh5'), 'r') as f:
    z = list(f['post/constant/entityresults/NODE/COORDINATE'].keys())[0]
    coords = f['post/constant/entityresults/NODE/COORDINATE'][z]['erfblock']['res'][:].astype(np.float64)
    ent = f['post/constant/entityresults/NODE/COORDINATE'][z]['erfblock']['entid'][:].astype(np.int32)
    ic = f['post/constant/connectivities/SHELL/erfblock/ic'][:].astype(np.int32)
    idele = f['post/constant/connectivities/SHELL/erfblock/idele'][:].astype(np.int32)
    pid = f['post/constant/connectivities/SHELL/erfblock/pid'][:].astype(np.int32)

# Header seems: 5 bytes version? "20180" then date
print('as text', data[:40])

# Search NNOD / record markers as int32 2702
for val in [2702, 5158, 5001, 9517, 2, 3, 4]:
    offs = []
    p = 0
    while len(offs) < 8:
        p = data.find(struct.pack('<i', val), p)
        if p < 0:
            break
        offs.append(p)
        p += 1
    print('i32', val, offs)

# Try: after fixed header, array of (int id, float x,y,z) or (int id, double x,y,z)
# Skip ASCII-ish header: find first null or structured start
# Many PAM unf start with fortran unformatted records: int32 len, payload, int32 len

def parse_fortran_unf(buf):
    recs = []
    i = 0
    while i + 4 <= len(buf) and len(recs) < 30:
        n = struct.unpack_from('<i', buf, i)[0]
        if n < 0 or i + 4 + n + 4 > len(buf):
            break
        payload = buf[i + 4:i + 4 + n]
        n2 = struct.unpack_from('<i', buf, i + 4 + n)[0]
        if n2 != n:
            break
        recs.append((i, n, payload[:64]))
        i = i + 4 + n + 4
    return recs, i

# try from offset 0 and from after text header
for start in [0, 5, 20, 40, 64, 80, 128]:
    recs, end = parse_fortran_unf(data[start:])
    if len(recs) >= 3:
        print('\nfortran-like from', start, 'nrecs', len(recs), 'end', end)
        for r in recs[:10]:
            print(' ', r[0] + start, 'len', r[1], 'pay', r[2][:32].hex(),
                  ''.join(chr(b) if 32 <= b < 127 else '.' for b in r[2][:32]))

# Brute: find offset where coords[0] as f32 appears as part of stream of 2702*3 floats
c32 = coords.astype(np.float32)
target = c32.reshape(-1).tobytes()  # x0 y0 z0 x1 y1 z1 ...
print('\nSoA-interleaved xyz f32 full hit', data.find(target))
print('first 6 floats hit', data.find(c32[:2].reshape(-1).tobytes()))

# Try matching by building set of (x,y) rounded and scanning float pairs
from collections import defaultdict
grid = {}
for i, (x, y, z) in enumerate(c32):
    grid[(round(float(x), 4), round(float(y), 4))] = i

arr = np.frombuffer(bytearray(data[:len(data) // 4 * 4]), dtype='<f4')
hits = 0
positions = []
for i in range(len(arr) - 1):
    key = (round(float(arr[i]), 4), round(float(arr[i + 1]), 4))
    if key in grid and abs(float(arr[i])) + abs(float(arr[i + 1])) > 0.01:
        # check if z follows as 0
        if i + 2 < len(arr) and abs(float(arr[i + 2])) < 1e-5:
            hits += 1
            if len(positions) < 5:
                positions.append((i * 4, grid[key], key))
print('xy(+z0) f32 matches', hits, 'sample', positions)

# Maybe record: id(int32) + x,y,z(float64) * N
# Search for id 5001 followed by doubles near 0,9,0
needle = struct.pack('<i', 5001) + struct.pack('<ddd', 0.0, 9.0, 0.0)
print('id+ddd n0', data.find(needle))
needle = struct.pack('<i', 5001) + struct.pack('<fff', 0.0, 9.0, 0.0)
print('id+fff n0', data.find(needle))
needle = struct.pack('<ddd', 0.0, 9.0, 0.0)
print('ddd n0', data.find(needle))
needle = struct.pack('<fff', 0.0, 9.0, 0.0)
print('fff n0 count', data.count(needle), 'first', data.find(needle))
