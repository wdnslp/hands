//! The agent's cursor over the screen: the owner's own Windows cursors in the agent's colour, and a name label.
//! It changes its shape as his own does: what the program sets, the beam while typing, the busy ring while the program is not ready.
//! Clicks fall through it. The threads sleep unless something moves; a minute after the last movement they sleep for good.
use crate::win::wide;
use std::collections::HashMap;
use std::fs::File;
use std::io::{Read, Write};
use std::sync::atomic::{AtomicBool, AtomicI64, AtomicU32, AtomicU64, Ordering::SeqCst};
use std::sync::{Arc, Mutex, OnceLock};
use std::time::{Duration, Instant};
use windows_sys::Win32::Foundation::*;
use windows_sys::Win32::Graphics::Gdi::*;
use windows_sys::Win32::System::Environment::ExpandEnvironmentStringsW;
use windows_sys::Win32::System::LibraryLoader::{GetModuleHandleW, GetProcAddress};
use windows_sys::Win32::System::Registry::*;
use windows_sys::Win32::System::Threading::*;
use windows_sys::Win32::UI::Accessibility::*;
use windows_sys::Win32::UI::HiDpi::*;
use windows_sys::Win32::UI::WindowsAndMessaging::*;

// orange, light blue, green, pink, violet, yellow, red, turquoise
const COLORS: [[u8; 3]; 8] = [[255, 122, 0], [0, 170, 255], [40, 205, 90], [255, 70, 160], [150, 95, 255], [255, 205, 0], [245, 60, 60], [0, 205, 190]];
pub fn color(slot: u32) -> [u8; 3] {
    COLORS[(slot as usize - 1) % COLORS.len()]
}

// ---------------------------------------------------------------- small pictures, BGRA with premultiplied alpha

pub struct Pic {
    pub w: i32,
    pub h: i32,
    pub px: Vec<u8>,
}
impl Pic {
    fn new(w: i32, h: i32) -> Pic {
        Pic { w, h, px: vec![0; (w * h * 4) as usize] }
    }
    /// Paler: 256 = as it is.
    fn faded(&self, k: u32) -> Pic {
        Pic { w: self.w, h: self.h, px: self.px.iter().map(|v| (*v as u32 * k >> 8) as u8).collect() }
    }
    /// Lays this picture over another BGRA buffer.
    pub fn over(&self, dst: &mut [u8], dw: i32, dh: i32, x: i32, y: i32) {
        for sy in 0.max(-y)..self.h.min(dh - y) {
            for sx in 0.max(-x)..self.w.min(dw - x) {
                let s = &self.px[((sy * self.w + sx) * 4) as usize..][..4];
                let d = &mut dst[(((y + sy) * dw + x + sx) * 4) as usize..][..4];
                for i in 0..4 {
                    d[i] = (s[i] as u32 + (d[i] as u32 * (255 - s[3] as u32) + 127) / 255).min(255) as u8;
                }
            }
        }
    }
}
/// A 32-bit bitmap with its own drawing context.
pub struct Dib {
    pub dc: HDC,
    bm: HBITMAP,
    old: HGDIOBJ,
    bits: *mut u8,
    pub w: i32,
    pub h: i32,
}
impl Dib {
    pub fn new(w: i32, h: i32) -> Option<Dib> {
        unsafe {
            let dc = CreateCompatibleDC(std::ptr::null_mut());
            let head = BITMAPINFOHEADER { biSize: 40, biWidth: w, biHeight: -h, biPlanes: 1, biBitCount: 32, ..Default::default() };
            let info = BITMAPINFO { bmiHeader: head, ..Default::default() };
            let mut bits = std::ptr::null_mut();
            let bm = CreateDIBSection(dc, &info, DIB_RGB_COLORS, &mut bits, std::ptr::null_mut(), 0);
            if bm.is_null() {
                DeleteDC(dc);
                return None;
            }
            Some(Dib { dc, bm, old: SelectObject(dc, bm), bits: bits as _, w, h })
        }
    }
    pub fn px(&mut self) -> &mut [u8] {
        unsafe {
            GdiFlush();
            std::slice::from_raw_parts_mut(self.bits, (self.w * self.h * 4) as usize)
        }
    }
}
impl Drop for Dib {
    fn drop(&mut self) {
        unsafe {
            SelectObject(self.dc, self.old);
            DeleteObject(self.bm);
            DeleteDC(self.dc);
        }
    }
}

// ---------------------------------------------------------------- the owner's cursors

