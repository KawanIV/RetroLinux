"""One original emblem per profile; shared by SDL and GTK."""
from pathlib import Path
import json
import retrolinux_profiles as profiles
ATLAS=Path(__file__).resolve().parents[2]/"share/retrolinux/emblems.png"
def normalize(value):
    try:
        index=int(value)
        return index if 0<=index<64 else 0
    except (ValueError,TypeError):return 0
def load(pid=None):
    return normalize(profiles.read(profiles.profile(pid)/"emblem","0"))
def save(pid,index):
    if type(index) is not int or not 0<=index<64:raise ValueError("Emblema inválido.")
    profiles.atomic(profiles.profile(pid)/"emblem",str(index)+"\n")
def names():
    values=json.loads(ATLAS.with_suffix(".json").read_text())
    if len(values)!=64:raise ValueError("Galeria inválida.")
    return values
