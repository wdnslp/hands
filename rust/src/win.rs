//! Windows and processes: finding windows, the allow list, starting a program, putting the layer in.
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use windows_sys::Win32::Foundation::*;
use windows_sys::Win32::Graphics::Dwm::DwmGetWindowAttribute;
use windows_sys::Win32::Graphics::Gdi::*;
use windows_sys::Win32::System::Diagnostics::Debug::WriteProcessMemory;
use windows_sys::Win32::System::LibraryLoader::*;
use windows_sys::Win32::System::Memory::*;
use windows_sys::Win32::System::Pipes::WaitNamedPipeW;
use windows_sys::Win32::System::Threading::*;
use windows_sys::Win32::UI::HiDpi::*;
use windows_sys::Win32::UI::WindowsAndMessaging::*;

pub type Wnd = isize; // a window handle that may travel between threads

#[derive(Clone, Copy, PartialEq, Default, Debug)]
pub struct Rect {
    pub l: i32,
    pub t: i32,
    pub r: i32,
    pub b: i32,
}
impl Rect {
    pub fn w(&self) -> i32 {
        self.r - self.l
    }
    pub fn h(&self) -> i32 {
        self.b - self.t
    }
}

pub fn init() {
    unsafe { SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2) };
}
pub fn wide(s: &str) -> Vec<u16> {
    s.encode_utf16().chain([0]).collect()
}
pub fn hwnd(w: Wnd) -> HWND {
    w as HWND
}
pub fn pid_of(w: Wnd) -> u32 {
    let mut p = 0;
    unsafe { GetWindowThreadProcessId(hwnd(w), &mut p) };
    p
}
pub fn rect(w: Wnd) -> Rect {
    let mut r = RECT::default();
    unsafe { GetWindowRect(hwnd(w), &mut r) };
    Rect { l: r.left, t: r.top, r: r.right, b: r.bottom }
}
/// Does this window count in its own, unscaled pixels? Older programs (Altium) do on a screen with another scale.
fn old_style(w: Wnd) -> Option<DPI_AWARENESS_CONTEXT> {
    let c = unsafe { GetWindowDpiAwarenessContext(hwnd(w)) };
    (!c.is_null() && unsafe { GetAwarenessFromDpiAwarenessContext(c) } != DPI_AWARENESS_PER_MONITOR_AWARE).then_some(c)
}
/// A point of the real screen as the program of this window counts it.
pub fn into_program(w: Wnd, p: (i32, i32)) -> (i32, i32) {
    let Some(c) = old_style(w) else { return p };
    unsafe {
        let m = MonitorFromPoint(POINT { x: p.0, y: p.1 }, MONITOR_DEFAULTTONEAREST);
        let info = || {
            let mut i = MONITORINFO { cbSize: size_of::<MONITORINFO>() as u32, ..Default::default() };
            GetMonitorInfoW(m, &mut i);
            i.rcMonitor
        };
        let real = info();
        let before = SetThreadDpiAwarenessContext(c);
        let own = info();
        SetThreadDpiAwarenessContext(before);
        let map = |v: i32, a: i32, b: i32, c: i32, d: i32| if b > a { c + ((v - a) as f64 * (d - c) as f64 / (b - a) as f64).floor() as i32 } else { v };
        (map(p.0, real.left, real.right, own.left, own.right), map(p.1, real.top, real.bottom, own.top, own.bottom))
    }
}
/// The same the other way round.
pub fn out_of_program(w: Wnd, p: (i32, i32)) -> (i32, i32) {
    if old_style(w).is_none() {
        return p;
    }
    // the screens are few and the map is straight: look for the real point that leads to p
    for s in screens() {
        let (a, b) = (into_program(w, (s.all.l, s.all.t)), into_program(w, (s.all.r - 1, s.all.b - 1)));
        if p.0 >= a.0 && p.0 <= b.0 && p.1 >= a.1 && p.1 <= b.1 {
            let map = |v: i32, a: i32, b: i32, c: i32, d: i32| c + ((v - a) as f64 * (d - c) as f64 / (b - a).max(1) as f64).round() as i32;
            return (map(p.0, a.0, b.0, s.all.l, s.all.r - 1), map(p.1, a.1, b.1, s.all.t, s.all.b - 1));
        }
    }
    p
}