const IDS: [(&str, u32); 17] = [
    ("Arrow", 32512), ("IBeam", 32513), ("Wait", 32514), ("Crosshair", 32515), ("SizeNWSE", 32642), ("SizeNESW", 32643), ("SizeWE", 32644),
    ("SizeNS", 32645), ("SizeAll", 32646), ("No", 32648), ("Hand", 32649), ("AppStarting", 32650),
    ("Help", 32651), ("UpArrow", 32516), ("NWPen", 32631), ("Pin", 32671), ("Person", 32672),
];
const REG: &str = r"Control Panel\Cursors";
/// The standard cursors of Windows in the order of IDS. Empty: Windows keeps this one inside user32.dll (number in STOCK_ID).
const STOCK: [&str; 17] = ["arrow", "", "busy", "", "nwse", "nesw", "ew", "ns", "move", "unavail", "link", "working", "helpsel", "up", "pen", "pin", "person"];
const STOCK_ID: [u16; 17] = [0, 101, 0, 103, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0];
/// Everybody gets the standard cursors; with a file my_cursors.txt next to the exe the hand wears the cursors chosen in Windows.
/// HANDS_CURSORS=windows or own overrides it for one start.
fn own() -> bool {
    static OWN: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *OWN.get_or_init(|| match std::env::var("HANDS_CURSORS").as_deref() {
        Ok("own") => true,
        Ok("windows") => false,
        _ => crate::win::home().join("my_cursors.txt").exists(),
    })
}
/// A standard cursor of Windows, whatever scheme is chosen. The caller destroys it.
fn stock(which: usize, size: i32) -> HANDLE {
    unsafe {
        if STOCK_ID[which] != 0 {
            let dll = windows_sys::Win32::System::LibraryLoader::GetModuleHandleW(wide("user32.dll").as_ptr());
            return LoadImageW(dll, STOCK_ID[which] as usize as _, IMAGE_CURSOR, size, size, 0);
        }
        let dir = std::env::var("SystemRoot").unwrap_or(r"C:\Windows".into());
        let ext = if matches!(which, WAIT | STARTING) { "ani" } else { "cur" };
        LoadImageW(std::ptr::null_mut(), wide(&format!(r"{dir}\Cursors\aero_{}.{ext}", STOCK[which])).as_ptr(), IMAGE_CURSOR, size, size, LR_LOADFROMFILE)
    }
}
pub fn cursor_size() -> i32 {
    let (mut v, mut n) = (0u32, 4u32);
    let r = unsafe { RegGetValueW(HKEY_CURRENT_USER, wide(REG).as_ptr(), wide("CursorBaseSize").as_ptr(), RRF_RT_REG_DWORD, std::ptr::null_mut(), &mut v as *mut _ as _, &mut n) };
    if r == 0 && (16..=256).contains(&v) { v as i32 } else { 32 }
}
/// A cursor ready to be shown: its frames, each with its time in ms (one frame if it stands still), and the hot spot.
pub struct Art {
    frames: Vec<(Pic, u32)>,
    hot: (i32, i32),
}
/// Which frame of a moving cursor is due after this time, and how long it still stays.
impl Art {
    fn step(&self, ms: u128) -> (usize, u32) {
        let mut t = (ms % self.frames.iter().map(|f| f.1 as u128).sum::<u128>().max(1)) as u32;
        for (i, f) in self.frames.iter().enumerate() {
            if t < f.1 {
                return (i, f.1 - t);
            }
            t -= f.1;
        }
        (0, 1000)
    }
}
/// One frame as the cursor's author made it.
unsafe fn frame(h: HCURSOR, step: u32, w: i32, high: i32) -> Pic {
    let on = |back: u8| {
        let mut px = vec![0u8; (w * high * 4) as usize];
        if let Some(mut d) = Dib::new(w, high) {
            d.px().fill(back);
            DrawIconEx(d.dc, 0, 0, h, w, high, step, std::ptr::null_mut(), DI_NORMAL);
            px.copy_from_slice(d.px());
        }
        px
    };
    let mut p = Pic { w, h: high, px: on(0) };
    if p.px.chunks(4).all(|q| q[3] == 0) {
        // an old cursor without alpha: what looks different on black and on white is see-through, what inverts the screen is solid
        for (q, l) in p.px.chunks_mut(4).zip(on(255).chunks(4)) {
            let d = (0..3).map(|k| l[k] as i32 - q[k] as i32).max().unwrap_or(0);
            q[3] = (255 - d).clamp(0, 255) as u8;
        }
    }
    p
}
/// How to put the agent's colour on a cursor: the light parts take it and the dark ones stay as an outline. Where the body
/// itself is dark in a light halo (beam, resize arrows) or coloured (the "no" sign, white inside), light and dark change places.
struct Dye {
    swap: bool,
    darkest: f32,
}
/// Brightness and whether the pixel has a colour of its own.
fn tone(q: &[u8]) -> (f32, bool) {
    let (hi, lo, a) = (q[0].max(q[1]).max(q[2]) as f32, q[0].min(q[1]).min(q[2]) as f32, q[3].max(1) as f32);
    ((hi / a).min(1.0), hi > 40.0 && hi - lo > hi * 0.35)
}
impl Dye {
    fn new(p: &Pic) -> Dye {
        let mean = |v: Vec<f32>| if v.is_empty() { None } else { Some(v.iter().sum::<f32>() / v.len() as f32) };
        let grey = |a: std::ops::RangeInclusive<u8>| p.px.chunks(4).filter(|q| a.contains(&q[3])).map(tone).filter(|t| !t.1).map(|t| t.0).collect::<Vec<_>>();
        let body = grey(200..=255);
        let coloured = p.px.chunks(4).filter(|q| q[3] > 200 && tone(q).1).count();
        let darkest = body.iter().copied().fold(1.0, f32::min).min(0.9);
        let lined = body.iter().any(|l| *l < 0.25); // a white body in a dark outline takes the colour itself, whatever coloured thing stands beside it ("working")
        let (white, inside, rim) = (body.iter().filter(|l| **l > 0.6).count(), mean(body), mean(grey(40..=160)));
        let dark = inside.is_some_and(|i| i < 0.25 || i < 0.63 && rim.is_some_and(|r| r > i));
        Dye { swap: dark || coloured > white && !lined, darkest }
    }
    fn on(&self, mut p: Pic, c: [u8; 3]) -> Pic {
        for q in p.px.chunks_mut(4) {
            let (l, own) = tone(q);
            let l = if self.swap && !own { ((1.0 - l) / (1.0 - self.darkest)).min(1.0) } else { l } * q[3] as f32 / 255.0;
            for k in 0..3 {
                q[k] = (c[2 - k] as f32 * l) as u8;
            }
        }
        p
    }
}
/// All frames of a cursor. The handle may belong to another program: then it can vanish at any moment, and the answer is None.
unsafe fn art(h: HCURSOR, size: Option<i32>, z: f32, c: [u8; 3]) -> Option<Art> {
    let mut i = ICONINFO::default();
    if h.is_null() || GetIconInfo(h, &mut i) == 0 {
        return None;
    }
    let mut b = BITMAP::default();
    let of = if i.hbmColor.is_null() { i.hbmMask } else { i.hbmColor };
    GetObjectW(of, size_of::<BITMAP>() as i32, &mut b as *mut _ as _);
    if i.hbmColor.is_null() {
        b.bmHeight /= 2; // two masks, one above the other
    }
    for m in [i.hbmMask, i.hbmColor] {
        if !m.is_null() {
            DeleteObject(m);
        }
    }
    let k = if size.is_some() { 1.0 } else { z };
    let of = |v: i32| (v.clamp(1, 128) as f32 * k) as i32;
    let (w, high) = size.map_or((of(b.bmWidth), of(b.bmHeight)), |s| (s, s));
    // user32 has always told the frames and their times (in 1/60 s) of a moving cursor, but only under this unwritten name
    type Info = unsafe extern "system" fn(HCURSOR, *const u16, u32, *mut u32, *mut u32) -> HCURSOR;
    let f = GetProcAddress(GetModuleHandleW(wide("user32.dll").as_ptr()), c"GetCursorFrameInfo".as_ptr() as _).map(|f| std::mem::transmute::<_, Info>(f));
    let told = |step: u32| {
        let (mut rate, mut n) = (0u32, 1u32);
        let ok = f.is_some_and(|f| !f(h, std::ptr::null(), step, &mut rate, &mut n).is_null());
        if ok { (rate.clamp(1, 600) * 1000 / 60, n.clamp(1, 200)) } else { (1000, 1) }
    };
    let dye = Dye::new(&frame(h, 0, w, high)); // one for all frames, so that the colours do not jump
    let frames = (0..told(0).1).map(|s| (dye.on(frame(h, s, w, high), c), told(s).0)).collect();
    Some(Art { frames, hot: ((i.xHotspot as f32 * k) as i32, (i.yHotspot as f32 * k) as i32) })
}
/// The cursor the hand wears: a standard one, or the owner's.
fn owners(which: usize, c: [u8; 3], size: i32) -> Art {
    let (name, id) = IDS[which];
    unsafe {
        let (mut b, mut full) = ([0u16; 1024], [0u16; 1024]);
        let mut n = 2046u32;
        let mut h: HANDLE = std::ptr::null_mut();
        let kinds = RRF_RT_REG_SZ | RRF_RT_REG_EXPAND_SZ | RRF_NOEXPAND;
        if !own() {
            h = stock(which, size);
        } else if RegGetValueW(HKEY_CURRENT_USER, wide(REG).as_ptr(), wide(name).as_ptr(), kinds, std::ptr::null_mut(), b.as_mut_ptr() as _, &mut n) == 0 && b[0] != 0 {
            ExpandEnvironmentStringsW(b.as_ptr(), full.as_mut_ptr(), 1024);
            h = LoadImageW(std::ptr::null_mut(), full.as_ptr(), IMAGE_CURSOR, size, size, LR_LOADFROMFILE);
        }
        let mut a = art(h, Some(size), 1.0, c);
        if !h.is_null() {
            DestroyCursor(h);
        }
        if a.is_none() {
            a = art(LoadCursorW(std::ptr::null_mut(), id as usize as _), None, size as f32 / 32.0, c);
        }
        a.unwrap_or(Art { frames: vec![(Pic::new(size, size), 1000)], hot: (0, 0) })
    }
}
/// One of the owner's cursors standing still, with its hot spot.
pub fn cursor(which: usize, c: [u8; 3], size: i32) -> (Pic, (i32, i32)) {
    let mut a = owners(which, c, size);
    (a.frames.swap_remove(0).0, a.hot)
}
/// The agent's name under the cursor, on a plate with the outline and the soft shadow of the owner's arrow; and the margin the shadow takes.
/// Windows fits small letters to whole pixels, which looks ragged: they are drawn many times bigger and reduced.
fn label(name: &str, c: [u8; 3], z: f32) -> (Pic, i32) {
    const OUTLINE: f32 = 1.28; // measured on the owner's 32 px arrow, as are the soft edge and the shadow
    const SOFT: f32 = 1.35;
    let t: Vec<u16> = name.encode_utf16().collect();
    let big = if z < 2.0 { 8 } else { 4 };
    unsafe {
        let mut m = NONCLIENTMETRICSW { cbSize: size_of::<NONCLIENTMETRICSW>() as u32, ..Default::default() };
        SystemParametersInfoForDpi(SPI_GETNONCLIENTMETRICS, m.cbSize, &mut m as *mut _ as _, 0, 96);
        let mut face = m.lfMessageFont;
        face.lfHeight = (face.lfHeight as f32 * z * big as f32).round() as i32;
        face.lfWeight = 600;
        let of = String::from_utf16_lossy(&face.lfFaceName);
        if of.trim_end_matches('\0') == "Segoe UI" {
            // its semibold cut is a family of its own
            face.lfWeight = 400;
            let semi = wide("Segoe UI Semibold");
            face.lfFaceName[..semi.len()].copy_from_slice(&semi);
        }
        face.lfQuality = ANTIALIASED_QUALITY as _; // ClearType needs a solid background, the plate floats over anything
        let f = CreateFontIndirectW(&face);
        let dc = CreateCompatibleDC(std::ptr::null_mut());
        let old = SelectObject(dc, f);
        let mut s = SIZE::default();
        GetTextExtentPoint32W(dc, t.as_ptr(), t.len() as i32, &mut s);
        SelectObject(dc, old);
        DeleteDC(dc);
        let (px, py, edge) = (9.0 * z, 3.5 * z, (5.0 * z).ceil() as i32);
        let (iw, ih) = ((s.cx as f32 / big as f32 + 2.0 * px).ceil() as i32, (s.cy as f32 / big as f32 + 2.0 * py).round() as i32);
        let (w, h) = (iw + 2 * edge, ih + 2 * edge);
        let mut p = Pic::new(w, h);
        if let Some(mut d) = Dib::new(iw * big, ih * big) {
            let old = SelectObject(d.dc, f);
            SetBkMode(d.dc, TRANSPARENT as _);
            SetTextColor(d.dc, 0xFFFFFF);
            TextOutW(d.dc, (iw * big - s.cx) / 2, (ih * big - s.cy) / 2, t.as_ptr(), t.len() as i32);
            let light = c[0] as f32 * 0.3 + c[1] as f32 * 0.59 + c[2] as f32 * 0.11;
            let ink = if light > 100.0 { 0.0 } else { 255.0 };
            let (hx, hy, round) = (iw as f32 / 2.0 + 0.27, ih as f32 / 2.0 + 0.27, 7.0 * z);
            // distance inwards from the edge of the rounded plate
            let inside = |x: f32, y: f32| {
                let (qx, qy) = (x.abs() - hx + round, y.abs() - hy + round);
                round - qx.max(0.0).hypot(qy.max(0.0)) - qx.max(qy).min(0.0)
            };
            let cover = d.px();
            for y in 0..h {
                for x in 0..w {
                    let (fx, fy) = (x as f32 + 0.5 - w as f32 / 2.0, y as f32 + 0.5 - h as f32 / 2.0);
                    let e = inside(fx, fy);
                    let a = (e + 0.5).clamp(0.0, 1.0);
                    let body = ((e - OUTLINE * z) / SOFT + 0.5).clamp(0.0, 1.0);
                    let far = (-inside(fx - 0.7 * z, fy - 0.8 * z)).max(0.0) / (1.9 * z);
                    let shade = 0.22 * (-far * far).exp();
                    let (tx, ty) = (x - edge, y - edge);
                    let k = if tx >= 0 && ty >= 0 && tx < iw && ty < ih {
                        let sum: u32 = (0..big).flat_map(|v| (0..big).map(move |u| (v, u))).map(|(v, u)| cover[(((ty * big + v) * iw * big + tx * big + u) * 4 + 1) as usize] as u32).sum();
                        sum as f32 / (big * big * 255) as f32
                    } else {
                        0.0
                    };
                    let i = ((y * w + x) * 4) as usize;
                    for q in 0..3 {
                        p.px[i + q] = ((c[2 - q] as f32 * (1.0 - k) + ink * k) * body * a).round() as u8;
                    }
                    p.px[i + 3] = ((a + shade * (1.0 - a)) * 255.0).round() as u8;
                }
            }
            SelectObject(d.dc, old);
        }
        DeleteObject(f);
        (p, edge)
    }
}

