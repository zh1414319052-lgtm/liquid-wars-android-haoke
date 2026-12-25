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
if '--memory' in sys.argv:
    # Rooms, order relay, digests and AI takeover without any local listener.
    # TCP and RFCOMM adapters are NOT exercised in this mode.
    rooms=[('50','0'),('1','0'),('2','tactics'),('50','tactics')]
    jobs=[sp.Popen(['java','-cp',out,'FleetPeer','memory',*room]) for room in rooms]
    jobs.append(sp.Popen(['java','-cp',out,'FleetPeer','versions']))
    try:codes=[job.wait(timeout=65) for job in jobs]
    finally:
        for job in jobs:job.kill()
    print('NOT_TESTED: TCP and RFCOMM adapters (--memory)')
    sys.exit(any(codes))
for test in ['BluetoothTransportCheck','FleetPeer']:
    sp.run(['java','-cp',out,test],check=True,timeout=65)
sp.run(['java','-cp',out,'FleetPeer','versions'],check=True,timeout=30)
