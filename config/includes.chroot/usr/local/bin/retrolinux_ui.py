"""R11 UI preferences and GTK styling; no credentials or global theme override."""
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
    if p.read(p.base()/"theme")=="classic":return
    screen=Gdk.Screen.get_default()
    if screen is None:return
    css=Gtk.CssProvider()
    css.load_from_data(b"""
    window,dialog { background-color:#f1f3ef; color:#263329; }
    button { background-image:none; background-color:#e3e9df; color:#253229; border-radius:0; border-color:#c0cbbd; }
    button:hover,button:checked,button.suggested-action {background-color:#397e22;color:white;}
    entry:focus,combobox:focus {border-color:#397e22;}
    selection, row:selected {background-color:#397e22;color:white;}
    """)
    Gtk.StyleContext.add_provider_for_screen(screen,css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