// ---------------------------------------------------------------- the overlay window

/// Enlargement on the screen that shows this point: 1 at 96 dpi, 2 at 200 %.
fn zoom(p: (i32, i32)) -> f32 {
    let (mut x, mut y) = (96, 96);
    unsafe { GetDpiForMonitor(MonitorFromPoint(POINT { x: p.0, y: p.1 }, MONITOR_DEFAULTTONEAREST), MDT_EFFECTIVE_DPI, &mut x, &mut y) };
    (x as f32 / 96.0).clamp(1.0, 4.0)
}
const IDLE: Duration = Duration::from_secs(60);

const LABEL: Duration = Duration::from_secs(2);
const CALM: Duration = Duration::from_millis(40); // a shape of the program that lasts shorter is not shown
const WATCH: u64 = 700; // ms after the last action during which the program's shape is still followed
const TYPING: u64 = 500; // ms the beam stays after the last letter when nobody knows where the text goes
const ARROW: usize = 0; // places in IDS
const BEAM: usize = 1;
const WAIT: usize = 2;
const STARTING: usize = 11;
// where the text goes, instead of a point
const ASKING: i64 = i64::MIN;
const NOWHERE: i64 = i64::MIN + 1;

fn ms() -> u64 {
    static T0: OnceLock<Instant> = OnceLock::new();
    T0.get_or_init(Instant::now).elapsed().as_millis() as u64 + 1
}

