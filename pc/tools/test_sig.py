"""이름 옆 나이·성별이 일곱 문진표의 실제 요약 글에서 맞게 나오는지, 안내문에서도 맞는지 본다. (문진표는 보내기를 막고 연다)"""
import os,sys,random,glob
from playwright.sync_api import sync_playwright
H=os.path.dirname(os.path.abspath(__file__));M='/home/claude/munjin';rd=random.Random(5);bad=0;n=0
SX=[('수컷','했어요','CM'),('수컷','안 했어요','M'),('암컷','했어요','SF'),('암컷','안 했어요','F'),('','','')]
NAMES=['소화기 문진표','피부 문진표','식욕·활력 문진표','호흡기 문진표','비뇨기 문진표','수술·마취 전 문진표','건강검진 문진표']
def OLD(nm,sp,y,mo,w):
    m=int(mo or 0);ag=(y+'y' if y!='0' else '')+((' ' if y!='0' else '')+f'{m}mo' if m else '')
    return '12.27(일) 10:00 제출 · 문진번호 1234 · 예시 문진\n'+' '.join(x for x in [nm,sp,ag,w] if x)+' · 구토'
NM=['콩이','보리 ','두 부','A/B','초코·라떼','6살이','','강아지','SF','뭉치 2호']
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--host-resolver-rules=MAP * 127.0.0.1'])
    d=b.new_page();d.goto('file://'+H+'/out/미리보기.html');d.wait_for_selector('#mj li[data-id]')
    for f in sorted(glob.glob(M+'/*/index.html')):
        k=f.split('/')[-2]
        if k in('k','sheet','a'):continue
        g=b.new_page();g.route('https://**',lambda r:r.abort());g.add_init_script('window.__noSend=1;window.__staff=1');h=open(f,encoding='utf-8').read();assert h.count('window.__t={')==1,k;open('/tmp/sig_'+k+'.html','w',encoding='utf-8').write(h.replace('window.__t={','window.__t={setSub(x){sub=x},'));g.goto('file:///tmp/sig_'+k+'.html');g.wait_for_function('window.__t')
        for i in range(60):
            sx,ne,w=rd.choice(SX);y=rd.choice(['0','1','2','6','13','18']);mo=rd.choice(['','0','3','8','11']);nm=rd.choice(NM);sp=rd.choice(['강아지','고양이'])
            if y=='0' and mo in('','0'):mo='4'
            t=g.evaluate("a=>{const T=window.__t;T.setSub({when:'12/27 10:00',no:'0001',sec:0});Object.assign(T.A,a);return T.sumText(T.summary())}",dict(name=nm,sp=sp,yr=y,mo=mo,sex=sx or None,neu=ne or None,sym=[]))
            if t.split('\n')[0].split('] ')[0][1:] not in NAMES:bad+=1;print('!! 첫 줄 이름',k,t.split('\n')[0])
            if i%3==0:t=OLD(nm,sp,y,mo,w)   # 12/27까지의 옛 요약
            if k=='hc' and i%2:t='검진 안내 앱 기록 12/20 · 001\n- 콩이 심잡음\n- 두 번째 줄\n\n'+t
            who='/'.join(x for x in [sp,nm.strip(),(y+'살') if y!='0' else mo+'개월'] if x)
            m=int(mo or 0);ag=(y+'y' if y!='0' else '')+((' ' if y!='0' else '')+f'{m}mo' if m else '')
            want=dict(nm=nm.strip() or '이름 없음',sp=sp,sg=' '.join(x for x in [ag,w] if x));got=d.evaluate('r=>sigM(r)',dict(who=who,text=t));n+=1
            if got!=want:
                bad+=1
                if bad<8:print('!! 다름',k,want,got,repr(t[:120]))
        g.close()
    for info,w in [('개 · 만 6세 · 말티즈 · 암컷 (중성화)','6y SF'),('고양이 · 만 13세 · 코리안 숏헤어 · 수컷 (중성화)','13y CM'),('개 · 8개월 · 푸들 (토이·미니어처) · 수컷','8mo M'),('개 · 만 1세 · 암컷','1y F'),('','')]:
        got=d.evaluate('i=>sigA({info:i,pet:"콩이"})',info);n+=1
        if got['sg']!=w or (info and got['sp']!=('고양이' if '고양이' in info else '강아지')):bad+=1;print('!! 안내문 다름',info,got)
    print('이름·나이·성별',n,'건 · 다름',bad);b.close();sys.exit(1 if bad else 0)
