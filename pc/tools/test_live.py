"""올릴 폴더 그대로 열어 본다: 처음 링크 넣기, 틀린 링크, 연결 끊김, 새 app.bin 바꿔 끼우기, 바깥 전송 막힘, 원래 기능.
구글 쪽 응답은 모두 가짜로 만들고, 열쇠는 화면에 찍지 않는다."""
import os,sys,json,shutil,subprocess,time,re
from playwright.sync_api import sync_playwright
H=os.path.dirname(os.path.abspath(__file__));W='/tmp/desklive';shutil.rmtree(W,ignore_errors=True);shutil.copytree('/home/claude/checkup',W+'/checkup',ignore=shutil.ignore_patterns('.git','desk2','pc'))
shutil.copytree(H+'/..',W+'/checkup/pc',ignore=shutil.ignore_patterns('tools','README.md'))
ck=open('/home/claude/gate/ck.txt').read().strip();sv=subprocess.Popen([sys.executable,'-m','http.server','8797','-d',W],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
ok=lambda n,c:print(('통과 ' if c else '!! 실패 ')+n)
MJ=lambda i,p='':{'id':1000+i,'at':'10:%02d'%i,'kind':'소화기','who':'예시 / 아이%d'%i,'text':p or '예시','ph':[]}
AP=lambda i:{'id':5000+i,'day':'12/27','at':'10:%02d'%i,'today':i>5,'no':'1','prev':False,'owner':'예시','ph':'%04d'%i,'pet':'아이%d'%i,'info':'','plan':'','cost':'1000','req':'','jin':'','prep':'','chart':''}
st=dict(new=False,dn=set(),mj=[MJ(1)],ap=[],down=False,chk=0,acts=[],out=[])
def gs(r):
    u=r.request.url;a=re.search(r'[?&]act=(\w+)',u).group(1);st['acts'].append(a);k=re.search(r'[?&]k=(\w+)',u)
    if st['down']:return r.abort()
    if a=='chk':j={'ok':True,'mode':'full','ck':ck} if k and k.group(1)=='TESTLINK' else {'ok':False,'why':'bad'}
    elif a=='today':j={'ok':True,'rows':[dict(x,dn=x['id'] in st['dn']) if st['new'] else x for x in st['mj']]}
    elif a=='done':
        if st['new']:st['dn'].add(int(re.search(r'[?&]id=(\d+)',u).group(1)));j={'ok':True}
        else:j={'ok':False}
    elif a=='list':j={'ok':True,'rows':[]}
    elif a=='apps':j={'ok':True,'rows':st['ap']}
    elif a=='new':j={'ok':True,'kind':'상세','url':'https://x/?k=AAAA','until':'1월 10일'}
    else:j={'ok':True}
    r.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'application/json'},body=json.dumps(j))
def ext(r):
    if 'localhost:8797' in r.request.url:return r.continue_()
    st['out'].append(r.request.url[:80]);r.abort()