/// A screen with the number the Windows settings show.
pub struct Screen {
    pub number: usize,
    pub id: isize,
    pub all: Rect,
    pub work: Rect,
    pub main: bool,
}
pub fn screens() -> Vec<Screen> {
    unsafe extern "system" fn f(m: HMONITOR, _: HDC, _: *mut RECT, l: LPARAM) -> i32 {
        let mut i = MONITORINFOEXW::default();
        i.monitorInfo.cbSize = size_of::<MONITORINFOEXW>() as u32;
        GetMonitorInfoW(m, &mut i as *mut _ as _);
        let r = |r: RECT| Rect { l: r.left, t: r.top, r: r.right, b: r.bottom };
        let n: String = String::from_utf16_lossy(&i.szDevice).chars().filter(char::is_ascii_digit).collect();
        (*(l as *mut Vec<Screen>)).push(Screen { number: n.parse().unwrap_or(99), id: m as isize, all: r(i.monitorInfo.rcMonitor), work: r(i.monitorInfo.rcWork), main: i.monitorInfo.dwFlags & 1 != 0 });
        1
    }
    let mut v: Vec<Screen> = Vec::new();
    unsafe { EnumDisplayMonitors(std::ptr::null_mut(), std::ptr::null(), Some(f), &mut v as *mut _ as LPARAM) };
    v.sort_by_key(|s| s.number);
    v.iter_mut().enumerate().for_each(|(i, s)| s.number = i + 1);
    v
}
/// Puts a window on a screen, as big as it was if it fits, without activating it.
pub fn place(w: Wnd, s: &Screen) {
    unsafe {
        let full = IsZoomed(hwnd(w)) != 0;
        if full {
            ShowWindow(hwnd(w), SW_SHOWNOACTIVATE);
        }
        let a = s.work;
        for _ in 0..2 {
            let r = rect(w);
            let (cw, ch) = if full { (a.w(), a.h()) } else { (r.w().min(a.w()), r.h().min(a.h())) };
            SetWindowPos(hwnd(w), std::ptr::null_mut(), a.l + (a.w() - cw) / 2, a.t + (a.h() - ch) / 2, cw, ch, SWP_NOZORDER | SWP_NOACTIVATE);
            std::thread::sleep(std::time::Duration::from_millis(150));
        }
    }
}
/// Width and height in which the window draws itself.
pub fn drawn_size(w: Wnd) -> (i32, i32) {
    let Some(c) = old_style(w) else { let r = rect(w); return (r.w(), r.h()) };
    unsafe {
        let before = SetThreadDpiAwarenessContext(c);
        let r = rect(w);
        SetThreadDpiAwarenessContext(before);
        (r.w(), r.h())
    }
}
/// A dialog that opened on another screen (over the human's game, say) comes to the screen of its own program.
pub fn bring(w: Wnd, home: Wnd) {
    unsafe {
        let mut i = MONITORINFO { cbSize: size_of::<MONITORINFO>() as u32, ..Default::default() };
        GetMonitorInfoW(screen_of(home) as HMONITOR, &mut i);
        let (a, h) = (i.rcWork, rect(home));
        for _ in 0..2 {
            // twice: on a screen with another scale its size changes on arrival
            let r = rect(w);
            let x = ((h.l + h.r - r.w()) / 2).min(a.right - r.w()).max(a.left);
            let y = ((h.t + h.b - r.h()) / 2).min(a.bottom - r.h()).max(a.top);
            SetWindowPos(hwnd(w), std::ptr::null_mut(), x, y, 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_NOOWNERZORDER);
        }
    }
}
pub fn screen_of(w: Wnd) -> isize {
    unsafe { MonitorFromWindow(hwnd(w), MONITOR_DEFAULTTONEAREST) as isize }
}
/// The window without the invisible frame Windows keeps around it.
pub fn solid(w: Wnd) -> Rect {
    let (e, mut r) = (rect(w), RECT::default());
    if unsafe { DwmGetWindowAttribute(hwnd(w), 9, &mut r as *mut _ as _, 16) } != 0 {
        return e;
    }
    let q = Rect { l: e.l.max(r.left), t: e.t.max(r.top), r: e.r.min(r.right), b: e.b.min(r.bottom) };
    if q.w() > 0 && q.h() > 0 { q } else { e }
}
pub fn title(w: Wnd) -> String {
    let mut b = [0u16; 300];
    let n = unsafe { InternalGetWindowText(hwnd(w), b.as_mut_ptr(), 300) };
    String::from_utf16_lossy(&b[..n.max(0) as usize])
}
pub fn class(w: Wnd) -> String {
    let mut b = [0u16; 256];
    let n = unsafe { GetClassNameW(hwnd(w), b.as_mut_ptr(), 256) };
    String::from_utf16_lossy(&b[..n.max(0) as usize])
}
/// The place on the screen where typed text goes, if this is an ordinary Windows text field; others do not tell it to a stranger.
pub fn caret(w: Wnd) -> Option<(i32, i32)> {
    const EM_GETSEL: u32 = 0xB0;
    const EM_POSFROMCHAR: u32 = 0xD6;
    let h = hwnd(w);
    let mut b = [0u16; 16];
    let n = unsafe { RealGetWindowClassW(h, b.as_mut_ptr(), 16) } as usize;
    if w == 0 || !String::from_utf16_lossy(&b[..n.min(16)]).eq_ignore_ascii_case("edit") {
        return None;
    }
    let ask = |m: u32, a: usize| {
        let mut r = 0usize;
        (unsafe { SendMessageTimeoutW(h, m, a, 0, SMTO_ABORTIFHUNG, 30, &mut r) } != 0 && r as u32 != u32::MAX).then_some(r as u32)
    };
    let place = |i: usize| ask(EM_POSFROMCHAR, i).map(|r| (r as i16 as i32, (r >> 16) as i16 as i32));
    let end = (ask(EM_GETSEL, 0)? >> 16) as usize;
    let mut c = RECT::default();
    unsafe { GetClientRect(h, &mut c) };
    // behind the last letter there is nothing to ask about: its own place and about its width
    let at = place(end).or_else(|| {
        let a = place(end.checked_sub(1)?)?;
        let wide = end.checked_sub(2).and_then(place).filter(|b| b.1 == a.1).map_or(7, |b| (a.0 - b.0).clamp(3, 20));
        Some((a.0 + wide, a.1))
    }).unwrap_or((2, 1));
    // an old program counts in its own pixels
    let k = rect(w).w().max(1) as f64 / drawn_size(w).0.max(1) as f64;
    let one_line = unsafe { GetWindowLongW(h, GWL_STYLE) } & 4 == 0;
    let y = if one_line { c.bottom / 2 } else { ((at.1 + 8) as f64 * k) as i32 };
    let mut o = POINT { x: ((at.0 as f64 * k) as i32).clamp(0, (c.right - 1).max(0)), y: y.clamp(0, (c.bottom - 1).max(0)) };
    unsafe { ClientToScreen(h, &mut o) };
    Some((o.x, o.y))
}
/// All visible top-level windows, the topmost first.
pub fn all_top() -> Vec<Wnd> {
    unsafe extern "system" fn f(h: HWND, l: LPARAM) -> i32 {
        if IsWindowVisible(h) != 0 {
            (*(l as *mut Vec<Wnd>)).push(h as Wnd);
        }
        1
    }
    let mut v: Vec<Wnd> = Vec::new();
    unsafe { EnumWindows(Some(f), &mut v as *mut _ as LPARAM) };
    v
}
pub fn windows(pid: u32) -> Vec<Wnd> {
    all_top().into_iter().filter(|w| pid_of(*w) == pid).collect()
}
/// One word to the layer inside a program, without a hand.
pub fn tell(pid: u32, what: &str) -> Option<String> {
    use std::io::{Read, Write};
    for _ in 0..40 {
        if let Ok(mut f) = std::fs::File::options().read(true).write(true).open(pipe_name(pid)) {
            let mut b = [0u8; 256];
            f.write_all(what.as_bytes()).ok()?;
            let n = f.read(&mut b).ok()?;
            return Some(String::from_utf8_lossy(&b[..n]).into_owned());
        }
        if !has_layer(pid) {
            return None;
        }
        std::thread::sleep(std::time::Duration::from_millis(10));
    }
    None
}
/// Out of sight by the layer: works, but is not on the screen until the human picks it in the taskbar.
pub fn hidden(w: Wnd) -> bool {
    let mut v = 0u32;
    unsafe { windows_sys::Win32::Graphics::Dwm::DwmGetWindowAttribute(hwnd(w), 14, &mut v as *mut _ as _, 4) == 0 && v & 1 != 0 }
}
/// The human minimized the program: a minimized window can neither be drawn nor clicked, so it opens out of his sight, below all of his windows.
pub fn wake(w: Wnd) {
    if !iconic(w) {
        return;
    }
    tell(pid_of(w), "hide 1");
    unsafe {
        ShowWindow(hwnd(w), SW_SHOWNOACTIVATE);
        SetWindowPos(hwnd(w), HWND_BOTTOM, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE);
    }
    std::thread::sleep(std::time::Duration::from_millis(250));
}
/// The window everything belongs to: a dialog has an owner, which may have one too.
pub fn root_owner(w: Wnd) -> Wnd {
    let mut r = unsafe { GetAncestor(hwnd(w), GA_ROOT) };
    for _ in 0..20 {
        let o = unsafe { GetWindow(r, GW_OWNER) };
        if o.is_null() {
            break;
        }
        r = unsafe { GetAncestor(o, GA_ROOT) };
    }
    r as Wnd
}
/// Another main window of the same program, with its own work in it: one of four windows of a Chrome, say.
pub fn sibling(w: Wnd, home: Wnd) -> bool {
    let (r, m) = (root_owner(w), root_owner(home));
    r != m && r != 0 && class(r) == class(m) && !title(r).is_empty()
}
/// A dialog of this window that another process shows: Chrome lets a helper ask for files.
pub fn guest(top: Wnd) -> Option<Wnd> {
    let pid = pid_of(top);
    all_top().into_iter().find(|w| *w != top && pid_of(*w) != pid && root_owner(*w) == root_owner(top) && !iconic(*w) && !title(*w).is_empty() && rect(*w).w() > 150 && rect(*w).h() > 80)
}
/// Below everything else, not activated.
pub fn sink(w: Wnd) {
    unsafe { SetWindowPos(hwnd(w), HWND_BOTTOM, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE) };
}
/// The visible windows directly inside of this one.
pub fn children(w: Wnd) -> Vec<Wnd> {
    let mut v = vec![];
    let mut c = unsafe { GetWindow(hwnd(w), GW_CHILD) };
    while !c.is_null() && v.len() < 200 {
        if unsafe { IsWindowVisible(c) } != 0 {
            v.push(c as Wnd);
        }
        c = unsafe { GetWindow(c, GW_HWNDNEXT) };
    }
    v
}
pub fn shift(w: Wnd, x: i32, y: i32) {
    unsafe { SetWindowPos(hwnd(w), std::ptr::null_mut(), x, y, 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE) };
}
pub fn iconic(w: Wnd) -> bool {
    unsafe { IsIconic(hwnd(w)) != 0 }
}
/// The biggest titled window of a program that nobody owns.
pub fn main_of(pid: u32) -> Wnd {
    let (mut best, mut area) = (0, -1i64);
    for w in windows(pid) {
        let r = rect(w);
        if title(w).is_empty() || !unsafe { GetWindow(hwnd(w), GW_OWNER) }.is_null() || !(r.w() > 150 && r.h() > 100 || iconic(w)) {
            continue;
        }
        let a = r.w() as i64 * r.h() as i64;
        if a > area {
            (best, area) = (w, a);
        }
    }
    best
}
pub fn foreground() -> Wnd {
    unsafe { GetForegroundWindow() as Wnd }
}
/// The process that owns the taskbar and the desktop. Never touched.
pub fn shell() -> u32 {
    let w = unsafe { FindWindowW(wide("Shell_TrayWnd").as_ptr(), std::ptr::null()) } as Wnd;
    if w == 0 { 0 } else { pid_of(w) }
}

