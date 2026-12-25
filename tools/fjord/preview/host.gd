# SPDX-License-Identifier: GPL-3.0-or-later
# Host adapter for running the exact C++ rules inside the Godot editor on macOS.
extends RefCounted
var host:Dictionary
var stream:FileAccess
var tree:SceneTree
var testing:=false

func _init(root:SceneTree)->void:
    tree=root
    testing="--fjord-test" in OS.get_cmdline_user_args()
    var dir:=ProjectSettings.globalize_path("res://preview/")
    host=OS.execute_with_pipe(dir+"fjord-core",[dir+"bay01.bin"],true)
    if host.is_empty():
        push_error("Rebuild the development preview with tools/fjord/preview.command")
        return
    stream=host.stdio

func read_bytes(count:int)->PackedByteArray:
    var bytes:=PackedByteArray()
    while bytes.size()<count:
        var data:=stream.get_buffer(count-bytes.size())
        if data.is_empty():
            push_error("Fjord preview pipe closed")
            stop()
            break
        bytes.append_array(data)
    return bytes

func packet(id:int,a:=0,b:=0,c:=0,d:=0)->PackedByteArray:
    if not stream:return PackedByteArray()
    stream.store_buffer(PackedInt32Array([id,a,b,c,d]).to_byte_array())
    stream.flush()
    var size:=read_bytes(4)
    if size.size()!=4:return PackedByteArray()
    var length:=size.decode_u32(0)
    if length>2600000:
        push_error("Invalid reply length")
        stop()
        return PackedByteArray()
    return read_bytes(length)

func compareView()->int:return 0
func screenState()->int:return 0
func revealed()->void:pass
func english()->bool:return "--en" in OS.get_cmdline_user_args()
func stop()->void:
    if stream:
        stream.close()
        stream=null
    host.clear()

func leave()->void:
    stop()
    tree.quit()

func bay(number:int,teams:int,level:int,seed_id:int,seat:int,practice:bool)->bool:
    var raw:=packet(16,number,teams+10*seat+100000000*int(practice),level,seed_id)
    return raw.size()==4 and raw.decode_s32(0)==1
func helm(kind:int,a:int,b:int,c:int)->int:
    var raw:=packet(17,kind,a,b,c)
    return raw.decode_s32(0) if raw.size()==4 else -1
func tide(ticks:int)->PackedInt32Array:return packet(18,ticks).to_int32_array()
func ocean()->PackedByteArray:return packet(20)
func lane(group:int)->PackedInt32Array:return packet(19,group).to_int32_array()
func harbor()->void:packet(21)
