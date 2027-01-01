"""아이패드 평가: 실제 평가 화면에서 만든 글 → 시트의 Desk.gs(가짜 시트) → PC 앱까지 이어서, 지난 평가 비교와 차트용 복사가 맞는지 본다.
비교 숫자와 반응 기준은 여기서 따로 계산한다. python3 test_ev.py (먼저 build.py demo)"""
import os,sys,json,random,re,subprocess
from playwright.sync_api import sync_playwright
H=os.path.dirname(os.path.abspath(__file__));K='/home/claude/mj/kiosk/src';random.seed(11);bad=0
def ok(n,c,x=''):
    global bad
    if not c:bad+=1
    if not c or not n.startswith('·'):print(('통과 ' if c else '!! 실패 ')+n,'' if c else str(x)[:900])
def rows(L): return json.loads(subprocess.run(['node',H+'/../../audit/gas/rows.js'],input=json.dumps(L),capture_output=True,text=True,check=True).stdout)['rows']
OPT="a=>{const T=window.__t;T.A=a;T.render();const o={};T.SECS.forEach(s=>{if(!s.w||s.w())T.flat(s.items()).forEach(q=>{if(q.id&&q.o&&(!q.w||q.w()))o[q.id]=q.o.map(x=>x.split('|')[0].replace(/^[~!]/,''))})});return o}"
RUN="([a,no])=>{const T=window.__t;T.A=a;T.render();const m=[1,2,3,4].map(i=>T.firstMiss(i)).filter(Boolean);if(m.length)return 'MISS '+m;T.go(4);T.submit();T.go(0);const b=JSON.parse(window.__sent);b.raw.ev.no=no;return JSON.stringify(b)}"
sg=lambda v:('+' if v>0 else '-' if v<0 else '±')+(str(abs(v)) if v!=int(v) else str(abs(int(v))))
D=['2026-12-28T01:00:00Z','2027-01-25T01:00:00Z','2027-02-22T01:00:00Z'];dl=['12/28','1/25','2/22']
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--host-resolver-rules=MAP * 127.0.0.1'])
    def op(f):
        g=b.new_page();g.route('https://**',lambda r:r.abort());g.add_init_script("window.__noSend=1;window.__PNO='0123';window.fetch=()=>new Promise(()=>{})");g.goto(f'file://{K}/{f}.html');g.wait_for_function('window.__t');return g
    P={f:op(f) for f in('pain','qol','cog')};ok('평가 화면 위에 환자번호가 보인다','환자번호 0123' in P['pain'].inner_text('#kpn'))
    c=b.new_context(viewport=dict(width=1300,height=950),timezone_id='Asia/Seoul');c.grant_permissions(['clipboard-read','clipboard-write']);d=c.new_page();er=[];d.on('pageerror',lambda e:er.append(str(e)[:200]));d.goto('file://'+H+'/out/미리보기.html');d.wait_for_selector('#mj li[data-id]')
    base=lambda sp,nm='콩이':dict(name=nm,yr='12',sp=sp,sex='수컷',neu='했어요')
    def dog(v,inj=0,tx=None,**k):
        a=base('강아지',**k);a['tx']=['리브렐라 주사'] if inj else tx or ['없음']
        if inj:a.update(inj_n='1번',inj_last='2–4주 전')
        for i,x in enumerate(v):a[f'cb{i+1}']=str(x)
        a['cb11']='보통';return a
    def cat(m,inj=0,tx=None,**k):
        a=base('고양이',**k);a['tx']=['솔렌시아 주사'] if inj else tx or ['없음']
        if inj:a.update(inj_n='1번',inj_last='2–4주 전')
        a['cs_pick']=list(m);o=P['pain'].evaluate(OPT,a)
        ks=sorted([k for k in o if re.match(r'cs_r\d+$',k)],key=lambda k:int(k[4:]));CS=[x for x in o['cs_pick'] if x in m]   # 질문은 고른 순서가 아니라 번호로 이어짐
        idx={x:'cs_r'+str(o['cs_pick'].index(x)) for x in m};assert set(idx.values())==set(ks)
        for x,s in m.items():a[idx[x]]=o[idx[x]][s-1]
        return a
    def go(f,L,no='0123'):
        q=[];
        for i,a in enumerate(L):
            s=P[f].evaluate(RUN,[a,no if isinstance(no,str) else no[i]]);assert s[0]=='{',s;q.append(dict(at=D[i],body=s))
        r=rows(q);v=d.evaluate('r=>{const v=evView(r);return{t:v.text,h:v.html,v:v.view,tag:rowTag(r)}}',r[0]);v['r']=r[0];return v
    cmpL=lambda v:v['t'].split('[지난 평가와 비교] ')[1].split('\n[')[0].split('\n') if '[지난 평가와 비교]' in v['t'] else []
    r1=lambda v:int(sum(v)/len(v)*10+.5+1e-9)/10
    # 개: 무작위로 치료 전 → 주사 후 → 주사 후
    for i in range(60):
        V=[[random.randint(0,h) for _ in range(10)] for h in random.choice([(10,5,3),(8,8,8),(3,10,2),(1,1,1)])];n=random.choice([2,3]);inj=random.choice([(0,1,1),(0,0,1),(1,1,1),(0,0,0)]);trt=random.random()<.5
        v=go('pain',[dog(x,j,None if not trt else ['먹는 진통소염제']) for x,j in zip(V[:n],inj)]);L=cmpL(v);S=[(r1(x[:4]),r1(x[4:])) for x in V[:n]];c0=S[-1];pr=S[-2]
        dt=f'{dl[n-2]} → {dl[n-1]} (28일)';two=lambda a:f'PSS {a[0]:.1f}→{c0[0]:.1f} ({sg(round(c0[0]-a[0],1))}) · PIS {a[1]:.1f}→{c0[1]:.1f} ({sg(round(c0[1]-a[1],1))})'
        jd=lambda a:'시작 점수가 낮아 반응 기준으로 판정하기 어려움' if a[0]<1 or a[1]<2 else '반응 기준 충족' if round(a[0]-c0[0],1)>=1 and round(a[1]-c0[1],1)>=2 else '반응 기준에 못 미침'
        cj=inj[n-1];non=[k for k in range(n-1) if not inj[k]];B=(non[-1] if non else None) if cj else (n-2 if not inj[n-2] and trt else None)
        w=[dt,two(pr)+(', '+jd(pr) if B==n-2 else '')]
        if B is not None and B!=n-2:w.append(f'주사 전({dl[B]}) 대비: {two(S[B])}, {jd(S[B])}')
        if n==3:w.append('흐름: '+' → '.join(f'{dl[k]} {S[k][0]:.1f}/{S[k][1]:.1f}' for k in range(3)))
        if cj and B is None:w.append('주사 전 평가 기록이 없어 반응 기준은 판정하지 않음')
        ok('· 개 비교',L==w,(L,w))
    # 고양이
    A3=['높은 곳에 뛰어오르기','걷기','놀기'];B3=['걷기','놀기','스크래처 긁기']
    for i in range(60):
        n=random.choice([2,3]);inj=random.choice([(0,1,1),(0,0,1),(1,1,1),(0,0,0)]);M=[{k:random.randint(1,5) for k in (random.sample(A3,3) if random.random()<.85 else B3)} for _ in range(n)]
        v=go('pain',[cat(m,j,['먹는 진통소염제']) for m,j in zip(M,inj)]);L=cmpL(v);c0=M[-1];pr=M[-2];T=lambda m:sum(m.values());same=lambda a:set(a)==set(c0);od=[x[0] for x in v['r']['ev']['sc']['b']]
        def jd(m):
            if T(m)<5:return '시작 점수가 3–4점이라 반응 기준으로 판정할 수 없음'
            wr=[k for k in od if c0[k]>m[k]];return ('반응 기준 충족' if T(m)-T(c0)>=2 and not wr else '반응 기준에 못 미침')+(f" (나빠진 행동: {', '.join(wr)})" if wr else '')+(' · 시작 점수가 7점 미만' if T(m)<7 else '')
        cj=inj[n-1];non=[k for k in range(n-1) if not inj[k]];B=(non[-1] if non else None) if cj else (n-2 if not inj[n-2] else None);w=[f'{dl[n-2]} → {dl[n-1]} (28일)']
        ds=lambda m:f'CSOM {T(m)}→{T(c0)} ({sg(T(c0)-T(m))})'
        if same(pr):w+=[ds(pr)+(', '+jd(pr) if B==n-2 else ''),' · '.join(f'{k} {pr[k]}→{c0[k]}' for k in od)]
        else:w.append('고른 행동이 달라 점수를 비교하지 않음 (지난번: '+', '.join(f"{x[0]} {x[1]}" for x in v['r']['hist'][-1]['sc']['b'])+')')
        if B is not None and B!=n-2:w.append(f'주사 전({dl[B]}) 대비: {ds(M[B])}, {jd(M[B])}' if same(M[B]) else f'주사 전({dl[B]})과 고른 행동이 달라 반응 기준은 판정하지 않음')
        if n==3 and all(same(m) for m in M):w.append('흐름: '+' → '.join(f'{dl[k]} {T(M[k])}' for k in range(3)))
        if cj and B is None:w.append('주사 전 평가 기록이 없어 반응 기준은 판정하지 않음')
        ok('· 고양이 비교',L==w,(L,w))
    # 삶의 질·인지기능
    Q=dict(q_hurt=[10,7,4,0],q_eat=[10,7,4,0],q_wat=[10,6,4,0],q_cln=[10,7,4,0],q_hap=[10,7,4,0],q_mov=[10,7,4,0],q_day=[10,7,5,2,0]);QN=['통증·호흡','식사','물','청결','즐거움','움직임','좋은 날'];oq=P['qol'].evaluate(OPT,base('강아지'))
    for i in range(40):
        n=random.choice([2,3]);X=[{k:random.randrange(len(v)) for k,v in Q.items()} for _ in range(n)]
        if i%8==0:X[-1]=dict(X[-2])
        v=go('qol',[dict(base('강아지'),**{k:oq[k][j] for k,j in x.items()}) for x in X]);L=cmpL(v);S=[[Q[k][x[k]] for k in Q] for x in X];a,c0=S[-2],S[-1];w=[f'{dl[n-2]} → {dl[n-1]} (28일)',f'총점 {sum(a)}→{sum(c0)} ({sg(sum(c0)-sum(a))})']
        dn=[f'{m} {x}→{y}' for m,x,y in zip(QN,a,c0) if y<x];up=[f'{m} {x}→{y}' for m,x,y in zip(QN,a,c0) if y>x]
        w+=(['나빠짐: '+' · '.join(dn)] if dn else [])+(['좋아짐: '+' · '.join(up)] if up else [])+([] if dn or up else ['영역별 점수는 지난번과 같음'])+(['흐름: '+' → '.join(f'{dl[k]} {sum(S[k])}' for k in range(3))] if n==3 else []);ok('· 삶의 질 비교',L==w,(L,w))
    F=[0,2,3,4,5];CN=['공간 인지','관계·반응','수면','배변'];st=lambda t:0 if t<=7 else 1 if t<=23 else 2 if t<=44 else 3;SN=['정상','경도','중등도','중증']
    for i in range(40):
        sp=random.choice(['강아지','고양이']);o=P['cog'].evaluate(OPT,base(sp));L2=[];S=[]
        for _ in range(2):
            a=dict(base(sp),ch_on='6개월–1년 전',sen=['해당 없음']);z=dict(a=0,b=0,c=0,d=0);w=random.choice([(9,1,1,1,1),(1,1,1,3,6),(1,)*5])
            for k,v in o.items():
                if re.match(r'[abcd]\d$',k):x=random.choices(range(5),w)[0];a[k]=v[x];z[k[0]]+=F[x]*(2 if k[0]=='c' else 1)
            L2.append(a);S.append(list(z.values()))
        v=go('cog',L2);L=cmpL(v);a,c0=S;x,y=sum(a),sum(c0);w=['12/28 → 1/25 (28일)',f'총점 {x}→{y} ({sg(y-x)})'+(f', CADES {SN[st(x)]}→{SN[st(y)]} 범위' if sp=='강아지' and st(x)!=st(y) else '')];up=[f'{m} {q}→{r}' for m,q,r in zip(CN,a,c0) if r>q];dn=[f'{m} {q}→{r}' for m,q,r in zip(CN,a,c0) if r<q]
        w+=(['나빠짐: '+' · '.join(up)] if up else [])+(['좋아짐: '+' · '.join(dn)] if dn else [])+([] if up or dn else ['영역별 점수는 지난번과 같음']);ok('· 인지기능 비교',L==w,(L,w))
    print('비교 계산 200건 끝, 어긋남',bad)
    ex=[]
    v=go('pain',[dog([7,2,5,4,4,3,6,4,7,8]),dog([5,1,3,3,3,2,3,3,3,4],1)]);ex.append(v);t=v['t'];ok('복사 글에는 [점수 해석]이 없고 화면에는 있다','점수 해석' not in t and '점수 해석' not in v['h'] and '점수 해석' in v['v'] and '복사되지 않습니다' in v['v'] and '복사되지 않습니다' not in v['h'],t)
    ok('복사 글은 첫 줄·추가 문진 형식을 지킨다',t.startswith('[관절 통증 평가] 콩이 12y CM · ') and t.endswith('[추가 문진] ') and '\n\n[추가 문진]' in t,t)
    hs=d.evaluate("h=>{const e=document.createElement('div');e.innerHTML=h;document.body.append(e);const t=e.innerText;e.remove();return t}",v['h']);ok('서식 복사와 글자 복사의 내용이 같다',re.sub(r'\s+','',hs)==re.sub(r'\s+','',t),(hs,t))
    w=go('pain',[dog([7]*10),dog([5]*10,1,nm='보리')]);ok('번호는 같은데 이름이 다르면 비교하지 않고 번호 확인',not cmpL(w) and '환자번호 확인' in w['tag'] and '번호를 확인해 주세요' in w['v'] and '확인해 주세요' not in w['h']+w['t'],w['v'][:500])
    w=go('pain',[dog([7]*10,nm='콩 이'),dog([5]*10,1)]);ok('띄어쓰기만 다른 이름은 같은 아이로 본다',len(cmpL(w))>1)
    w=go('pain',[dog([7]*10),dog([5]*10,1)],['123','456']);ok('번호가 다르면 첫 평가',not cmpL(w) and '첫 평가' in w['v'] and w['tag']=='',w['v'][:300])
    w=go('qol',[dict(base('고양이'),**{k:oq[k][0] for k in Q})],'');ok('번호 없는 옛 기록도 열린다','점수 해석' not in w['t'] and '삶의 질 70/70' in w['t'] and '환자번호' not in w['v'],w['v'][:300])
    ex+=[go('pain',[cat({'높은 곳에 뛰어오르기':4,'걷기':3,'놀기':3}),cat({'높은 곳에 뛰어오르기':3,'걷기':2,'놀기':2},1),cat({'높은 곳에 뛰어오르기':2,'걷기':2,'놀기':1},1)]),go('qol',[dict(base('강아지'),**{k:oq[k][j] for k,j in zip(Q,(1,0,1,0,1,1,1))}),dict(base('강아지'),**{k:oq[k][j] for k,j in zip(Q,(2,2,1,0,1,1,3))})])]
    # 실제로 눌러 보기
    R=[dict(v['r']) for v in ex]+[dict(w['r'])]
    sx="[수술·마취 전 문진표] 나비 7mo F · 12/28 10:00\n\n[수술 후 항생제]\n항생제 주사 희망 · 예상 추가 비용 12,100원 (보호자가 적은 3.2kg 기준, 먹는 약 5일분 뺌)\n\n보호자 요약 확인 후 제출"
    R.append(dict(id=9,at='09:00',who='고양이/나비/7개월',kind='수술·마취 전',text=sx,html='',ph=[]))
    d.evaluate("R=>{R.forEach((r,i)=>r.id=r.id+i);rows=R;seen={};mjOpen=true;paint()}",R);li=[x.replace('\n',' ') for x in d.locator('#mj li').all_inner_texts()];print(*li,sep='\n');ok('목록 표시','지난 평가 있음' in li[0] and any('항생제 주사 희망' in x for x in li),li)
    d.locator('#mj li').first.click();d.wait_for_timeout(200);d.screenshot(path='/tmp/shot/pc_ev.png');d.click('#cpt');d.wait_for_timeout(200);cb=d.evaluate('navigator.clipboard.readText()').replace('\r','');ok('글자만 복사',cb==ex[0]['t'],cb);d.click('#cpr');d.wait_for_timeout(300)
    ch=d.evaluate("navigator.clipboard.read().then(a=>a[0].getType('text/html')).then(x=>x.text())");ok('서식 포함 복사','점수 해석' not in ch and '지난 평가와 비교' in ch,ch[:300]);ok('복사하면 점이 사라진다',d.evaluate("Object.keys(seen).length")==1)
    for v in ex:print('-----');print(v['t'])
    ok('화면 오류 없음',not er,er);b.close()
print('실패',bad);sys.exit(1 if bad else 0)