// ---------------------------------------------------------------- the allow list

pub fn home() -> PathBuf {
    std::env::current_exe().ok().and_then(|p| p.parent().map(Path::to_path_buf)).unwrap_or_default()
}
fn norm(p: &str) -> String {
    p.trim().replace('/', "\\").to_lowercase()
}
/// programs.txt next to the exe: name = full path. Read anew each time, so the owner's edits count at once.
pub fn allowed() -> Result<BTreeMap<String, String>, String> {
    let t = std::fs::read_to_string(home().join("programs.txt")).map_err(|_| "programs.txt is not next to hands.exe")?;
    Ok(t.trim_start_matches('\u{feff}').lines().map(str::trim).filter(|l| !l.is_empty() && !l.starts_with('#'))
        .filter_map(|l| l.split_once('=')).map(|(a, b)| (a.trim().to_lowercase(), norm(b))).collect::<BTreeMap<_, _>>()).map(|mut l| {
        // with everything open, the usual browsers have names of their own accord
        for (n, p) in [("chrome", r"c:\program files\google\chrome\application\chrome.exe"), ("edge", r"c:\program files (x86)\microsoft\edge\application\msedge.exe")] {
            if l.contains_key("*") && !l.contains_key(n) && Path::new(p).is_file() {
                l.insert(n.into(), p.into());
            }
        }
        l
    })
}
/// Claude's own programs stay closed whatever the list says: an agent must not press "Allow" for itself.
fn claude(exe: &str) -> bool {
    exe.rsplit('\\').next() == Some("claude.exe")
}
/// The owner's word on this program. "* = *" in programs.txt opens all of them; "! name = path" closes one again.
pub fn permitted(al: &BTreeMap<String, String>, exe: &str) -> bool {
    let closed = al.iter().any(|(n, p)| n.starts_with('!') && p == exe);
    !exe.is_empty() && !claude(exe) && !closed && (al.contains_key("*") || al.iter().any(|(n, p)| !n.starts_with('!') && p == exe))
}
pub fn exe(pid: u32) -> String {
    unsafe {
        let h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid);
        if h.is_null() {
            return String::new();
        }
        let (mut b, mut n) = ([0u16; 1024], 1024u32);
        let ok = QueryFullProcessImageNameW(h, 0, b.as_mut_ptr(), &mut n);
        CloseHandle(h);
        if ok == 0 { String::new() } else { norm(&String::from_utf16_lossy(&b[..n as usize])) }
    }
}

