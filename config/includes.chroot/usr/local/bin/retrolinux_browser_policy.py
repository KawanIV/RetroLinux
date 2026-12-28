"""Read-only inexpensive resource check when returning from Firefox."""
from pathlib import Path
def pressure_status(home=None,meminfo=Path('/proc/meminfo')):
    try:
        vals={k:int(v.split()[0]) for line in meminfo.read_text().splitlines() if ':' in line for k,v in [line.split(':',1)] if k in ('MemTotal','MemAvailable')}
        low=vals['MemAvailable']<max(256*1024,vals['MemTotal']*.12) or vals['MemTotal']<=1536*1024
    except (OSError,ValueError,KeyError):return False,False
    if not low:return False,False
    home=Path(home or Path.home())
    # Known locations only. Do not claim the absence of active downloads.
    import itertools
    for folder in (home/'Downloads',home/'RetroLinux/Downloads'):
        try:
            if any(x.name.endswith('.part') for x in itertools.islice(folder.iterdir(),512)):return True,True
        except OSError:pass
    return True,False
