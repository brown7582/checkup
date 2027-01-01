"""PC 앱의 원본은 ../index.html 하나다(올릴 때는 pc 폴더의 index.html·아이콘·sw.js·manifest를 그대로 복사).
python3 build.py demo   → out/미리보기.html (가짜 접수 자료 + 계산 부분 내장. 깃허브에 올리지 않는다)
python3 build.py check  → out/점검.html (대조 도구용. 원본 앱으로 만들며 밖으로 내보내지 않는다)"""
import os,sys,gzip,base64
H=os.path.dirname(os.path.abspath(__file__));P=os.path.dirname(H);O=H+'/out';r=lambda p:open(p,encoding='utf-8').read()
s=r(P+'/index.html');chk='check' in sys.argv[1:]
def rep(a,b,n=1):
    global s;assert s.count(a)==n,(s.count(a),a);s=s.replace(a,b)
plain=r(P+'/../checkup/index.html' if chk else '/home/claude/gate/plain/index.html')
assert chk or ('그린벳케어' not in plain and 'Wellness Screen' not in plain)
b=base64.b64encode(gzip.compress(plain.encode(),9,mtime=0)).decode()
mock='''window.__CKDEMO="%s";
(()=>{const t=new Date(),d=t.getMonth()+1+"/"+t.getDate(),I=t.getTime();const A={pin:{ok:true},list:{ok:true,rows:[{at:d+" 10:12",kind:"상세",left:14,dev:1},{at:d+" 09:40",kind:"간단",left:14,dev:0}]},
today:{ok:true,rows:[["10:21","소화기","콩이","강아지","6y SF","우선 확인 · 구토가 이어짐"],["10:15","피부","보리","고양이","3y CM"],["10:02","귀","초코","강아지","11y M"],["09:58","관절·보행","두부","강아지","13y 6mo SF"],["09:50","건강검진","나비","고양이","9y SF"],["09:44","피부","호두","강아지","2y F"],["09:41","비뇨기","망고","고양이","4y CM","우선 진료 · 소변을 보지 못함"],["09:36","피부","감자","강아지","8mo M"]].map((r,i)=>({id:I-i-1,at:r[0],kind:r[1],who:r[3]+"/"+r[2]+"/"+r[4].replace(/(\\d+)y.*/,"$1살").replace(/(\\d+)mo.*/,"$1개월"),text:"["+r[1]+" 문진표] "+r[2]+" "+r[4]+" · "+d+" "+r[0]+(r[5]?"\\n"+r[5]:"")+"\\n\\n예시 자료입니다\\n\\n보호자 요약 확인 후 제출\\n\\n[추가 문진] ",ph:[]}))},
done:{ok:true},apps:{ok:true,rows:[["콩이","강아지 · 만 9세 · 말티즈 · 암컷 (중성화)"],["보리","고양이 · 만 3세 · 코리안 숏헤어 · 수컷 (중성화)"],["초코","강아지 · 만 11세 · 푸들 (토이·미니어처) · 수컷"],["두부","강아지 · 만 13세 · 시츄 · 암컷 (중성화)"],["나비","고양이 · 만 9세 · 페르시안 · 암컷 (중성화)"],["호두","강아지 · 8개월 · 비숑 프리제 · 암컷"],["망고","고양이 · 만 4세 · 샴 · 수컷 (중성화)"]].map((n,i)=>({id:I-100-i,day:d,at:"09:"+(40-i),today:i<2,no:"예시",prev:false,owner:"예시",ph:"000"+i,pet:n[0],info:n[1].replace("강아지","개"),plan:"건강검진",cost:"313000",req:"",jin:"",prep:"",chart:""}))},new:{ok:true,kind:"상세",url:"https://예시-링크",until:"1월 10일"}};
window.fetch=u=>{const a=/[?&]act=(\\w+)/.exec(String(u));return Promise.resolve(new Response(JSON.stringify(A[a?a[1]:""]||{ok:false}),{headers:{"content-type":"application/json"}}))}})();
'''%b
rep('<script>\nconst CK=','<script>\n'+mock+'const CK=')
rep('let PIN=LS.g("desk_pin")||""','let PIN="demo"')
rep('if("serviceWorker" in navigator)navigator.serviceWorker.register("sw.js").catch(()=>{});','')
rep('<link rel="manifest" href="manifest.webmanifest">\n<link rel="icon" href="icon-192.png">\n','')
rep('addEventListener("beforeunload",e=>{if(!$("app").hidden){e.preventDefault();e.returnValue=""}});','')
rep('</b><span id="st">','</b><span style="background:#ffffff2b;border-radius:6px;padding:3px 8px;font-size:12.5px;font-weight:700">미리보기 · 접수 자료는 예시</span><span id="st">')
os.makedirs(O,exist_ok=True);open(O+('/점검.html' if chk else '/미리보기.html'),'w',encoding='utf-8').write(s);print('점검' if chk else '미리보기',len(s))
