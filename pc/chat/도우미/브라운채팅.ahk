#Requires AutoHotkey v2.0
#SingleInstance Force
; ───── 브라운동물병원 PC 간 채팅 도우미 (2026-12-31) ─────
; 채팅 카드만 보이는 작은 창(PC 앱 주소 뒤에 ?chat=1)을 다른 프로그램 위에 띄운다.
;  · F9: 채팅 부르기(답장 칸이 열림). 채팅 창이 앞에 있을 때 다시 누르면 숨김
;  · 채팅 창에서 Esc: 숨기고 쓰던 프로그램으로 돌아감 (작업 표시줄에도 안 보임)
;  · 새 메시지: 맨 위에 보이고 소리. 키보드를 2초 넘게 쉬고 있을 때만 채팅 창이 키를 가져감
;    (차트에 글을 치는 중이면 보이기만 하고, 답할 때 F9)
;  · 카드 앞쪽(대상·시간 부분)을 끌면 창이 옮겨지고, 그 자리를 기억함
;  · 채팅 창에서 Ctrl+↑ 또는 두 번 누르기 = 최근 10개 확대 보기, Esc = 다시 한 줄
;  · 투명도는 PC 앱의 '이 PC 설정'에서 고친 값을 따름
; 설정 파일: 이 스크립트 옆의 브라운채팅.ini (없으면 기본값)

InstallKeybdHook()
SetTitleMatchMode "RegEx"
DetectHiddenWindows True
CoordMode "Mouse", "Screen"

INI := A_ScriptDir "\브라운채팅.ini"
URL := IniRead(INI, "설정", "주소", "https://brown7582.github.io/checkup/pc/?chat=1")
CALL_KEY := IniRead(INI, "설정", "부르기키", "F9")
BROWSER := IniRead(INI, "설정", "브라우저", "")
IDLE_MS := Integer(IniRead(INI, "설정", "키가져가기대기ms", 2000))
W := Integer(IniRead(INI, "위치", "너비", 280))
POS_X := IniRead(INI, "위치", "x", "")
POS_Y := IniRead(INI, "위치", "y", "")
TITLE_RX := "^브라운채팅 · "
SCALE := A_ScreenDPI / 96

hwnd := 0, lastN := 0, lastH := 0, lastO := -1, shown := true, prevWin := 0, lastBeep := 0, grace := 0, opening := 0, lastXY := ""

A_IconTip := "브라운 채팅 도우미"
A_TrayMenu.Delete()
A_TrayMenu.Add("채팅 부르기 (" CALL_KEY ")", (*) => CallChat())
A_TrayMenu.Add("채팅 창 다시 열기", (*) => Reopen())
A_TrayMenu.Add()
A_TrayMenu.Add("윈도우 켤 때 자동 실행", ToggleStartup)
A_TrayMenu.Add()
A_TrayMenu.Add("끝내기", (*) => ExitApp())
A_TrayMenu.Default := "채팅 부르기 (" CALL_KEY ")"
if FileExist(A_Startup "\브라운채팅.lnk")
  A_TrayMenu.Check("윈도우 켤 때 자동 실행")

; $: 스크립트가 보내는 F9(채팅 창에 답장 칸을 여는 신호)로 이 단축키가 다시 불리지 않게
Hotkey "$" CALL_KEY, (*) => CallChat()
OnExit(CloseChat)

OpenChat()
SetTimer Watch, 150
return

CloseChat(*) {
  global hwnd
  if (hwnd && WinExist("ahk_id " hwnd))
    WinClose "ahk_id " hwnd
}

FindBrowser() {
  global BROWSER
  if (BROWSER != "" && FileExist(BROWSER))
    return BROWSER
  for p in [EnvGet("ProgramFiles") "\Google\Chrome\Application\chrome.exe"
          , EnvGet("ProgramFiles(x86)") "\Google\Chrome\Application\chrome.exe"
          , EnvGet("LocalAppData") "\Google\Chrome\Application\chrome.exe"
          , EnvGet("ProgramFiles(x86)") "\Microsoft\Edge\Application\msedge.exe"
          , EnvGet("ProgramFiles") "\Microsoft\Edge\Application\msedge.exe"]
    if FileExist(p)
      return p
  return ""
}

OpenChat() {
  global hwnd, opening
  hwnd := WinExist(TITLE_RX)
  if hwnd {
    Frameless(hwnd)
    return
  }
  b := FindBrowser()
  if (b = "") {
    MsgBox "크롬이나 엣지를 찾지 못했습니다.`n브라운채팅.ini 파일의 [설정] 아래에 브라우저=실행 파일 경로를 넣어 주세요.", "브라운 채팅 도우미"
    ExitApp
  }
  opening := A_TickCount
  pos := (POS_X != "" && POS_Y != "") ? " --window-position=" POS_X "," POS_Y : ""
  Run '"' b '" --app="' URL '" --window-size=' W ',40' pos
  if !WinWait(TITLE_RX, , 30) {
    TrayTip "채팅 창이 열리지 않았습니다. 트레이 메뉴의 '채팅 창 다시 열기'를 눌러 주세요.", "브라운 채팅 도우미"
    return
  }
  hwnd := WinExist(TITLE_RX)
  Frameless(hwnd)
  if (POS_X != "" && POS_Y != "")
    WinMove Integer(POS_X), Integer(POS_Y), , , "ahk_id " hwnd
}

