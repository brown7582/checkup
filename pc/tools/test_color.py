"""중요도 색이 PC 앱 화면, 복사한 글, 시트의 요약 창에서 같은지 본다.
① 문진표 7종: 무작위 답으로 만든 실제 요약(보내기는 막음) ② 안내문: 시트 요약에 나오는 줄 전체"""
import os,sys,re,json,glob,html as H_
from playwright.sync_api import sync_playwright
H=os.path.dirname(os.path.abspath(__file__));R=H+'/../..';N=int(sys.argv[1]) if len(sys.argv)>1 else 25
sys.path[:0]=[R+'/audit/checkup'];import memo
src=open(R+'/audit/munjin/fuzz.py',encoding='utf-8').read();FJ=src[src.index('JS=r"""')+7:src.index('"""\nforms=')]
FJ=FJ[:FJ.index(' for(let i=0;i<N;i++){try{fill()}')]+" const out=[];for(let i=0;i<N*3&&out.length<N;i++){try{fill();let bad=false;for(let st=1;st<=4;st++)if(T.firstMiss(st))bad=true;if(bad)continue;T.go(4);T.submit();const s=T.summary();out.push({t:T.sumText(s),h:T.sumHTML(s)});T.go(0)}catch(e){}}return out}"
CLEAN="h=>h.replace(/<[^>]*>/g,t=>/^<\\/?(b|p|div|span|br)( style=\"[#0-9a-zA-Z:;.,% -]*\")?\\s*\\/?>$/.test(t)?t:'!!'+t)"
LN="h=>{const d=document.createElement('div');d.innerHTML=h;document.body.appendChild(d);const o=[];const w=n=>{const k=[...n.children].filter(c=>c.tagName==='DIV');if(k.length&&![...n.childNodes].some(c=>c.nodeType===3&&c.textContent.trim()))k.forEach(w);else{const c=getComputedStyle(n);o.push([n.textContent,c.color,+c.fontWeight>=700])}};[...d.children].forEach(w);d.remove();return o}"
RED='rgb(179, 38, 30)';ORG='rgb(194, 94, 0)';bad=[];cnt={}
def ck(ok,*m):
    if not ok:bad.append(m)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--host-resolver-rules=MAP * 127.0.0.1'])
    d=b.new_page();d.add_init_script("window.__c=[];document.addEventListener('copy',()=>{const g=getSelection();if(g.rangeCount){const n=[...document.body.children].at(-1);__c.push({'text/html':(n.innerHTML||''),color:[...(n.querySelectorAll?n.querySelectorAll('div'):[])].map(e=>getComputedStyle(e).color).join()})}})");d.goto('file://'+H+'/out/미리보기.html');d.wait_for_selector('#mj li[data-id]')
    def copied():
        d.evaluate('__c.length=0');d.click('#cpr');d.wait_for_function('__c.length>0');return d.evaluate('__c[0]')
    for f in sorted(glob.glob('/home/claude/munjin/*/index.html')):
        k=f.split('/')[-2]
        if k in('k','sheet','a'):continue
        h=open(f,encoding='utf-8').read().replace('window.__t={','window.__t={sumHTML,');open('/tmp/col_'+k+'.html','w',encoding='utf-8').write(h)
        g=b.new_page();g.route('https://**',lambda r:r.abort());g.add_init_script('window.__noSend=1;window.__staff=1;history.pushState=()=>{}');g.goto('file:///tmp/col_'+k+'.html');g.wait_for_function('window.__t')
        out=g.evaluate(FJ,N);cnt[k]=[len(out),0,0];g.close()
        for o in out:
            T=o['t'].split('\n');ck(re.match(r'^\[[^\]]+ 문진표\] 콩이 (\d+y|\d+mo)( \d+mo)? (CM|SF|M|F) · \d+/\d+ \d\d:\d\d$',T[0]),k,'첫 줄',T[0]);ck(T[-4:]==['','보호자 요약 확인 후 제출','','[추가 문진] '],k,'끝줄',T[-4:]);ck(o['h'].endswith('<div><br></div><div>[추가 문진] </div>'),k,'끝줄 서식');ck('문진번호' not in o['t'] and '제출 ·' not in T[0],k,'옛 말이 남음')
            if k=='hc':   # 시트가 안내문 기록을 맨 위에 붙인 모양 → 첫 줄 아래로 옮겨져야 한다
                x=d.evaluate('r=>hqOrd(hqOrd(r))',dict(text='검진 안내 앱 기록 12/20 · 001\n- 심잡음\n\n'+o['t'],html='<div style="margin:0 0 8px"><div><b>검진 안내 앱 기록 12/20 · 001</b></div><div>- 심잡음</div></div>'+o['h']));X=x['text'].split('\n')
                ck(X[0]==T[0] and X[1:3]==['검진 안내 앱 기록 12/20 · 001','- 심잡음'] and X[3:]==T[1:],k,'기록 줄 순서',X[:4]);ck([z[0].strip() for z in d.evaluate(LN,x['html']) if z[0].strip()]==[z.strip() for z in X if z.strip()],k,'기록 줄 서식 순서')
            ck('!!' not in d.evaluate(CLEAN,o['h']),k,'시트의 요약 창이 서식 일부를 글자로 바꿈')
            d.evaluate("o=>{rows=[{id:1,at:'10:00',kind:'예시',who:'강아지/콩이/6살',text:o.t,html:o.h,ph:[]}];rows.forEach(hqOrd);openRow(1)}",o)
            L=d.evaluate(LN,d.evaluate("document.getElementById('db').innerHTML"));c=copied();same=lambda x:d.evaluate("h=>{const e=document.createElement('div');e.innerHTML=h;return e.innerHTML}",x);ck(same(c['text/html'])==same(o['h']),k,'복사한 서식이 다름')
            T=[x for x in o['t'].split('\n') if x.strip()];ck([x[0].strip() for x in L if x[0].strip()]==[x.strip() for x in T],k,'글자만 복사와 내용이 다름',[x for x in T if x.strip() not in[y[0].strip() for y in L]][:2])
            for t,cl,bo in L:
                if t.startswith('우선 진료 · '):ck(cl==RED and bo,k,t[:60],cl,bo);cnt[k][1]+=1
                if t.startswith('우선 확인 · '):ck(cl==ORG and bo,k,t[:60],cl,bo);cnt[k][1]+=1
            cnt[k][2]+=sum(1 for t,cl,bo in L if cl==RED);d.click('#dx')
    pg=b.new_page();pg.add_init_script("window.__noSend=1;window.fetch=()=>Promise.reject('막음');");__import__('subprocess').run([sys.executable,R+'/audit/checkup/mk.py'],check=True);pg.goto('file:///home/claude/v6/_t.html');pg.wait_for_timeout(300);n=0;lv=[0]*4;cut=[0,0]
    for sp,y in [('개',.25),('개',2),('개',6),('개',12),('고양이',.25),('고양이',2),('고양이',8),('고양이',12)]:
        for nm,x,bb in memo.cases(pg,sp,y):
            m=pg.evaluate(memo.JS,[sp,y,x]);n+=1;chart='\n'.join(['[건강검진] 예시',*m['head'],'','할 일',*['□ '+t for t in m['todo']],'','기본 구성 외 추가 항목',*(['- '+t for t in m['tail']] or ['- 없음'])])
            a=dict(id=9,day='12/27',at='10:00',today=True,no='1',prev=False,owner='예시',ph='0000',pet='콩이',info=f'{sp} · 만 6세 · 믹스 · 암컷 (중성화)',plan='만 6세 건강검진',cost='313000',req='',jin='\n'.join(m['jin']),prep='\n'.join(m['prep']),chart=chart)
            d.evaluate('a=>{aps=[a];openAp(9)}',a);h=d.evaluate("document.getElementById('db').innerHTML");L=d.evaluate(LN,h);got=[t for t,_,_ in L if t.strip()]
            ck(got[0]=='[건강검진 안내문] 콩이 6y SF · 12/27 10:00' and got[1]=='믹스 · 보호자 예시 (뒤 0000) · 안내문 번호 1',got[:2]);want=[t for t in (a['jin']+'\n'+a['prep']+'\n'+chart).split('\n') if t.strip()];ck([t for t in got[3:] if not re.match(r'^\[(진찰 전 확인|준비·검체|차트용 요약)\]$',t)]==[t.strip() for t in want],nm,'빠지거나 바뀐 줄')
            for t,cl,bo in L[3:]:
                l=t.replace('□ ','',1);w=3 if re.search('진료 우선|악성 종양 남아',l) else 1 if re.search('^⚠ (최근 변화|빠른 보기)|^확인 필요|^보호자 걱정|이름 모름|^할 일$|^기본 구성 외 추가 항목$',l) else 2 if re.search('^⚠|금식 시간 따로|방광천자 보류',l) else 0
                q=3 if cl==RED and bo else 2 if cl==RED else 1 if bo else 0;ck(q==w,nm,t[:70],q,w);lv[w]+=1
            ck('undefined' not in h and 'null' not in h,nm,'이상한 글자')
            ch,ct=d.evaluate('[cur.html,cur.text]');CL=[x[0].strip() for x in d.evaluate(LN,ch) if x[0].strip()];scr=[x.strip() for x in got]
            nb=lambda X:{x.replace('□ ','',1) for x in X}-{'[진찰 전 확인]','[준비·검체]'};ck(CL[0]==scr[0] and CL[1]=='믹스 · 보호자 예시 · 안내문 번호 1' and ct.split('\n')[:3]==CL[:3],nm,'첫 줄',CL[:2]);ck(nb(CL[2:])==nb(scr[2:]),nm,'복사할 때 빠진 줄',list(nb(scr)^nb(CL))[:2])
            ti=CL.index('할 일');up,dn=CL[3:CL.index('[차트용 요약]')],[x.replace('□ ','',1) for x in CL[ti+1:]];ck(not [x for x in up if x in dn],nm,'아직 겹치는 줄');cut[0]+=len(scr)-len(CL);cut[1]+=1 if len(scr)>len(CL) else 0
            ck([x for x in dn]==[x.replace('□ ','',1) for x in scr[scr.index('할 일')+1:]],nm,'할 일이 바뀜');tx=[x.strip() for x in ct.split('\n') if x.strip()];ck(set(tx[3:])==set(CL[3:]),nm,'글자만 복사가 다름',list(set(tx[3:])^set(CL[3:]))[:3])
            ck(not any(CL[i] in('[진찰 전 확인]','[준비·검체]') and CL[i+1].startswith('[') for i in range(len(CL)-1)),nm,'빈 제목이 남음')
            if n%60==1:c=copied();ck(same(c['text/html'])==same(ch) and '<pre' not in ch and 'class=' not in ch,nm,'복사한 서식이 다름')
            d.click('#dx')
    print('문진표 [요약 수, 우선 줄, 빨간 줄]',cnt);print('안내문',n,'건 · 줄 [보통, 굵게, 빨강, 빨강 굵게]',lv);print('복사할 때 뺀 겹친 줄',cut[0],'· 해당 안내문',cut[1]);print('어긋남',len(bad));[print('  !!',x) for x in bad[:10]];b.close();sys.exit(1 if bad else 0)