/// Tells the cursor that an action takes longer than 0.4 s because the program is not ready; over as soon as this is dropped.
pub struct Slow(Instant);
thread_local!(static MINE: std::cell::RefCell<Option<Arc<Arrow>>> = const { std::cell::RefCell::new(None) }); // the cursor of the agent whose calls this thread does
impl Slow {
    pub fn new() -> Slow {
        Slow(Instant::now())
    }
    pub fn check(&self, waiting: bool) {
        Slow::tell(waiting && self.0.elapsed() > Duration::from_millis(400));
    }
    fn tell(b: bool) {
        MINE.with_borrow(|m| {
            if let Some(a) = m.as_ref().filter(|a| a.slow.swap(b, SeqCst) != b) {
                unsafe { SetEvent(a.wake as _) };
                unsafe { SetEvent(a.poke as _) };
            }
        });
    }
}
impl Drop for Slow {
    fn drop(&mut self) {
        Slow::tell(false);
    }
}

/// The hand's connection to the layer: one command, one reply. The hand and the thread that watches the shape share it.
#[derive(Clone)]
pub struct Pipe(Arc<Mutex<File>>);
impl Pipe {
    pub fn new(f: File) -> Pipe {
        Pipe(Arc::new(Mutex::new(f)))
    }
    pub fn ask(&self, t: &str) -> std::io::Result<String> {
        let mut f = self.0.lock().unwrap_or_else(|e| e.into_inner());
        f.write_all(t.as_bytes())?;
        let mut b = [0u8; 4096];
        let n = f.read(&mut b)?;
        Ok(String::from_utf8_lossy(&b[..n]).into_owned())
    }
}
/// One value of the reply to "state".
pub fn field<'a>(s: &'a str, k: &str) -> Option<&'a str> {
    s.split_whitespace().find_map(|f| f.strip_prefix(k))
}

