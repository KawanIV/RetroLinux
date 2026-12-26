"""R11 UI preferences and GTK styling; no credentials or global theme override."""
import os
from pathlib import Path
import retrolinux_profiles as p

DEFAULTS={"boot":"1","slides":"1","interval":"6","sounds":"1","volume":"70","notifications":"1","quick":"1","music":"1","music-volume":"30"}
def preferences(pid=None):
    d=DEFAULTS.copy()
    for line in p.read(p.profile(pid)/"ui.conf").splitlines():
        fields=line.split()
        if len(fields)!=2 or fields[0] not in d:continue
        k,v=fields
        if k=="interval" and v.isdigit() and 3<=int(v)<=15:d[k]=v
        elif k in ("volume","music-volume") and v.isdigit() and 0<=int(v)<=100:d[k]=v
        elif k not in ("interval","volume","music-volume") and v in ("0","1"):d[k]=v
    return d
def save(values,pid=None):
    p.atomic(p.profile(pid)/"ui.conf","".join(f"{k} {values[k]}\n" for k in DEFAULTS))
def style():
    from gi.repository import Gtk,Gdk,GLib
    if p.read(p.base()/"theme")=="classic" or os.environ.get("RETROLINUX_FORCE_CLASSIC"):return
    screen=Gdk.Screen.get_default()
    if screen is None:return
    css=Gtk.CssProvider()
    # Use the exact same stylesheet as external GTK settings tools.
    stylesheet=Path(__file__).resolve().parents[2]/"share/themes/RetroLinux/gtk-3.0/gtk.css"
    try:css.load_from_path(str(stylesheet))
    except (OSError,GLib.Error):return
    Gtk.StyleContext.add_provider_for_screen(screen,css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

def classic():
    return p.read(p.base()/"theme")=="classic" or bool(os.environ.get("RETROLINUX_FORCE_CLASSIC"))

def brand():
    from gi.repository import Gtk
    row=Gtk.Box(spacing=7)
    from gi.repository import GdkPixbuf
    file=Path(__file__).resolve().parents[2]/"share/retrolinux/logo.png"
    try:logo=Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(file),32,32,True))
    except Exception:logo=Gtk.Image.new_from_icon_name("applications-games-symbolic",Gtk.IconSize.DIALOG)
    row.pack_start(logo,False,False,0)
    label=Gtk.Label();label.set_markup('<b><i>Retro<span foreground="#377900">Linux</span></i></b> <small>R12.3</small>')
    row.pack_start(label,False,False,0)
    return row

def header(title,profile=False):
    from gi.repository import Gtk
    row=Gtk.Box(spacing=14);row.get_style_context().add_class("rl-header")
    row.pack_start(brand(),False,False,0)
    row.pack_start(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL),False,False,0)
    label=Gtk.Label(label=title,xalign=0);label.get_style_context().add_class("rl-title")
    row.pack_start(label,True,True,0)
    if profile:
        user=Gtk.Label(label=p.read(p.profile()/"name","Jogador"));user.set_ellipsize(3);user.set_max_width_chars(16)
        row.pack_end(user,False,False,0)
        from retrolinux_surfaces import avatar_values
        image=Gtk.Image.new_from_pixbuf(smooth_avatar_pixbuf(avatar_values(),40));row.pack_end(image,False,False,0)
    return row

def decorate_dialog(dialog,title):
    from gi.repository import Gtk
    dialog.set_position(Gtk.WindowPosition.CENTER)
    if classic():return
    box=dialog.get_content_area()
    bar=header(title)
    box.pack_start(bar,False,False,0);box.reorder_child(bar,0)

def avatar_pixbuf(v,size=224):
    from gi.repository import GdkPixbuf,GLib
    import retrolinux_avatar as art
    src=GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(art.rgb(v)),GdkPixbuf.Colorspace.RGB,False,8,art.SIZE,art.SIZE,art.SIZE*3)
    return src.scale_simple(size,size,GdkPixbuf.InterpType.NEAREST)

def smooth_avatar_pixbuf(values,size=224):
    from retrolinux_surfaces import avatar_png
    from gi.repository import GdkPixbuf
    loader=GdkPixbuf.PixbufLoader.new_with_type("png")
    loader.write(avatar_png(size=size,values=values));loader.close()
    return loader.get_pixbuf()
