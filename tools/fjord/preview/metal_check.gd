# SPDX-License-Identifier: GPL-3.0-or-later
extends SceneTree
const Vault=preload("res://shoals/vault.gd")
const Case=preload("res://shoals/vitrine.gd")
func _initialize()->void:
    call_deferred("run")
func run()->void:
    var catalog:=Vault.new()
    if not catalog.unpack():
        quit(1)
        return
    var args:=OS.get_cmdline_user_args()
    var path:=args[0]
    var window:=Case.new()
    root.add_child(window)
    window.arrange(catalog,448)
    for i in 23:
        window.exhibit(i)
        RenderingServer.force_draw(false)
        var frame:=window.get_texture().get_image()
        if not frame or frame.save_png(path.path_join("%02d.png"%i))!=OK:
            quit(2)
            return
        if args.size()>1:
            window.roll(Vector2(.69,.41))
            RenderingServer.force_draw(false)
            window.get_texture().get_image().save_png(path.path_join("%02d-side.png"%i))
    print("Cabinet • 23")
    window.free()
    quit(0)
