# -*- coding: utf-8 -*-
from __future__ import print_function
import struct, re, os, collections
import numpy as np

ref = r'D:\08-Benchmark\01-Composites\01-RTM\01-Visual-RTM-2018\DATA_Case01\Reference'


def analyze(path):
    data = open(path, 'rb').read()
    print('\n====', os.path.basename(os.path.dirname(path)), os.path.basename(path), 'size', len(data), '====')
    s = ''.join(chr(b) if 32 <= b < 127 else '.' for b in data[:400])
    i = s.find('File saved')
    print(s[i:i + 110] if i >= 0 else s[:80])

    names = re.findall(br'[\x20-\x7e]{4,48}', data)
    interesting = []
    for n in names:
        t = n.decode('ascii')
        low = t.lower()
        if any(k in low for k in ['part', 'inlet', 'outlet', 'vent', 'inject', 'fabric', 'mold', 'gate', 'resin']):
            if not t.startswith('Fe') and 'LIST' not in t and 'NUM_' not in t and '_' not in t[:3]:
                interesting.append(t)
    print('interesting:', sorted(set(interesting))[:50])

    for tag in [b'FeFM_NUM_NODES', b'FeFM_NUM_TRIA', b'FeFM_NUM_QUAD', b'FeFM_NUM_PARTS',
                b'FePart_NAME', b'FeNode_NODE_X', b'FeTria_NODE1', b'FeTria_NODE2']:
        print(' ', tag.decode(), 'at', data.find(tag))

    # After schema (~80k for VE18): look for repeated object records with doubles
    # Heuristic: find sequences of (x,y,z) doubles in mesh bbox by scanning f64 triples
    return data


for rel in [r'Case_01b.vdb', r'01b\Case_01b.vdb']:
    analyze(os.path.join(ref, rel))

rtm = open(os.path.join(ref, 'Case_01b.rtm'), 'rb').read()
print('\nRTM size', len(rtm))
print('ascii-ish:', re.findall(br'[A-Za-z_]{4,24}', rtm)[:40])
for val in [2702, 5158, 5001, 9517, 2, 3]:
    print(' rtm first', val, rtm.find(struct.pack('<i', val)))

# ndrnm / elrnm are renumber maps from solver - not in pure preprocess
# Check if .sel has readable content
sel = open(os.path.join(ref, 'Case_01b.sel'), 'rb').read()
print('\nSEL size', len(sel), 'ascii', ''.join(chr(b) if 32 <= b < 127 else '.' for b in sel[:200]))
