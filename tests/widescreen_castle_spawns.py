"""Castle objects in the wide view, headless.

Mario floats through a castle (position and invincibility are assigned; the
original parser, spawners and scrolling are not). Checks that Bowser's flames
appear with widescreen on and off, and that wide objects enter past the
original right edge. Does not certify combat.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

from coop_cycle_runtime import State

AREA={1:(0x60,4),2:(0x62,4),3:(0x63,3),4:(0x61,4),5:(0x62,3),6:(0x60,3),7:(0x64,4),8:(0x65,3)}


def walk(exe,rom,mods,out,world,wide,stop,step):
    out.mkdir(parents=True);shutil.copytree(mods,out/'mods')
    env={k:v for k,v in os.environ.items() if not k.startswith(('NESRECOMP_','LNG_','SDL_'))}
    env.update(NESRECOMP_NO_LAUNCHER='1',NES_NETPLAY='0',LNG_TEST_HIDDEN='1',
               SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',SDL_RENDER_DRIVER='software')
    env['PATH']=str(exe.parent)+os.pathsep+env['PATH']
    route=out/'route.input'

    def run(label,state,count,events,every=0):
        start=State(state).frame if state else 0
        route.write_text(''.join(f'{start+n} {keys}\n' for n,keys in events))
        points=list(range(start,start+count,every)) if every else [start+count-1]
        files=[out/f'{label}-{n}.state' for n in range(len(points))]
        argv=[str(exe),str(rom),'--headless','--no-save','--mods-root',str(out/'mods'),
              '--widescreen',wide,'--input',str(route),'--frames',str(start+count)]
        if state:argv+=['--load-state',str(state)]
        for n,path in zip(points,files):argv+=['--save-state',f'{n}:{path}']
        p=subprocess.run(argv,cwd=out,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        assert p.returncode==0,(label,p.returncode,p.stdout[-2000:])
        return files

    s=State(run('boot',None,360,[(0,'-'),(90,'START'),(96,'-')])[-1])
    pointer,area=AREA[world]
    for address,value in {0x750:pointer,0x75f:world-1,0x75c:3,0x760:area,0x75b:0,0x752:0,0x772:0}.items():
        s.ram[address]=value
    seed=out/'seed.state';s.write(seed)
    current=next(p for p in run('load',seed,256,[(0,'-')],8)
                 if State(p).ram[0x772]==3 and State(p).ram[0xe]==8)
    rows=[]
    while True:
        s=State(current)
        if s.ram[0x71a]*256+s.ram[0x71c]>=stop or len(rows)>400:return rows
        for address,value in {0x57:40,0x400:0,0xce:60,0xb5:1,0x9f:0,0x433:0,0x1d:0,0x79e:0,
                              0x79f:255,0x716:1,0x490:255,0x785:0,0x7f8:3,0x7f9:9}.items():
            s.ram[address]=value
        s.write(seed);current=run('step',seed,step,[(0,'RIGHT B')])[-1]
        r=State(current).ram;camera=r[0x71a]*256+r[0x71c]
        rows.append(dict(camera=camera,frenzy=r[0x6cb],record=r[0x739],
            slots=[[r[0x0f+i],r[0x16+i],r[0x6e+i]*256+r[0x87+i]-camera] for i in range(6)]))
        assert r[0xe]==8,('Left normal play',rows[-1])


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ['exe','rom','out']:ap.add_argument('--'+key,required=True,type=Path)
    ap.add_argument('--mods',type=Path,default=Path(__file__).resolve().parents[1]/'mods/preloaded')
    ap.add_argument('--world',type=int,default=2,choices=[2,3,5])
    ap.add_argument('--stop',type=int,default=2000);ap.add_argument('--step',type=int,default=16)
    args=ap.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    result={}
    for wide in ['off','16:9']:
        rows=walk(args.exe.resolve(),args.rom.resolve(),args.mods.resolve(),
                  (args.out/wide.replace(':','x')).resolve(),args.world,wide,args.stop,args.step)
        seen={kind:[slot[2] for row in rows for slot in row['slots'] if slot[0]==1 and slot[1]==kind]
              for kind in (0x15,0x2d)}
        result[wide]=dict(flames=len(seen[0x15]),flameFirst=max(seen[0x15],default=None),
                          bowserFirst=max(seen[0x2d],default=None),rows=rows)
        print(wide,{k:v for k,v in result[wide].items() if k!='rows'},flush=True)
    (args.out/'result.json').write_text(json.dumps(result,indent=1)+'\n')
    assert result['off']['flames'] and result['16:9']['flames'],"Bowser's flames never spawned"
    assert result['16:9']['bowserFirst']>result['off']['bowserFirst'],'Bowser still enters at the original edge'
    print('PASS')


if __name__=='__main__':main()
