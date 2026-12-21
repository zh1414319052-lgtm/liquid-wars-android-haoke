#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""JDK 17+ and tools/fjord/build-native.sh. No Android device or radio required."""
from pathlib import Path
import ast, subprocess as sp, os, sys
root = Path(__file__).resolve().parents[2]
os.chdir(root)
out = Path(os.environ.get("FLEET_TEST_BUILD", root/"build/fleet-tests"))
out.mkdir(parents=True,exist_ok=True)
src=Path("app/src/main/java/com/xenris/liquidwarsos")
# Read just the Java doubles from the project's earlier standalone Bluetooth check.
decl=ast.parse(Path("tools/check_bluetooth_transport.py").read_text(encoding="utf-8"))
stubs=ast.literal_eval(next(node.value for node in decl.body if isinstance(node,ast.Assign)
                    and any(getattr(k,'id','')=='sources' for k in node.targets)))
files=[]
for name,code in stubs.items():
    path=out/name
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(code,encoding="utf-8")
    files.append(path)
files += [src/(name+'.java') for name in ['Client','server/Server','server/SubServer','server/LanRoom',
    'net/GameTransport','net/GameWire','net/TcpTransport','net/LanPeer','net/FleetSession',
    'net/BluetoothTransport','net/BluetoothPermissions','net/BluetoothPeers']]
files.append(Path('tools/shoals/FleetPeer.java'))
sp.run(['javac','-encoding','UTF-8','-d',out,*files],check=True)
for test in ['BluetoothTransportCheck','FleetPeer']:
    sp.run(['java','-cp',out,test],check=True,timeout=65)
