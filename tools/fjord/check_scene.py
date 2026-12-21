# SPDX-License-Identifier: GPL-3.0-or-later
"""Run inside Blender with Fjord.blend open. Read-only asset handoff check."""
import bpy, json, math, struct
from pathlib import Path

level=Path(bpy.data.filepath).resolve()
base=level.parent
dest=base.parents[2]/'app'/'fjord'/'art'
manifest=json.loads((base/'manifest.json').read_text())
assert level.name=='Fjord.blend'
images=[i for i in bpy.data.images if i.source=='FILE' and i.users]
assert images and all(i.packed_file and i.size[0]>0 for i in images)
assert len(bpy.data.cameras)>=2
for name,xyz in manifest['pivots'].items():
    obj=bpy.data.objects[name]
    assert obj.type=='MESH' and len(obj.data.polygons)>0,name
    assert math.dist(tuple(obj.matrix_world.translation),(xyz[0],-xyz[2],xyz[1]))<.001,name
print('Blender',bpy.app.version_string,'packed images',len(images),'cameras',len(bpy.data.cameras),
      'mesh objects',sum(o.type=='MESH' for o in bpy.data.objects))
for name in ('shelves','mechanisms'):
    data=(dest/(name+'.glb')).read_bytes()
    magic,v,n,m,t=struct.unpack_from('<4sIII4s',data)
    assert magic==b'glTF' and v==2 and n==len(data) and t==b'JSON'
    doc=json.loads(data[20:20+m])
    nodes={node.get('name'):node for node in doc['nodes']}
    if name=='mechanisms':
        for key,xyz in manifest['pivots'].items():
            assert math.dist(xyz,nodes[key]['translation'])<.001,key
    triangles=sum(doc['accessors'][p['indices']]['count']//3
                  for mesh in doc['meshes'] for p in mesh['primitives'])
    print(name,len(doc['meshes']),'meshes',triangles,'triangles')
print('OK - all',len(manifest['pivots']),'origins agree in Blender, manifest and GLB')
