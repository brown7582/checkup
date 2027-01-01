"""미리보기 파일을 열어 눌러 보고 화면을 저장한다. python3 test_shot.py [저장 폴더]"""
import sys,os
from playwright.sync_api import sync_playwright
H=os.path.dirname(os.path.abspath(__file__));O=sys.argv[1] if len(sys.argv)>1 else '/tmp/shot';os.makedirs(O,exist_ok=True)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--host-resolver-rules=MAP * 127.0.0.1'])
    pg=b.new_page(viewport=dict(width=1440,height=900));er=[];pg.on('pageerror',lambda e:er.append(str(e)));pg.on('console',lambda m:er.append(m.text) if m.type=='error' else None)
    pg.goto('file://'+H+'/out/미리보기.html');pg.wait_for_selector('#ckform:not([hidden])',timeout=20000)
    s=lambda n:pg.screenshot(path=f'{O}/{n}.png');s('0_처음')
    pg.fill('#ckbr','');pg.click('#ckbr');pg.keyboard.type('말티즈 9살');s('1_찾는중');pg.keyboard.press('Enter');pg.wait_for_selector('.ckp');pg.wait_for_timeout(200);s('2_말티즈9')
    pg.click('.cp[data-x=us]');pg.wait_for_selector('.ckp.s');s('3_초음파더함');print(pg.inner_text('#ckout'))
    pg.click('#ckout details[data-d=d] summary');pg.click('#ckdz');pg.keyboard.type('쿠싱');s('4_병찾기');pg.keyboard.press('Enter');pg.wait_for_timeout(300);s('5_쿠싱');print('----');print(pg.inner_text('#ckout'))
    pg.click('#ckout details[data-d=x] summary');pg.wait_for_timeout(100);pg.screenshot(path=f'{O}/6_따로물은검사.png',full_page=True)
    pg.click('.sick');s('7_아픈곳');pg.click('.sick')
    pg.evaluate("localStorage.setItem('chat_loc',localStorage.chat_loc==='진료실1'?'접수실':'진료실1');room();ckPaint();paint()");pg.wait_for_timeout(200);pg.screenshot(path=f'{O}/8_진료실.png',full_page=True)
    pg.click('#ckclr');pg.keyboard.type('코숏 8개월');pg.keyboard.press('Enter');pg.wait_for_timeout(100);s('9_8개월');pg.click('[data-s="since:old"]');pg.wait_for_timeout(200);print('----');print(pg.inner_text('#ckout'))
    pg.click('#ckclr');pg.keyboard.type('믹스 5');pg.keyboard.press('Enter');pg.wait_for_timeout(200);pg.click('[data-s="wt:l"]');pg.wait_for_timeout(200);print('----');print(pg.inner_text('#ckout'))
    pg.set_viewport_size(dict(width=1000,height=800));pg.evaluate("localStorage.setItem('chat_loc',localStorage.chat_loc==='진료실1'?'접수실':'진료실1');room();ckPaint();paint()");pg.wait_for_timeout(100);s('10_좁은창')
    print('오류',er);b.close()