/// What the hand tells the overlay thread.
pub struct Arrow {
    pos: AtomicI64,
    down: AtomicBool,
    hits: AtomicU32,
    shape: AtomicU64, // the cursor the program has set, 0 = none
    pid: AtomicU32,
    beat: AtomicU64,  // the last action, ms
    typed: AtomicU64, // the last letter, ms; 0 = the mouse has been used since
    caret: AtomicI64,
    eye: Mutex<Option<(u32, Pipe)>>,
    slow: AtomicBool,
    gone: AtomicBool, // the agent has left: both threads end
    wake: isize,
    poke: isize,
}
impl Arrow {
    pub fn new(name: &str, slot: u32) -> Arc<Arrow> {
        let event = || unsafe { CreateEventW(std::ptr::null(), 0, 0, std::ptr::null()) } as isize;
        let a = Arc::new(Arrow {
            pos: AtomicI64::new(pack((-900, -900))), down: AtomicBool::new(false), hits: AtomicU32::new(0), shape: AtomicU64::new(0), pid: AtomicU32::new(0),
            beat: AtomicU64::new(0), typed: AtomicU64::new(0), caret: AtomicI64::new(ASKING), eye: Mutex::new(None), slow: AtomicBool::new(false), gone: AtomicBool::new(false), wake: event(), poke: event(),
        });
        MINE.set(Some(a.clone()));
        let (b, e, n) = (a.clone(), a.clone(), name.to_string());
        let _ = std::thread::Builder::new().stack_size(256 << 10).spawn(move || b.run(&n, color(slot)));
        let _ = std::thread::Builder::new().stack_size(128 << 10).spawn(move || e.watch());
        a
    }
    pub fn leave(&self) {
        self.gone.store(true, SeqCst);
        MINE.set(None);
        unsafe { SetEvent(self.poke as _) };
        self.ring_bell();
    }
    fn ring_bell(&self) {
        unsafe { SetEvent(self.wake as _) };
    }
    /// Something was done: the program may change its cursor now or a moment later.
    pub fn touch(&self) {
        self.beat.store(ms(), SeqCst);
        unsafe { SetEvent(self.poke as _) };
    }
    pub fn place(&self, p: (i32, i32)) {
        self.pos.store(pack(p), SeqCst);
        self.touch();
        self.ring_bell();
    }
    pub fn pos(&self) -> (i32, i32) {
        unpack(self.pos.load(SeqCst))
    }
    pub fn press(&self, down: bool) {
        self.down.store(down, SeqCst);
        if down {
            self.hits.fetch_add(1, SeqCst);
        }
        self.touch();
        self.ring_bell();
    }
    pub fn work_in(&self, pid: u32, slot: u32, pipe: Pipe) {
        *self.eye.lock().unwrap() = Some((slot, pipe));
        self.typed.store(0, SeqCst);
        self.shape.store(0, SeqCst);
        self.pid.store(pid, SeqCst);
        self.touch();
        self.ring_bell();
    }
    /// A letter is being typed.
    pub fn letter(&self) {
        if self.typed.swap(ms(), SeqCst) == 0 {
            self.caret.store(ASKING, SeqCst);
        }
        self.ring_bell();
    }
    /// The mouse takes over again; the answer is where the beam stood in the text, so that the motion starts there.
    pub fn end_typing(&self) -> Option<(i32, i32)> {
        let c = self.caret.load(SeqCst);
        (self.typed.swap(0, SeqCst) != 0 && c > NOWHERE).then(|| unpack(c))
    }
    /// Where the beam stands while typing. Until the first answer about the place nothing changes.
    fn typing(&self) -> Option<(i32, i32)> {
        let t = self.typed.load(SeqCst);
        match self.caret.load(SeqCst) {
            _ if t == 0 => None,
            ASKING => None,
            NOWHERE => (ms().saturating_sub(t) < TYPING).then(|| self.pos()),
            c => Some(unpack(c)),
        }
    }

