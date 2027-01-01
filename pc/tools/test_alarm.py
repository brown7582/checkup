"""창을 가려 둔 채 알림이 제때 오는지 실제 크롬으로 잰다(시계 늦추기를 끄지 않음).
python3 test_alarm.py 파일.html [분] [디버그 포트]  — 구글 대신 가짜 서버가 정해 둔 때에 문진표를 내준다."""
import sys,os,json,time,subprocess,threading,asyncio,tempfile,shutil,urllib.request,re
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
F=sys.argv[1];MIN=float(sys.argv[2]) if len(sys.argv)>2 else 13;PORT=int(sys.argv[3]) if len(sys.argv)>3 else 9301
WEB=PORT+1000;T0=time.time();h=open(F,encoding='utf-8').read()
h=re.sub(r'https://script\.google\.com/macros/s/[^"]+',f'http://localhost:{WEB}/gs',h)
sched=[60,150,275,395,450,520,585,640,700,755,820,880];rows=[];aps=[];down=[False];polls=[]
class S(BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def do_GET(s):
        ct='text/html; charset=utf-8'
        if s.path.startswith('/gs'):
            ct='application/json'
            if 'act=today' in s.path:
                polls.append(time.time()-T0)
                if down[0]:s.send_response(500);s.end_headers();return
                o={'ok':True,'rows':list(reversed(rows))}
            elif 'act=apps' in s.path:o={'ok':True,'rows':list(reversed(aps))}
            else:o={'ok':True,'rows':[]}
            b=json.dumps(o).encode()
        elif s.path.startswith('/a'):b=h.encode()
        elif s.path.startswith('/b'):b='<title>다른 창</title>다른 일을 하는 화면'.encode()
        else:s.send_response(404);s.end_headers();return
        s.send_response(200);s.send_header('content-type',ct);s.send_header('access-control-allow-origin','*');s.end_headers();s.wfile.write(b)
sv=ThreadingHTTPServer(('127.0.0.1',WEB),S);threading.Thread(target=sv.serve_forever,daemon=True).start()
D=tempfile.mkdtemp();ch=subprocess.Popen(['xvfb-run','-a','google-chrome','--no-sandbox','--no-first-run',f'--user-data-dir={D}',f'--remote-debugging-port={PORT}','--remote-allow-origins=*','--host-resolver-rules=MAP * 127.0.0.1, EXCLUDE localhost','about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
J="""(()=>{localStorage.setItem('desk_pin','0');const N=window.Notification;window.__n=[];window.Notification=new Proxy(N,{construct(t,a){const n=new t(...a);const e={t:Date.now(),h:a[0],k:!!(a[1]||{}).requireInteraction,s:0,x:0};window.__n.push(e);n.addEventListener('show',()=>e.s=1);n.addEventListener('error',()=>e.x=1);return n}})})()"""
async def main():
    import websockets
    for _ in range(60):
        try:v=json.load(urllib.request.urlopen(f'http://127.0.0.1:{PORT}/json/version'));break
        except Exception:time.sleep(.5)
    async with websockets.connect(v['webSocketDebuggerUrl'],max_size=None) as ws:
        n=[0]
        async def cmd(m,p={},sid=None):
            n[0]+=1;i=n[0];await ws.send(json.dumps({'id':i,'method':m,'params':p,**({'sessionId':sid} if sid else {})}))
            while True:
                r=json.loads(await ws.recv())
                if r.get('id')==i:
                    if 'error' in r:raise RuntimeError(m+str(r['error']))
                    return r['result']
        await cmd('Browser.grantPermissions',{'origin':f'http://localhost:{WEB}','permissions':['notifications']})
        t=(await cmd('Target.createTarget',{'url':'about:blank'}))['targetId'];s=(await cmd('Target.attachToTarget',{'targetId':t,'flatten':True}))['sessionId']
        await cmd('Page.enable',{},s);await cmd('Page.addScriptToEvaluateOnNewDocument',{'source':J},s);await cmd('Page.navigate',{'url':f'http://localhost:{WEB}/a'},s);await asyncio.sleep(4)
        ev=lambda e:cmd('Runtime.evaluate',{'expression':e,'returnByValue':True},s)
        print('권한',(await ev('Notification.permission'))['result']['value'],flush=True)
        await cmd('Target.createTarget',{'url':f'http://localhost:{WEB}/b'});await asyncio.sleep(1)
        print('창 상태',(await ev('document.visibilityState'))['result']['value'],flush=True);hid=time.time();sent=[]
        # 끝날 때까지 페이지를 건드리지 않는다(건드리면 시계가 풀릴 수 있음)
        k=0
        while time.time()-hid<MIN*60:
            if k<len(sched) and time.time()-hid>=sched[k]:
                i=int(time.time()*1000);u=k%4==3;rows.append({'id':i,'at':time.strftime('%H:%M'),'kind':'소화기','who':f'예시 / 아이{k}','text':'우선 진료 · 예시' if u else '예시','ph':[]});sent.append(i);k+=1
                if k%2:aps.append({'id':i+5,'day':'12/27','at':time.strftime('%H:%M'),'today':True,'no':'1','prev':False,'owner':'예시','ph':'0000','pet':'콩이','info':'개 · 만 6세 · 암컷 (중성화)','plan':'','cost':'1','req':'','jin':'','prep':'','chart':''})
            await asyncio.sleep(.5)
        r=json.loads((await ev('JSON.stringify([document.visibilityState,window.__n])'))['result']['value'])
    print('끝날 때 창 상태',r[0]);P=[p for p in polls if p>hid-T0+30];g=[b-a for a,b in zip(P,P[1:])]
    e=[b-a for a,b in zip(P,P[1:]) if a-(hid-T0)<300];l=[b-a for a,b in zip(P,P[1:]) if a-(hid-T0)>=360]
    f=lambda x:f'{min(x):.0f}~{max(x):.0f}초' if x else '-';print('확인 간격: 가린 지 5분 안',f(e),'· 6분 뒤부터',f(l))
    AN=[x for x in r[1] if x['h'].startswith('건강검진 안내문')];print(f'안내문 {len(aps)}건 · 알림 {len(AN)}건 · 도착 뒤(초)',[round((x['t']-a['id'])/1000) for x,a in zip(AN,aps)])
    N=[x for x in r[1] if x not in AN];print(f'문진표 {len(sent)}건 · 알림 {len(N)}건 · 화면에 뜸 {sum(x["s"] for x in N)} · 오류 {sum(x["x"] for x in N)} · 남는 알림 {sum(x["k"] for x in N)}')
    dl=[(N[i]['t']-sent[i])/1000 for i in range(min(len(N),len(sent)))];print('도착 뒤 알림까지(초)',[round(x) for x in dl],'가장 늦음',round(max(dl)) if dl else '-')
try:asyncio.run(main())
finally:
    import signal;os.killpg(ch.pid,signal.SIGTERM);shutil.rmtree(D,ignore_errors=True)