pub fn pipe_name(pid: u32) -> String {
    format!(r"\\.\pipe\hands-{pid}")
}
fn has_layer(pid: u32) -> bool {
    unsafe { WaitNamedPipeW(wide(&pipe_name(pid)).as_ptr(), 1) != 0 || GetLastError() != ERROR_FILE_NOT_FOUND }
}
/// Checks the program against the rules and puts hands64.dll in if it is not there yet.
pub fn layer(pid: u32) -> Result<(), String> {
    let e = exe(pid);
    if !permitted(&allowed()?, &e) {
        return Err("this program is closed: Claude's own programs always, others by programs.txt, which only the owner changes".into());
    }
    if pid == shell() {
        return Err("this Explorer process is the Windows shell itself (taskbar, desktop); open a separate one with open_program(\"explorer\", folder)".into());
    }
    if has_layer(pid) {
        return Ok(());
    }
    let dll = home().join("layer").join("hands64.dll");
    if !dll.is_file() {
        return Err("layer\\hands64.dll is not next to hands.exe".into());
    }
    unsafe {
        let h = OpenProcess(PROCESS_CREATE_THREAD | PROCESS_QUERY_INFORMATION | PROCESS_VM_OPERATION | PROCESS_VM_READ | PROCESS_VM_WRITE, 0, pid);
        if h.is_null() {
            return Err("Windows does not let the layer in: the program runs as administrator or is protected".into());
        }
        let mut wow = 0;
        IsWow64Process(h, &mut wow);
        if wow != 0 {
            CloseHandle(h);
            return Err("32-bit programs are not supported yet".into());
        }
        let s = wide(&dll.to_string_lossy());
        let n = s.len() * 2;
        let m = VirtualAllocEx(h, std::ptr::null(), n, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
        let load = GetProcAddress(GetModuleHandleW(wide("kernel32.dll").as_ptr()), c"LoadLibraryW".as_ptr() as _);
        let mut t = std::ptr::null_mut();
        if !m.is_null() && WriteProcessMemory(h, m, s.as_ptr() as _, n, std::ptr::null_mut()) != 0 {
            t = CreateRemoteThread(h, std::ptr::null(), 0, std::mem::transmute(load), m, 0, std::ptr::null_mut());
        }
        if !t.is_null() {
            WaitForSingleObject(t, 15000);
            CloseHandle(t);
        }
        CloseHandle(h);
        if t.is_null() { Err("Windows did not let the layer in".into()) } else { Ok(()) }
    }
}

// ---------------------------------------------------------------- starting a program

pub struct Process {
    h: HANDLE,
    pub pid: u32,
}
impl Process {
    pub fn alive(&self) -> bool {
        unsafe { WaitForSingleObject(self.h, 0) == WAIT_TIMEOUT }
    }
}
impl Drop for Process {
    fn drop(&mut self) {
        unsafe { CloseHandle(self.h) };
    }
}
/// A console program must not write into the pipe this server talks to Claude through, so it gets empty standard handles.
/// Starts exe with a ready command line, shown without taking the human's active window. No handle of ours is inherited.
/// early: the layer goes in before the program has done anything, so that not one of its windows is ever seen.
pub fn start(exe: &str, args: &str, quiet: bool, unseen: bool, early: bool) -> Result<Process, String> {
    let mut cmd = wide(&format!("\"{exe}\" {args}"));
    let dir = Path::new(exe).parent().map(|p| p.to_string_lossy().to_string()).unwrap_or_default();
    let mut env: Vec<u16> = Vec::new();
    if quiet {
        use std::os::windows::ffi::OsStrExt;
        for (k, v) in std::env::vars_os().filter(|(k, _)| k != "HANDS_QUIET") {
            env.extend(k.encode_wide().chain([b'=' as u16]).chain(v.encode_wide()).chain([0]));
        }
        env.extend(wide("HANDS_QUIET=1"));
        if early {
            env.extend(wide("HANDS_HIDE=1"));
        }
        env.push(0);
    }
    unsafe {
        let si = STARTUPINFOW { cb: size_of::<STARTUPINFOW>() as u32, dwFlags: STARTF_USESHOWWINDOW | STARTF_USESTDHANDLES, wShowWindow: if unseen { SW_SHOWMINNOACTIVE } else { SW_SHOWNOACTIVATE } as u16, ..Default::default() };
        let mut pi = PROCESS_INFORMATION::default();
        let envp = if quiet { env.as_ptr() as _ } else { std::ptr::null() };
        if CreateProcessW(wide(exe).as_ptr(), cmd.as_mut_ptr(), std::ptr::null(), std::ptr::null(), 0, CREATE_UNICODE_ENVIRONMENT | if early { CREATE_SUSPENDED } else { 0 }, envp, wide(&dir).as_ptr(), &si, &mut pi) == 0 {
            return Err(format!("Windows could not start {exe} (error {})", GetLastError()));
        }
        if early {
            let _ = layer(pi.dwProcessId); // if it does not work now, the usual way follows
            ResumeThread(pi.hThread);
        }
        CloseHandle(pi.hThread);
        Ok(Process { h: pi.hProcess, pid: pi.dwProcessId })
    }
}
/// The agent's number: the first free of the mutexes shared with the Python version. The handle lives as long as the server.
/// The number and the handle that keeps it.
pub fn take_slot() -> Result<(u32, isize), String> {
    for i in 1..=32 {
        unsafe {
            let m = CreateMutexW(std::ptr::null(), 0, wide(&format!("Local\\HandsAgent{i}")).as_ptr());
            let taken = GetLastError() == ERROR_ALREADY_EXISTS;
            if !m.is_null() && !taken {
                return Ok((i, m as isize));
            }
            if !m.is_null() {
                CloseHandle(m);
            }
        }
    }
    Err("32 agents are working already".into())
}

pub fn free_slot(h: isize) {
    unsafe { CloseHandle(h as HANDLE) };
}

/// Browsers get a profile of their own for every agent: not the human's tabs and sign-ins, and a process of their own, so nothing is passed on to his browser.
pub fn browser(exe: &str) -> bool {
    ["chrome.exe", "msedge.exe", "brave.exe", "vivaldi.exe"].iter().any(|b| exe.to_lowercase().ends_with(&format!("\\{b}")))
}
/// The file that a running browser holds in its profile, and the arguments.
pub fn browser_args(exe: &str) -> Result<(PathBuf, String), String> {
    let kind = Path::new(exe).file_stem().map(|s| s.to_string_lossy().to_lowercase()).unwrap_or_default();
    for i in 1..=32 {
        let dir = home().join("browser").join(format!("{kind}{i}"));
        std::fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
        // a running browser holds this file
        let lock = dir.join("lockfile");
        if lock.exists() && std::fs::remove_file(&lock).is_err() {
            continue;
        }
        return Ok((lock, format!("--user-data-dir=\"{}\" --no-first-run --no-default-browser-check --disable-backgrounding-occluded-windows --disable-renderer-backgrounding --disable-component-update --disable-sync --disk-cache-size=100000000 --disable-features=CalculateNativeWinOcclusion,OptimizationGuideModelDownloading,OptimizationGuideOnDeviceModel,Translate,msEdgeTranslate --hide-crash-restore-bubble --deny-permission-prompts --new-window{}", dir.display(), if kind == "msedge" { " --guest" } else { "" }))); // Edge would sign the human in and bring his bookmarks
    }
    Err("32 browsers are open already".into())
}

/// One at a time, also between the servers of several sessions.
pub struct Turn(HANDLE);
impl Turn {
    pub fn take() -> Result<Turn, String> {
        let h = unsafe { CreateMutexW(std::ptr::null(), 0, wide("Local\\HandsOpen").as_ptr()) };
        let t = std::time::Instant::now();
        // 0: ours, 0x80: ours, left behind by a server that has died
        while !matches!(unsafe { WaitForSingleObject(h, 50) }, 0 | 0x80) {
            if crate::stopped() || t.elapsed().as_secs() > 60 {
                unsafe { CloseHandle(h) };
                return Err("another agent is still opening its program".into());
            }
        }
        Ok(Turn(h))
    }
}
impl Drop for Turn {
    fn drop(&mut self) {
        unsafe {
            ReleaseMutex(self.0);
            CloseHandle(self.0);
        }
    }
}
