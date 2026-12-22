"""R11 UI preferences and GTK styling; no credentials or global theme override."""
import os
from pathlib import Path
import retrolinux_profiles as p

DEFAULTS={"boot":"1","slides":"1","interval":"6","sounds":"1","volume":"70","notifications":"1","quick":"0"}
def preferences(pid=None):
    d=DEFAULTS.copy()
    for line in p.read(p.profile(pid)/"ui.conf").splitlines():
        fields=line.split()
        if len(fields)!=2 or fields[0] not in d:continue
        k,v=fields
        if k=="interval" and v.isdigit() and 3<=int(v)<=15:d[k]=v
        elif k=="volume" and v.isdigit() and 0<=int(v)<=100:d[k]=v
        elif k not in ("interval","volume") and v in ("0","1"):d[k]=v
    return d
def save(values,pid=None):
    p.atomic(p.profile(pid)/"ui.conf","".join(f"{k} {values[k]}\n" for k in DEFAULTS))
def style():
    from gi.repository import Gtk,Gdk
    if p.read(p.base()/"theme")=="classic" or os.environ.get("RETROLINUX_FORCE_CLASSIC"):return
    screen=Gdk.Screen.get_default()
    if screen is None:return
    css=Gtk.CssProvider()
    css.load_from_data(b"""
    window, dialog { background-color:#e9ebf0; color:#1c2023; }
    headerbar, .titlebar { background-image:none; background-color:#dfe3eb; color:#1c2023; border-radius:0; }
    button { background-image:none; background-color:#f5f6fa; color:#1c2023; border-radius:0; border:1px solid #bfc3cc; box-shadow:none; padding:7px 12px; }
    button:hover, button:focus, button:checked, button.suggested-action {background-color:#377900;color:white; border-color:#84cc00;}
    button:disabled {color:#717782;background-color:#dfe3eb;}
    entry, combobox button, spinbutton {background-image:none; background-color:#f5f6fa; border-radius:0; color:#1c2023;}
    entry:focus, combobox:focus {border-color:#377900;}
    selection, row:selected {background-color:#377900;color:white;}
    .rl-heading {background-color:#377900;color:white;padding:12px;font-size:20px;font-weight:bold;}
    .rl-avatar {background-color:#e7eee1;}
    .rl-header {background-color:#dfe3eb;border-bottom:1px solid #bfc3cc;padding:10px;}
    .rl-title {font-size:19px;font-weight:bold;}
    .rl-sidebar {background-color:#e0ebd5;padding:12px;}
    .rl-guide {background-color:#f5f6fa;}
    .rl-guide button {min-height:30px; padding:5px 12px; text-shadow:none;border-color:#d1d6df;}
    .rl-guide .rl-sidebar button {margin-bottom:5px;}
    .rl-guide .rl-sidebar button.rl-section-active {background-color:#377900;color:white;border-color:#377900;}
    .rl-footer {background-color:#dfe3eb;padding:10px;}
    .rl-toolbar {background-color:#dfe3eb;}
    .rl-toolbar button {background-color:#377900;color:white;border-color:#377900;font-weight:bold;padding:5px 12px;}
    .rl-toolbar button:hover,.rl-toolbar button:focus {background-color:#659b00;border-color:#84cc00;}
    .rl-guide button:hover:not(:focus):not(.rl-section-active) {background-color:#e0ebd5;color:#27323c;border-color:#b8c6af;}
    .rl-guide button:focus {background-color:#377900;color:white; border:1px solid #84cc00;}
    .rl-guide button:disabled {color:#717782;background-color:#dfe3eb;}
    """)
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
    label=Gtk.Label();label.set_markup('<b><i>Retro<span foreground="#377900">Linux</span></i></b> <small>R11.1</small>')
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
        raw=p.read(p.profile()/"avatar").split()
        try:v=[int(raw[i]) for i in range(5)]
        except (ValueError,IndexError):v=[0]*5
        image=Gtk.Image.new_from_pixbuf(avatar_pixbuf(v,32));row.pack_end(image,False,False,0)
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