; 창 제목줄과 테두리를 없애고, 늘 위에, 작업 표시줄에서 뺀다
Frameless(h) {
  try {
    WinSetStyle "-0xC40000", "ahk_id " h
    WinSetExStyle "+0x80", "ahk_id " h
    WinSetAlwaysOnTop 1, "ahk_id " h
    WinGetPos , , , &wh, "ahk_id " h
    WinMove , , Round(W * SCALE), wh, "ahk_id " h
  }
}

Reopen() {
  global hwnd, lastH, lastO
  if (hwnd && WinExist("ahk_id " hwnd))
    WinClose "ahk_id " hwnd
  hwnd := 0, lastH := 0, lastO := -1
  Sleep 500
  OpenChat()
}

; 채팅 창 제목에 실린 신호를 읽는다: n=안 읽은 수, v=보이기(Esc면 0), h=카드 높이, o=투명도
Watch() {
  global
  if (!hwnd || !WinExist("ahk_id " hwnd)) {
    hwnd := WinExist(TITLE_RX)
    if !hwnd {
      if (A_TickCount - opening > 40000)
        OpenChat()
      return
    }
    Frameless(hwnd)
  }
  t := WinGetTitle("ahk_id " hwnd)
  if !RegExMatch(t, "n(\d+) v(\d) h(\d+) o(\d+)", &m)
    return
  n := Integer(m[1]), v := Integer(m[2]), h := Integer(m[3]), o := Integer(m[4])
  if (h != lastH && h > 10) {   ; 카드 높이에 맞춘다. 확대 보기는 위로 커지게(아래 끝 고정)
    WinGetPos , &wy, , &wh, "ahk_id " hwnd
    WinGetClientPos , , , &ch, "ahk_id " hwnd
    nh := wh - ch + h
    WinMove , wy + wh - nh, , nh, "ahk_id " hwnd
    lastH := h
  }
  if (o != lastO) {
    WinSetTransparent(o >= 100 ? "Off" : Round(o * 2.55), "ahk_id " hwnd)
    lastO := o
  }
  if (n > lastN) {
    ShowChat(A_TimeIdleKeyboard >= IDLE_MS)
    Ding()
  } else if (n > 0 && !WinActive("ahk_id " hwnd) && A_TickCount - lastBeep > 20000) {
    Ding()
  }
  lastN := n
  if (v = 0 && shown && A_TickCount > grace)
    HideChat()
  SavePos()
}

ShowChat(activate) {
  global
  if !WinActive("ahk_id " hwnd) {
    a := WinExist("A")
    if (a && a != hwnd)
      prevWin := a
  }
  DllCall("ShowWindow", "Ptr", hwnd, "Int", 4)   ; 보이기만, 키는 그대로
  WinSetAlwaysOnTop 1, "ahk_id " hwnd
  shown := true, grace := A_TickCount + 1200
  if activate
    WinActivate "ahk_id " hwnd
}

HideChat() {
  global
  WinHide "ahk_id " hwnd
  shown := false
  if (prevWin && WinExist("ahk_id " prevWin))
    WinActivate "ahk_id " prevWin
  prevWin := 0
}

CallChat() {
  global
  if !hwnd
    return
  if (shown && WinActive("ahk_id " hwnd)) {
    HideChat()
    return
  }
  ShowChat(true)
  Sleep 150
  Send "{F9}"    ; 채팅 창이 F9를 받으면 답장 칸을 연다
}

Ding() {
  global lastBeep
  lastBeep := A_TickCount
  f := A_WinDir "\Media\Windows Notify Messaging.wav"
  try SoundPlay(FileExist(f) ? f : "*48")
}

; 카드 앞쪽(대상·시간 부분)을 끌어서 창을 옮긴다
#HotIf OverChatTop()
~LButton:: {
  global
  MouseGetPos &sx, &sy
  WinGetPos &wx, &wy, , , "ahk_id " hwnd
  while GetKeyState("LButton", "P") {
    MouseGetPos &x, &y
    if (Abs(x - sx) + Abs(y - sy) > 3)
      WinMove wx + x - sx, wy + y - sy, , , "ahk_id " hwnd
    Sleep 10
  }
}
#HotIf

OverChatTop() {
  global hwnd
  if (!hwnd || !shown)
    return false
  MouseGetPos &x, &y, &w
  if (w != hwnd)
    return false
  WinGetPos &wx, , , , "ahk_id " hwnd
  return (x - wx) < 110 * SCALE
}

SavePos() {
  global
  if (!shown || GetKeyState("LButton", "P"))
    return
  WinGetPos &x, &y, , , "ahk_id " hwnd
  xy := x "," y
  if (xy = lastXY)
    return
  if (lastXY != "") {
    IniWrite x, INI, "위치", "x"
    IniWrite y, INI, "위치", "y"
  }
  lastXY := xy
}

ToggleStartup(*) {
  lnk := A_Startup "\브라운채팅.lnk"
  if FileExist(lnk) {
    FileDelete lnk
    A_TrayMenu.Uncheck("윈도우 켤 때 자동 실행")
  } else {
    FileCreateShortcut A_ScriptFullPath, lnk, A_ScriptDir
    A_TrayMenu.Check("윈도우 켤 때 자동 실행")
  }
}
