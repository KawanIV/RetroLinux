import datetime as dt
import os
import sys
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'config/includes.chroot/usr/local/bin'))
import retrolinux_profiles as p
import retrolinux_stats as s
with tempfile.TemporaryDirectory() as home:
    os.environ['HOME']=home
    assert s.summary()['seconds']==0 and s.summary()['ra'] is None
    pid=p.create('Teste')
    assert s.summary(pid)['created']
    p.update_history(pid,'NES','/games/Tetris.nes',120)
    p.update_history(pid,'NES','/games/Tetris.nes',60)
    p.update_history(pid,'PS1','/games/Crash.cue',600)
    stats=s.summary(pid)
    assert (stats['seconds'],stats['sessions'],stats['games'])==(780,3,2)
    assert stats['favorite']=='Crash' and stats['console']=='PlayStation'
    assert sum(stats['months'].values())==780
    assert s.summary('default')['games']==0
    p.atomic(p.profile()/'play-months.tsv','')
    s.record_month(pid,60,dt.datetime(2026,2,1,0,0,30).timestamp())
    assert s.monthly(pid)=={'2026-01':30,'2026-02':30}
    p.atomic(p.retroarch_config(pid),'cheevos_username = "demo"\n')
    p.atomic(p.profile(pid)/'ra-web-key','sample_key_123')
    def mock(endpoint,args):
        if endpoint=='API_GetUserPoints':return {'Points':200,'SoftcorePoints':50}
        return {'Total':2,'Results':[{'GameID':1,'NumAwarded':4,'NumAwardedHardcore':3},{'GameID':2,'NumAwarded':5,'NumAwardedHardcore':5}]}
    assert s.sync(pid,mock)['achievements']==9
    before=p.read(p.profile(pid)/'ra-stats.tsv')
    assert 'sample_key' not in before
    try:s.sync(pid,lambda e,a: mock(e,a) if e=='API_GetUserPoints' else {'Total':2,'Results':[]})
    except ValueError:pass
    else:raise AssertionError('partial result accepted')
    assert p.read(p.profile(pid)/'ra-stats.tsv')==before
    p.atomic(p.retroarch_config(pid),'cheevos_username = "other"\n')
    assert s.ra_cache(pid) is None
    p.atomic(p.profile('default')/'history.tsv',f"{p.key('NES','/games/legacy.nes')}\t123\t100\t1\t\n")
    assert s.summary('default')['seconds']==100 and not s.summary('default')['months'] and not s.summary('default')['created']
print('Profile statistics: OK')