    /// Follows the cursor that the program sets for this agent, beside the actions, so they are not slower for it.
    /// Sleeps for good once nothing has been done for a moment.
    fn watch(&self) {
        loop {
            if self.gone.load(SeqCst) {
                *self.eye.lock().unwrap() = None;
                return;
            }
            if self.slow.load(SeqCst) {
                self.beat.store(ms(), SeqCst);
            } else if ms().saturating_sub(self.beat.load(SeqCst)) > WATCH {
                unsafe { WaitForSingleObject(self.poke as _, INFINITE) };
            }
            let eye = self.eye.lock().unwrap().clone();
            if let Some(s) = eye.and_then(|(id, pipe)| pipe.ask(&format!("state {id}")).ok()) {
                let cur = field(&s, "cur=").and_then(|c| c.parse().ok()).unwrap_or(0);
                let mut news = self.shape.swap(cur, SeqCst) != cur;
                if self.typed.load(SeqCst) != 0 {
                    let focus = field(&s, "focus=").and_then(|f| isize::from_str_radix(f, 16).ok()).unwrap_or(0);
                    let c = crate::win::caret(focus).map_or(NOWHERE, pack);
                    news |= self.caret.swap(c, SeqCst) != c;
                }
                if news {
                    self.ring_bell();
                }
            }
            std::thread::sleep(Duration::from_millis(25));
        }
    }

