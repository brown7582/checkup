"""PC 앱의 금액이 보호자용 앱과 같은지 견준다. ① 확인받은 대표 사례 ② 무작위 조합
python3 test_engine.py [마릿수] [시작 번호]"""
import sys,os,json,subprocess
from playwright.sync_api import sync_playwright
H=os.path.dirname(os.path.abspath(__file__));R=H+'/../..';N=int(sys.argv[1]) if len(sys.argv)>1 else 1500;SEED=int(sys.argv[2]) if len(sys.argv)>2 else 7
subprocess.run([sys.executable,R+'/audit/checkup/mk.py'],check=True);subprocess.run([sys.executable,H+'/build.py','check'],check=True)
sys.path.insert(0,R+'/audit/checkup');import cases_table as ct
REF="""x=>{const S=T_.S,Z=window.__Z=window.__Z||JSON.stringify(S),go=(sel,xr)=>{for(const k of Object.keys(S))delete S[k];Object.assign(S,JSON.parse(Z),{greetDone:true,pname:'콩이',emgn:'y',chg:'n',tx:'n',mode:'full',pt:'n',dz:'n',medq:'n',prev:'ok',diet:['dry'],plan:'n',adopt:'n',sex:'수컷 (중성화)',mixq:'pure',mix:false},JSON.parse(JSON.stringify(x)));T_.applyU();S.xopen=true;S.step=T_.STEPS.indexOf('quote');T_.render();/* 조건이 바뀌면 앱이 고른 검사를 비우므로, 한 번 그린 뒤에 고른다 */S.sel=Object.fromEntries(sel.map(i=>[i,true]));S.xreq=[...xr];T_.render();return S.qtot};
const lo=go([],[]),o=T_.compute().out,g={base:[],rec:[],con:[]};for(const i in o)g[o[i].g].push(i);const xl=[...document.querySelectorAll('[data-x]')].map(b=>b.dataset.x);const hi=go(g.rec,[]);
const pick=(window.__p||[]),sel=pick.filter(i=>g.rec.includes(i)||g.con.includes(i)),xr=pick.filter(i=>xl.includes(i));const tot=go(sel,xr);const p=(S.step=T_.STEPS.indexOf('prep'),T_.render(),document.getElementById('app').innerText);
return{lo,hi,tot,g,xl,fast:p.includes('8시간 전부터')?'8h':p.includes('평소처럼 밥을')?'no':'ask'}}"""
def q2s(q):
    h,m=q['hist'],q['med'];on=bool(h or m)
    return dict(sp=q['sp'],yr=q['yr'],mo=q['mo'],breeds=[q['breed']] if q['breed'] else [],mixq=q['kind'],mix=q['kind']=='mix',wt=q['wt'],since=q['since'],origin=q['origin'],hist={k:'dx' for k in h},dz='y' if h else 'n',worse='n',med=m,medq='y' if m else 'n',tx='y' if on else 'n',prev='skip' if q['gap'] else 'ok')
import random;rd=random.Random(SEED)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--host-resolver-rules=MAP * 127.0.0.1'])
    a=b.new_page();a.goto('file:///home/claude/v6/_t.html');a.wait_for_timeout(300)
    d=b.new_page();d.goto('file://'+H+'/out/점검.html');d.wait_for_selector('#ckform:not([hidden])',timeout=20000)
    L=d.evaluate("()=>({br:BR.map(({sp,breed,kind})=>({sp,breed:breed||'',kind})),dm:DM.map(({t,id,s})=>({t,id,s}))})")
    bad=0;n=0
    def cmp(q,x,pick,nm=''):
        global bad,n;n+=1
        a.evaluate('p=>{window.__p=p}',pick);r=a.evaluate(REF,x);q=dict(q,sel=pick);e=d.evaluate('q=>ckAsk(q)',q)
        g={k:sorted(i['id'] for i in e['items'] if i['g']==k) for k in ['base','rec','con']};w={k:sorted(i for i in r['g'][k]) for k in g}
        df=[k for k in ['lo','hi','tot','fast'] if r[k]!=e[k]]+([] if g==w else ['구성'])+([] if sorted(r['xl'])==sorted(i['id'] for i in e['xl']) else ['추가 목록'])
        if df:
            bad+=1
            if bad<9:print('!! 다름',nm,df,json.dumps(q,ensure_ascii=False),r['lo'],e['lo'],r['hi'],e['hi'],r['tot'],e['tot'],g,w)
        return e
    old={o['nm']:o for o in json.load(open(R+'/cases/대표사례.json'))};k=0
    for grp,cs in ct.L:
        for nm,x in cs:
            if x.get('chg')=='y' or x.get('plan')=='y' or x.get('adopt')=='y':continue
            q=dict(sp=x['sp'],breed=x['breeds'][0],kind='pure',wt='',yr=x['yr'],mo=x.get('mo',''),since=x.get('since',''),origin='',hist=list(x.get('hist',{})),med=x.get('med',[]),gap=False)
            e=d.evaluate('q=>ckAsk(q)',dict(q,sel=[]));o=old[nm];k+=1
            if (e['lo'],e['hi'])!=(o['lo'],o['hi']):bad+=1;print('!! 대표 사례와 다름',nm,e['lo'],o['lo'],e['hi'],o['hi'])
    print('확인받은 대표 사례',k,'마리')
    for i in range(N):
        br=rd.choice(L['br']);yg=rd.random()<.18;mo=rd.randint(2,11) if yg else 0
        dm=[z for z in L['dm'] if not z['s'] or z['s']==br['sp']];h=[z['id'] for z in dm if z['t']=='hist'];m=[z['id'] for z in dm if z['t']=='med']
        q=dict(br,wt=rd.choice('sml') if br['sp']=='개' and br['kind']!='pure' else '',yr='0' if yg else str(rd.randint(1,18)),mo=str(mo) if yg else '',since=rd.choice(['2w','more','old']) if yg else '',origin=rd.choice(['','shop','home']) if yg else '',
          hist=rd.sample(h,rd.choice([0,0,0,1,1,2])),med=rd.sample(m,rd.choice([0,0,0,1,1,2])),gap=rd.random()<.2)
        cmp(q,q2s(q),rd.sample(['us','fecal','ua','axr','cxr','bp','t4d','t4c','upc','nt','crp','cpl','ab','gia','fiv','fru','cpv','skin'],rd.choice([0,1,2,3,5])),str(i))
    print('무작위',N,'마리 · 다름',bad)
    b.close();sys.exit(1 if bad else 0)