try:
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--host-resolver-rules=MAP * 127.0.0.1, EXCLUDE localhost']);c=b.new_context(viewport=dict(width=1440,height=900));c.grant_permissions(['clipboard-read','clipboard-write']);c.route('**/*',ext);c.route('https://script.google.com/**',gs)
    pg=c.new_page();er=[];pg.on('pageerror',lambda e:er.append(str(e)));U='http://localhost:8797/checkup/pc/';pg.goto(U)
    pg.fill('#pin','0000');pg.click('#pinok');pg.wait_for_selector('#cksetup:not([hidden])');ok('비밀번호 뒤 상시 링크를 묻는다',True);pg.screenshot(path='/tmp/shot/11_링크넣기.png')
    pg.fill('#cklink','https://brown7582.github.io/checkup/?k=WRONGKEY');pg.click('#cklinkok');pg.wait_for_function("document.getElementById('ckmsg').textContent.includes('열 수 없습니다')");ok('틀린 링크는 거절하고 기억하지 않는다',pg.evaluate("localStorage.getItem('desk_ck')")is None)
    pg.fill('#cklink','https://brown7582.github.io/checkup/?k=TESTLINK');pg.click('#cklinkok');pg.wait_for_selector('#ckform:not([hidden])',timeout=20000);ok('맞는 링크로 열린다',True)
    def look(t):
        pg.click('#ckbr');pg.keyboard.type(t);pg.keyboard.press('Enter');pg.wait_for_selector('.ckp b');pg.wait_for_timeout(150);return pg.locator('.ckp b').all_inner_texts()
    r=look('말티즈 9살');ok('말티즈 9살 '+str(r),r==['313,000원','381,000원'])
    ok('열쇠가 저장소에 남지 않는다',not pg.evaluate("k=>JSON.stringify(localStorage).includes(k)",ck))
    ok('화면에 검사센터 원가 정보 없음',not any(w in pg.content() for w in['그린벳케어','Wellness Screen']))
    f=[x for x in pg.frames if x!=pg.main_frame][0]
    t=f.evaluate("async()=>{let a='막힘',b='막힘';try{await fetch('http://localhost:8797/x');a='나감'}catch(e){}try{parent.localStorage.length;b='닿음'}catch(e){}return a+b}");ok('숨은 창은 전송도, PC 앱 저장소 접근도 안 됨',t=='막힘막힘')
    pg.reload();pg.wait_for_selector('#ckform:not([hidden])',timeout=20000);ok('다시 열면 링크를 다시 묻지 않는다',True)
    # 새 app.bin
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM;import base64,gzip
    key=base64.urlsafe_b64decode(ck+'='*(-len(ck)%4));raw=open(W+'/checkup/app.bin','rb').read();h=gzip.decompress(AESGCM(key).decrypt(raw[:12],raw[12:],None)).decode();assert h.count('bp:20000')==1;h=h.replace('bp:20000','bp:40000');iv=os.urandom(12)
    look('말티즈 9살');open(W+'/checkup/app.bin','wb').write(iv+AESGCM(key).encrypt(iv,gzip.compress(h.encode()),None));pg.evaluate('ckFresh()');pg.wait_for_function("document.querySelector('.ckp b').textContent!=='313,000원'",timeout=15000);ok('보호자용 앱 금액이 바뀌면 켜 둔 채로 따라간다 '+pg.inner_text('.ckp b'),True)
    # 원래 기능
    pg.click('[data-kind=full]');pg.wait_for_function("document.getElementById('okm').textContent.length>5");ok('링크 만들기',True)
    pg.click('#mj li[data-id]');ok('문진표 열기',pg.is_visible('#dlg'));pg.click('#dx');pg.click('#rbtn');ok('진료실에서는 링크 칸이 숨는다',not pg.is_visible('#lkcard') and pg.is_visible('#ckcard'))
    # 목록 줄이기
    ck5=lambda:pg.locator('#mj li[data-id] .w').all_inner_texts()
    st['mj']=[MJ(i,'우선 진료 · 예시' if i==2 else '') for i in range(12,0,-1)];st['ap']=[AP(i) for i in range(9,0,-1)];pg.evaluate("LS.s('pc_done','{}')");pg.reload();pg.wait_for_function("document.querySelectorAll('#mj li[data-id]').length>1&&document.querySelectorAll('#ap li[data-ap]').length>1")
    x=ck5();ok('문진표 최근 5개 + 안 연 우선 1개 '+pg.inner_text('#mjm'),len(x)==6 and x[0].endswith('아이2') and pg.inner_text('#mjm')=='더보기 6건 · 새로 온 것 6건')
    pg.click('#mj li[data-id="1002"]');pg.click('#dx');ok('우선 문진표는 열어 보기만 해서는 접히지 않는다',len(ck5())==6)
    pg.click('#mj li[data-id="1002"]');pg.click('#cpr');pg.wait_for_function("document.getElementById('cpr').textContent==='복사했습니다'");pg.click('#dx');ok('서식 포함 복사를 하면 접힌다',len(ck5())==5 and not any(i.endswith('아이2') for i in ck5()))
    pg.click('#mjm');ok('더보기로 모두 보이고 접기로 바뀐다',len(ck5())==12 and pg.inner_text('#mjm')=='접기');pg.click('#mjm');ok('접으면 다시 5개',len(ck5())==5)
    st['mj']=[MJ(13,'우선 확인 · 예시')]+st['mj'];pg.evaluate('poll()');pg.wait_for_function("document.querySelector('#mj li .w').textContent.endsWith('아이13')");ok('새 우선 문진표는 맨 위에 뜬다',len(ck5())==5)
    n=lambda:pg.locator('#ap li[data-ap]').count();ok('안내문 5개 '+pg.inner_text('#apm'),n()==5 and pg.inner_text('#apm')=='더보기 4건');pg.fill('#apq','0001');ok('찾기는 접힌 것까지 찾는다',n()==1 and not pg.is_visible('#apm'));pg.fill('#apq','');pg.click('#apm');ok('안내문 더보기',n()==9);pg.click('#rbtn');ok('최근 만든 링크는 접혀 있다',pg.is_visible('#lkcard') and not pg.is_visible('#links'));pg.click('#lkd summary');ok('누르면 보인다',pg.is_visible('#links'))
    st['mj']=[MJ(1),MJ(2),MJ(3)];pg.evaluate('poll()');pg.wait_for_function("document.querySelectorAll('#mj li[data-id]').length===3");ok('5개가 안 되면 더보기가 없다',not pg.is_visible('#mjm'))
    # 새로 온 것 표시(빨간 점)와 아이콘 숫자
    st['mj']=[MJ(42),MJ(41)];st['ap']=[dict(AP(9),prev=True),AP(8),AP(7),AP(3)];BD="window.__b=[];navigator.setAppBadge=n=>{__b.push(n);return Promise.resolve()};navigator.clearAppBadge=()=>{__b.push(0);return Promise.resolve()}"
    def pc():
        k=b.new_context(viewport=dict(width=1440,height=900));k.grant_permissions(['clipboard-read','clipboard-write']);k.route('**/*',ext);k.route('https://script.google.com/**',gs);k.add_init_script("if(location.host)localStorage.setItem('desk_pin','0');if(location.host&&!localStorage.getItem('desk_room'))localStorage.setItem('desk_room','1')");q=k.new_page();q.on('pageerror',lambda e:er.append(str(e)));q.add_init_script(BD);q.goto(U);q.wait_for_selector('#mj li[data-id]');q.wait_for_selector('#ap li[data-ap]');return q
    A,B=pc(),pc();mn=lambda q:[x[-2:] for x in q.locator('#mj li.new .w').all_inner_texts()];an=lambda q:[int(x) for x in q.locator('#ap li.new').evaluate_all('l=>l.map(e=>e.dataset.ap-5000)')];bd=lambda q:q.evaluate('__b.at(-1)')
    ok('처음 쓰는 PC: 오늘 것만 새로 온 것, 다시 작성되어 밀린 것은 제외',an(A)==[8,7] and mn(A)==['42','41']);ok('아이콘 숫자는 문진표와 안내문을 함께 센다',bd(A)==4)
    A.click('#mj li[data-id="1042"]');A.click('#cpt');A.wait_for_function("document.getElementById('cpt').textContent==='복사했습니다'");ok('열거나 글자만 복사하면 점이 남는다',mn(A)==['42','41'])
    A.click('#cpr');A.wait_for_function("document.getElementById('cpr').textContent==='복사했습니다'");A.click('#dx');ok('서식 포함 복사를 하면 점이 사라지고 숫자가 준다',mn(A)==['41'] and bd(A)==3)
    ok('서식 포함 복사에 내용이 들어 있다',A.evaluate("navigator.clipboard.readText()").strip()!='')
    A.click('#ap li[data-ap="5008"]');A.click('#dx');ok('안내문은 이 PC에서 열면 점이 사라지고 숫자도 준다',an(A)==[7] and bd(A)==2);B.evaluate('poll()');B.wait_for_timeout(200);ok('Apps Script를 고치기 전에는 문진표도 PC마다 따로',an(B)==[8,7] and mn(B)==['42','41'])
    A.reload();A.wait_for_selector('#ap li[data-ap]');A.wait_for_selector('#mj li[data-id]');ok('다시 켜도 기억한다',an(A)==[7] and mn(A)==['41'])
    for x in st['ap']:x['today']=False
    A.evaluate('loadApps()');A.wait_for_timeout(300);ok('안내문은 날이 바뀌어도 열기 전이면 점이 남는다',an(A)==[7])
    kp,st['ap']=st['ap'],[];A.evaluate('loadApps()');A.wait_for_timeout(200);st['ap']=kp;A.evaluate('loadApps()');A.wait_for_timeout(200);ok('안내문 목록이 잠깐 비었다 돌아와도 열람 기록이 남는다',an(A)==[7])
    A.evaluate("LS.s('pc_day','어제')");A.evaluate('poll()');A.wait_for_timeout(300);ok('문진표는 날이 바뀌면 새로 시작한다',mn(A)==['42','41']);
    # Apps Script를 고친 뒤: 한 번 복사하면 모든 PC에서 사라진다
    st['new']=True;st['mj']=[MJ(44),MJ(43)]+st['mj'];[q.evaluate('poll()') for q in(A,B)];A.wait_for_timeout(200);A.click('#mj li[data-id="1044"]');A.click('#cpr');A.wait_for_function("document.getElementById('cpr').textContent==='복사했습니다'");A.click('#dx');A.wait_for_timeout(200);b0=bd(B);B.evaluate('poll()');B.wait_for_timeout(200)
    ok('한 PC에서 복사하면 다른 PC에서도 점과 숫자가 준다','44' not in mn(B) and '43' in mn(B) and bd(B)==b0-1);ok('안내문은 여전히 PC마다 따로',an(A)==[7] and an(B)==[8,7])
    st['down']=True;A.click('#mj li[data-id="1043"]');A.click('#cpr');A.wait_for_timeout(300);A.click('#dx');st['down']=False;A.evaluate('poll()');A.wait_for_timeout(300);B.evaluate('poll()');B.wait_for_timeout(200);ok('끊겼을 때 복사한 것도 이어지면 전해진다','43' not in mn(B))
    C=pc();ok('나중에 켠 PC에도 복사한 것은 점이 없다','44' not in mn(C) and '43' not in mn(C));C.context.close()
    ok('이름 옆에 나이·성별',A.evaluate("sigT(sigM({who:'강아지/콩이/6살',text:'[소화기 문진표] 콩이 6y SF · 12/27 11:06\\n구토'}))")=='콩이 6y SF · 강아지')
    A.context.close();B.context.close();st['new']=False;st['dn']=set()
    # 알림: 무엇이 언제 뜨는지 (시계를 손으로 돌린다)
    p2=c.new_page();p2.on('pageerror',lambda e:er.append(str(e)));p2.add_init_script("window.__n=[];window.Notification=class{constructor(t,o){__n.push([t,o]);window.__last=this}close(){}static get permission(){return 'granted'}static requestPermission(){return Promise.resolve('granted')}}")
    st['mj']=[MJ(31)];p2.goto(U);p2.wait_for_selector('#mj li[data-id]');N=lambda:p2.evaluate('__n');ok('앱을 켤 때 이미 와 있던 것은 알림을 띄우지 않는다',N()==[])
    st['mj']=[MJ(33,'우선 진료 · 예시'),MJ(32)]+st['mj'];p2.evaluate('poll()');p2.wait_for_function('__n.length>=2');n=N();ok('새 문진표마다 알림 하나씩',len(n)==2);ok('우선 문진표만 누를 때까지 남는다',[x[1].get('requireInteraction') for x in n]==[False,True] and n[1][0].startswith('우선 진료'))
    p2.evaluate('poll()');p2.wait_for_timeout(300);ok('같은 문진표를 두 번 알리지 않는다',len(N())==2)
    p2.evaluate('__last.onclick()');ok('알림을 누르면 그 문진표가 열린다',p2.is_visible('#dlg') and '10:33' in p2.inner_text('#dt'));p2.click('#dx')
    st['down']=True;p2.evaluate("window.__D=Date.now");[(p2.evaluate(f'Date.now=()=>__D()+{m*60000}'),p2.evaluate('poll()')) for m in range(0,9)];ok('5분 넘게 끊기면 한 번만 알린다',len(N())==3 and '받아 오지 못하고' in N()[2][0])
    st['down']=False;st['mj']=[MJ(34)]+st['mj'];p2.evaluate('poll()');st['mj'],keep=[],st['mj'];p2.evaluate('poll()');p2.wait_for_timeout(200);st['mj']=keep;p2.evaluate('poll()');p2.wait_for_timeout(200);ok('목록이 잠깐 비었다 돌아와도 다시 알리지 않는다',len(N())==4)
    ok('끊긴 동안 온 것은 이어지면 알린다',len(N())==4 and N()[3][1]['tag']=='mj1034');p2.evaluate('Date.now=__D')
    n0=len(N());st['ap']=[dict(AP(12),info='개 · 만 6세 · 말티즈 · 암컷 (중성화)'),dict(AP(11),prev=True)]+st['ap'];p2.evaluate('loadApps()');p2.wait_for_timeout(300);n=N()[n0:];ok('새 안내문도 알림이 뜬다(다시 작성되어 밀린 것은 빼고)',len(n)==1 and n[0][0]=='건강검진 안내문 도착' and '6y SF' in n[0][1]['body'] and n[0][1]['tag']=='ap5012')
    p2.evaluate('loadApps()');p2.wait_for_timeout(200);ok('같은 안내문을 두 번 알리지 않는다',len(N())==n0+1);p2.evaluate('__last.onclick()');ok('안내문 알림을 누르면 열린다',p2.is_visible('#dlg') and '6y SF' in p2.inner_text('#dt'));p2.click('#dx')
    p2.click('#tbtn');ok('알림 시험을 누르면 10초를 알려 준다','10초' in p2.inner_text('#tbtn'));p2.wait_for_function('__n.length>=6',timeout=15000);ok('알림 시험이 뜬다',N()[-1][0]=='알림 시험' and p2.inner_text('#tbtn')=='알림 시험');p2.close()
    st['down']=True;pg.reload();pg.wait_for_function("document.getElementById('ckmsg').textContent.includes('연결하지 못했습니다')");ok('연결이 끊기면 알려 준다',True)
    st['down']=False
    # 틀이 바뀐 경우
    iv=os.urandom(12);h2=h.replace('\nrender();window.__OK=1;','\nrender( );window.__OK=1;');open(W+'/checkup/app.bin','wb').write(iv+AESGCM(key).encrypt(iv,gzip.compress(h2.encode()),None));pg.reload();pg.wait_for_function("document.getElementById('ckmsg').textContent.includes('불러오지 못했습니다')");ok('보호자용 앱 틀이 바뀌면 금액 대신 알림',True)
    ok('구글로 보낸 일 '+str(sorted(set(st['acts']))),set(st['acts'])<={'pin','chk','today','list','apps','new','done'});ok('그 밖의 바깥 요청 없음 '+str(st['out'][:3]),not st['out']);ok('오류 없음 '+str(er[:2]),not er);b.close()
finally: sv.terminate();shutil.rmtree(W,ignore_errors=True)