    fn run(&self, name: &str, c: [u8; 3]) {
        thread_local!(static FRONT: std::cell::Cell<bool> = const { std::cell::Cell::new(false) }); // another window has come to the front
        unsafe extern "system" fn woke(_: HWINEVENTHOOK, _: u32, _: HWND, _: i32, _: i32, _: u32, _: u32) {
            FRONT.with(|f| f.set(true));
        }
        unsafe {
            let mut z = 1.0f32;
            // o: where the cursor's tip is inside the overlay window
            let sizes = |z: f32| { let (o, s) = ((36.0 * z) as i32, (cursor_size() as f32 * z) as i32); (o, s, o + s + (200.0 * z) as i32, o + s + (34.0 * z) as i32) };
            let (mut o, mut size, mut w, mut h) = sizes(z);
            let style = WS_EX_NOACTIVATE | WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_TRANSPARENT | WS_EX_TOPMOST;
            let win = CreateWindowExW(style, wide("Static").as_ptr(), std::ptr::null(), WS_POPUP, 0, 0, w, h, std::ptr::null_mut(), std::ptr::null_mut(), std::ptr::null_mut(), std::ptr::null());
            let Some(mut dib) = Dib::new(w, h) else { return };
            let mut plate = label(name, c, z);
            let handles: Vec<u64> = IDS.iter().map(|(_, id)| LoadCursorW(std::ptr::null_mut(), *id as usize as _) as u64).collect();
            let mut arts: HashMap<u64, Art> = HashMap::new(); // by handle, each loaded when first needed
            // a change of the active window wakes this thread, so the arrow leaves at once when a game comes to the front
            let hook = SetWinEventHook(EVENT_SYSTEM_FOREGROUND, EVENT_SYSTEM_FOREGROUND, std::ptr::null_mut(), Some(woke), 0, 0, WINEVENT_OUTOFCONTEXT);

            let (mut drawn, mut shown) = (None, None); // what the bitmap holds; where it is on the screen
            let long_ago = Instant::now().checked_sub(IDLE).unwrap_or_else(Instant::now);
            let mut hits = 0;
            let mut climbed = long_ago;
            let trace = std::env::var_os("HANDS_TRACE").is_some();
            let (mut used, mut looked, mut seen_at, mut vis) = (Instant::now(), long_ago, None, false);
            let (mut set, mut set_at, mut calm) = (0u64, long_ago, 0u64); // the program's shape: the newest, since when, the one that counts
            let (mut shape, mut shape_at) = (0u64, long_ago); // what is shown, since when: the start of its animation
            let (mut bold, mut bold_at) = (8i32, long_ago); // the label, 0 = not there, 8 = full
            let mut m = MSG::default();
            loop {
                if self.gone.load(SeqCst) {
                    UnhookWinEvent(hook);
                    DestroyWindow(win);
                    return;
                }
                while PeekMessageW(&mut m, std::ptr::null_mut(), 0, 0, PM_REMOVE) != 0 {
                    DispatchMessageW(&m);
                }
                let (typing, slow, now) = (self.typing(), self.slow.load(SeqCst), Instant::now());
                let p = typing.unwrap_or_else(|| self.pos());
                // another screen may have another scale: everything is drawn anew in its size
                let z1 = zoom(p);
                if z1 != z {
                    let q = sizes(z1);
                    if let Some(d) = Dib::new(q.2, q.3) {
                        (dib, z, drawn) = (d, z1, None);
                        (o, size, w, h) = q;
                        plate = label(name, c, z);
                        arts.clear();
                    }
                }
                let n = self.hits.load(SeqCst);
                if n != hits {
                    (hits, used) = (n, now);
                }
                if slow || shown.is_none_or(|s: ((i32, i32), bool)| s.0 != p) {
                    used = now;
                }
                // only over the program the agent works in, never over the human's game
                if FRONT.with(|f| f.replace(false)) || now - looked > Duration::from_millis(12) {
                    let mut q = 0;
                    GetWindowThreadProcessId(WindowFromPoint(POINT { x: p.0, y: p.1 }), &mut q);
                    let was = vis;
                    vis = q == self.pid.load(SeqCst) && now - used < IDLE && !crate::win::hidden(WindowFromPoint(POINT { x: p.0, y: p.1 }) as _);
                    (looked, seen_at) = (now, Some(p));
                    if was != vis && trace {
                        eprintln!("arrow {vis} {}", std::time::UNIX_EPOCH.elapsed().map_or(0, |t| t.as_millis()));
                    }
                    if vis && (!was || now - climbed > Duration::from_millis(100)) {
                        climbed = now;
                        // a menu that opened after the click lies on top of everything: climb over it again
                        SetWindowPos(win, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOACTIVATE | SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW);
                    }
                }
                let mut wait = if seen_at != Some(p) {
                    13 // moved since the last look at what lies under the tip
                } else if vis {
                    16 // the human may put a window over this spot: then it has to go at once
                } else if now - used < IDLE {
                    100
                } else {
                    INFINITE
                };

                let program = self.shape.load(SeqCst);
                if program != set {
                    (set, set_at) = (program, now);
                }
                if set != calm {
                    if now - set_at >= CALM {
                        calm = set;
                    } else {
                        wait = wait.min(CALM.saturating_sub(now - set_at).as_millis() as u32 + 1);
                    }
                }
                let want = if slow && calm != handles[WAIT] {
                    handles[STARTING]
                } else if typing.is_some() {
                    handles[BEAM]
                } else if calm == 0 {
                    handles[ARROW]
                } else {
                    calm
                };
                if want != shape {
                    (shape, shape_at) = (want, now);
                }
                if arts.len() > 40 {
                    arts.clear(); // a program that makes new cursors all the time
                }
                let art = arts.entry(shape).or_insert_with(|| match handles.iter().position(|h| *h == shape) {
                    Some(i) => owners(i, c, size),
                    None => art(shape as _, None, z, c).unwrap_or_else(|| owners(ARROW, c, size)), // of the program's own design
                });
                let mut step = 0;
                if art.frames.len() > 1 {
                    // a program that forgets its busy cursor must not keep this thread busy too
                    let still = now - used > Duration::from_secs(10);
                    let (i, left) = art.step((if still { used + Duration::from_secs(10) } else { now }).saturating_duration_since(shape_at).as_millis());
                    step = i;
                    if vis && !still {
                        wait = wait.min(left.max(5));
                    }
                }

                // the label would lie on the text; and once the cursor rests, everybody knows whose it is
                let goal = if shape == handles[BEAM] || now - used > LABEL { 0 } else { 8 };
                if bold != goal {
                    if now - bold_at >= Duration::from_millis(20) {
                        (bold, bold_at) = (bold + (goal - bold).signum(), now);
                    }
                    wait = wait.min(20);
                }
                let key = Some((shape, step, bold));
                if key != drawn {
                    let (pic, hs) = (&art.frames[step].0, art.hot);
                    let b = dib.px();
                    b.fill(0);
                    pic.over(b, w, h, o - hs.0, o - hs.1);
                    if bold > 0 {
                        plate.0.faded(bold as u32 * 32).over(b, w, h, o + size / 2 + 2 - plate.1, o + size - (10.0 * z) as i32 - plate.1);
                    }
                }
                if key != drawn || shown != Some((p, vis)) {
                    let (at, s, zero) = (POINT { x: p.0 - o, y: p.1 - o }, SIZE { cx: w, cy: h }, POINT { x: 0, y: 0 });
                    let f = BLENDFUNCTION { BlendOp: 0, BlendFlags: 0, SourceConstantAlpha: if vis { 255 } else { 0 }, AlphaFormat: 1 };
                    UpdateLayeredWindow(win, std::ptr::null_mut(), &at, &s, dib.dc, &zero, 0, &f, ULW_ALPHA);
                    if shown != Some((p, vis)) {
                        SetWindowPos(win, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOACTIVATE | SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW);
                    }
                    (drawn, shown) = (key, Some((p, vis)));
                }
                let bell = self.wake as HANDLE;
                MsgWaitForMultipleObjectsEx(1, &bell, wait, QS_ALLINPUT, MWMO_INPUTAVAILABLE);
            }
        }
    }
}
fn pack(p: (i32, i32)) -> i64 {
    (p.0 as i64) << 32 | p.1 as u32 as i64
}
fn unpack(v: i64) -> (i32, i32) {
    ((v >> 32) as i32, v as i32)
}

