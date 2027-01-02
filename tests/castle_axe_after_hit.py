"""A hit before the 1-4 boss must not stop the screen short of the axe (#60).

Requires an original USA/World ROM and a cycle build. Mario is floated through
the first part of the castle and put on its floor; from there on the run is
controller input only, and the hit, the scroll lock and the axe are the game's
own. Walk back may not change a run that never walks back, so each run must
equal the one without it, frame by frame.
"""
import argparse
import hashlib
import json
from pathlib import Path

from castle_maze_cycle import Probe
from coop_cycle_runtime import State

ROM_SHA256='f61548fdf1670cffefcc4f0b7bdcdd9eaba0c226e3b74f8666071496988248de'
# Controller input from the start state: run, meet the fire, jump on for the axe.
INPUT=[(0,'RIGHT B'),(87,'RIGHT B A'),(111,'RIGHT B'),(138,'RIGHT B A'),(158,'RIGHT B'),(226,'RIGHT A'),
       (234,'RIGHT B'),(259,'RIGHT B A'),(271,'RIGHT B'),(307,'RIGHT B A'),(321,'RIGHT B'),
       (351,'RIGHT B A'),(368,'RIGHT B'),(394,'RIGHT B A'),(417,'RIGHT B'),(462,'RIGHT B A'),
       (470,'RIGHT B'),(502,'RIGHT B A'),(530,'RIGHT B'),(560,'RIGHT B A'),(572,'-'),(605,'RIGHT A'),
       (618,'-'),(663,'RIGHT B A'),(686,'-'),(717,'RIGHT B A'),(733,'RIGHT B'),(749,'RIGHT A'),(753,'-')]


def observe(s):
    r=s.ram
    return dict(x=r[0x6d]*256+r[0x86],y=(r[0xb5]-1)*256+r[0xce],camera=r[0x71a]*256+r[0x71c],
                engine=r[0xe],mode=r[0x770],status=r[0x756],locked=r[0x723],scroll=r[0x73d])


def poke(source,target,values):
    s=State(source)
    for address,value in values.items():s.ram[address]=value
    s.write(target);return target


def start_state(p):
    """Big Mario running on the castle floor at camera 1636."""
    boot,_,_=p.run('boot',None,360,[(0,'-'),(90,'START'),(96,'-')])
    seed=poke(boot,p.out/'load.state',{0x750:0x60,0x75f:0,0x75c:3,0x760:4,0x75b:0,0x752:0,0x772:0,0x756:1,0x754:0})
    _,files,_=p.run('load',seed,256,[(0,'-')],8)
    current=next(f for f in files if State(f).ram[0x772]==3 and State(f).ram[0xe]==8)
    for _ in range(400):
        camera=observe(State(current))['camera']
        if camera>=1620:break
        seed=poke(current,p.out/'float.state',{0x57:40,0xce:60,0xb5:1,0x9f:0,0x433:0,0x1d:0,0x79f:255,0x716:1,
                                               0x490:255,0x785:0,0x7f8:3,0x7f9:9})
        current,_,_=p.run('float',seed,8,[(0,'RIGHT B')])
    x=camera+100
    seed=poke(current,p.out/'floor.state',{0x6d:x>>8,0x86:x&255,0xce:176,0xb5:1,0x57:40,0x700:40,0x400:0,0x9f:0,
                                           0x433:0,0x1d:0,0x79e:0,0x79f:0,0x716:0,0x490:255,0x754:0,0x756:1,0x33:1,0x45:1})
    return p.run('before-the-hit',seed,4,[(0,'RIGHT B')])[0]


def case(args,wide,back):
    p=Probe(args,1,wide,back);state=start_state(p)
    _,files,_=p.run('run',state,620,INPUT,4)
    rows=[observe(State(f)) for f in files]
    hit=next((r for r in rows if r['status']==0),None)
    locked=[r['camera'] for r in rows if r['locked'] and r['mode']==1]
    far=max(r['x'] for r in rows if r['mode']==1)
    return dict(wide=wide,back=back,hit=hit,lockedCamera=locked[-1] if locked else None,farthest=far,
                axe=any(r['mode']==2 for r in rows),rows=rows,state=str(state))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ['exe','rom','out']:ap.add_argument('--'+key,required=True,type=Path)
    ap.add_argument('--mods',type=Path,default=Path(__file__).resolve().parents[1]/'mods/preloaded')
    args=ap.parse_args()
    for key in ['exe','rom','out','mods']:setattr(args,key,getattr(args,key).resolve())
    assert hashlib.sha256(args.rom.read_bytes()).hexdigest()==ROM_SHA256
    args.out.mkdir(parents=True,exist_ok=False)
    cases=[];failed=0
    # INPUT was found with Widescreen on (the default), where it takes the hit
    # before the boss and then the axe. The narrow view has other fire to meet.
    for wide in [True,False]:
        stock=case(args,wide,False);walk=case(args,wide,True);cases+=[stock,walk]
        if wide:
            assert stock['hit'] and not stock['hit']['locked'],('no hit before the boss',stock['hit'])
            assert stock['axe'],('the input does not reach the axe without Walk back',stock['farthest'])
        for c in [stock,walk]:
            print('wide',wide,'walk back',c['back'],'hit at camera',c['hit'] and c['hit']['camera'],'screen stops at',c['lockedCamera'],
                  'farthest x',c['farthest'],'AXE' if c['axe'] else 'STOPPED SHORT OF THE AXE',flush=True)
        if walk['rows']!=stock['rows']:
            failed=1;print('FAIL: Walk back changed the run',flush=True)
    (args.out/'result.json').write_text(json.dumps(cases,indent=1)+'\n')
    if failed:raise SystemExit(1)
    print('PASS')


if __name__=='__main__':main()