#[cfg(test)]
mod tests {
    use super::*;
    /// The plate with its cursor in all colours at 100, 150 and 200 %.
    #[test]
    #[ignore]
    fn plates() {
        let (w, h) = (1000, 460);
        let mut b = vec![0u8; (w * h * 4) as usize];
        b.chunks_mut(4).enumerate().for_each(|(i, p)| p.copy_from_slice(&if i as i32 % w < w / 2 { [30, 30, 30, 255] } else { [250, 250, 250, 255] }));
        for (row, z) in [1.0f32, 1.5, 2.0].into_iter().enumerate() {
            for i in 0..8 {
                let s = (32.0 * z) as i32;
                let (x, y) = (12 + i * 124, [10, 120, 270][row]);
                let (p, _) = cursor(0, COLORS[i as usize], s);
                p.over(&mut b, w, h, x, y);
                let (l, m) = label(&format!("Claude {}", i + 1), COLORS[i as usize], z);
                l.over(&mut b, w, h, x + s / 2 + 2 - m, y + s - (10.0 * z) as i32 - m);
            }
        }
        std::fs::write(std::env::var("OUT").unwrap(), crate::view::png(&b, w as usize, h as usize)).unwrap();
    }
    /// A sheet with every shape in two colours on dark, middle and white, for the eye: cargo test sheet -- --ignored
    #[test]
    #[ignore]
    fn sheet() {
        let (n, s) = (IDS.len() as i32, 64);
        let mut px = vec![0u8; (n * s * 6 * s * 4) as usize];
        for (i, q) in px.chunks_mut(4).enumerate() {
            q.fill([28, 128, 250][i / (n * s * s) as usize / 2]);
        }
        for i in 0..n {
            for row in 0..6 {
                let a = owners(i as usize, COLORS[[0, 1][row as usize & 1]], 48);
                let f = &a.frames[if row < 2 { 0 } else { a.frames.len() * row as usize / 7 }].0;
                f.over(&mut px, n * s, 6 * s, i * s + 8, row * s + 8);
            }
        }
        std::fs::write(std::env::var("HANDS_SHEET").unwrap(), crate::view::png(&px, (n * s) as usize, (6 * s) as usize)).unwrap();
    }
}
