//! Pictures of the program: capture of its windows (also covered ones), waiting until they stop changing, reducing, PNG.
use crate::arrow::{Dib, Slow};
use crate::win::{self, hwnd, rect, solid, Rect, Wnd};
use crate::nap;
use std::time::{Duration, Instant};
use windows_sys::Win32::Graphics::Gdi::{BitBlt, GetWindowDC, ReleaseDC, SRCCOPY};
use windows_sys::Win32::Storage::Xps::PrintWindow;
use windows_sys::Win32::UI::WindowsAndMessaging::*;

thread_local!(static OWN: std::cell::RefCell<Vec<Wnd>> = const { std::cell::RefCell::new(vec![]) });
/// The further main windows the program has opened for this agent.
pub fn own(v: Vec<Wnd>) {
    OWN.with(|o| *o.borrow_mut() = v);
}
/// The windows to show, the topmost first: the main window with the menus, dialogs and hints above it.
pub fn parts(top: &mut Wnd, pid: u32) -> Result<Vec<Wnd>, String> {
    if unsafe { IsWindow(hwnd(*top)) } == 0 {
        *top = win::main_of(pid);
    }
    let top = *top;
    if top == 0 {
        return Err("the program has no window any more".into());
    }
    win::wake(top); // the human may minimize it at any moment
    let mut all = win::windows(pid);
    OWN.with(|o| all.retain(|w| *w == top || o.borrow().contains(&win::root_owner(*w)) || !win::sibling(*w, top))); // somebody else's work
    let end = all.iter().position(|w| *w == top).map_or(all.len(), |i| i + 1);
    let shown = |w: &Wnd| {
        let r = rect(*w);
        *w == top || unsafe { GetWindowLongW(hwnd(*w), GWL_EXSTYLE) } as u32 & WS_EX_TRANSPARENT == 0 && r.w().min(r.h()) > 8
    };
    let above: Vec<Wnd> = all[..end].iter().copied().filter(shown).collect();
    // a dialog that lies under its own disabled main window still counts
    let enabled = |w: Wnd| unsafe { windows_sys::Win32::UI::Input::KeyboardAndMouse::IsWindowEnabled(hwnd(w)) != 0 };
    let mut out: Vec<Wnd> = all.into_iter().filter(|w| !enabled(top) && !above.contains(w) && !win::title(*w).is_empty() && enabled(*w)).collect();
    out.extend(above);
    // panels left on another screen would stretch the picture over both: show the screen with the window that can be used now
    let main = if enabled(top) { top } else { out.iter().copied().find(|w| enabled(*w) && !win::title(*w).is_empty()).unwrap_or(top) };
    if main != top && win::screen_of(main) != win::screen_of(top) {
        win::bring(main, top);
    }
    let screen = win::screen_of(main);
    out.retain(|w| *w == main || win::screen_of(*w) == screen);
    // a browser's messages in the far corner of the screen would only shrink the picture: what counts touches the window, or a menu that does
    if win::class(top) == "Chrome_WidgetWin_1" {
        let touch = |a: &Rect, b: &Rect| a.l <= b.r + 8 && b.l <= a.r + 8 && a.t <= b.b + 8 && b.t <= a.b + 8;
        let mut near = vec![main];
        while let Some(w) = out.iter().copied().find(|w| !near.contains(w) && near.iter().any(|n| touch(&rect(*n), &rect(*w)))) {
            near.push(w);
        }
        out.retain(|w| near.contains(w));
    }
    if out.is_empty() {
        out.push(main); // hidden for a moment, for example while the human minimizes it
    }
    Ok(out)
}

pub const CELL: usize = 8;
const TILE: usize = 32;

/// Holds the big buffers of one look; dropped as soon as the picture is made.
#[derive(Default)]
pub struct Camera {
    dib: Option<Dib>,
    pub px: Vec<u8>, // BGRX
    pub at: Rect,
}
impl Camera {
    pub fn shoot(&mut self, parts: &[Wnd]) {
        self.take(parts, |w, d| unsafe { PrintWindow(hwnd(w), d.dc, 2) != 0 });
    }
    /// A cheap look for changes only. PrintWindow right after an action is not harmless: Explorer then takes the human's
    /// active window at the end of a drag. Reading the window's own surface sends the program nothing; it misses the parts
    /// drawn by the new Windows interface (tabs and toolbar of Explorer).
    fn peek(&mut self, parts: &[Wnd]) {
        self.take(parts, |w, d| unsafe {
            let from = GetWindowDC(hwnd(w));
            let ok = BitBlt(d.dc, 0, 0, d.w, d.h, from, 0, 0, SRCCOPY) != 0;
            ReleaseDC(hwnd(w), from);
            ok
        });
    }
    fn take(&mut self, parts: &[Wnd], copy: impl Fn(Wnd, &Dib) -> bool) {
        let rs: Vec<Rect> = parts.iter().map(|w| solid(*w)).collect();
        let f = rs.iter().fold(rs[0], |a, r| Rect { l: a.l.min(r.l), t: a.t.min(r.t), r: a.r.max(r.r), b: a.b.max(r.b) });
        let (fw, fh) = (f.w().clamp(1, 16000) as usize, f.h().clamp(1, 16000) as usize);
        self.at = f;
        self.px.resize(fw * fh * 4, 0);
        self.px.fill(60);
        for (w, s) in parts.iter().zip(&rs).rev() {
            let e = rect(*w);
            if e.w() <= 0 || e.h() <= 0 || e.w() > 8000 || e.h() > 8000 {
                continue;
            }
            let (ow, oh) = win::drawn_size(*w); // smaller than e for an old program on a screen with a bigger scale
            if !self.dib.as_ref().is_some_and(|d| d.w == ow && d.h == oh) {
                self.dib = None;
                self.dib = Dib::new(ow, oh);
            }
            let Some(d) = &mut self.dib else { continue };
            if !copy(*w, d) {
                continue;
            }
            let (sx, sy, dw) = ((s.l - e.l) as usize, (s.t - e.t) as usize, ow as usize);
            let (x, y, n) = ((s.l - f.l) as usize, (s.t - f.t) as usize, s.w() as usize);
            // menus of the new Windows interface have an invisible border for their shadow; in the capture it is pure black
            let border = win::class(*w).contains("PopupWindowSiteBridge");
            let src = d.px();
            for row in 0..s.h() as usize {
                if y + row < fh && x + n <= fw {
                    if (ow, oh) != (e.w(), e.h()) {
                        let line = ((sy + row) * oh as usize / e.h() as usize).min(oh as usize - 1) * dw;
                        for i in 0..n {
                            let from = (line + ((sx + i) * dw / e.w() as usize).min(dw - 1)) * 4;
                            self.px[((y + row) * fw + x + i) * 4..][..4].copy_from_slice(&src[from..][..4]);
                        }
                        continue;
                    }
                    if ((sy + row) * dw + sx + n) * 4 > src.len() {
                        continue; // the human is resizing the window at this very moment: the next picture has it
                    }
                    let from = ((sy + row) * dw + sx) * 4;
                    let (mut a, mut b) = (0, n);
                    if border {
                        let black = |i: usize| src[from + i * 4..][..3] == [0, 0, 0];
                        while a < b && black(a) {
                            a += 1;
                        }
                        while b > a && black(b - 1) {
                            b -= 1;
                        }
                    }
                    let (from, x, n) = (from + a * 4, x + a, b - a);
                    self.px[((y + row) * fw + x) * 4..][..n * 4].copy_from_slice(&src[from..][..n * 4]);
                }
            }
        }
    }
    /// The mean colour of every 8 x 8 cell: tells what the eye can see. Letters drawn again with other soft edges do not count.
    pub fn cells(&self) -> Vec<[u8; 3]> {
        let w = self.at.w().max(1) as usize;
        let (across, h) = (w.div_ceil(CELL), self.px.len() / 4 / w);
        let mut sum = vec![[0u32; 4]; across * h.div_ceil(CELL)];
        for (y, row) in self.px.chunks_exact(w * 4).enumerate() {
            for (s, c) in sum[y / CELL * across..].iter_mut().zip(row.chunks(CELL * 4)) {
                for p in c.chunks_exact(4) {
                    for k in 0..3 {
                        s[k] += p[k] as u32;
                    }
                    s[3] += 1;
                }
            }
        }
        sum.iter().map(|s| std::array::from_fn(|k| (s[k] / s[3].max(1)) as u8)).collect()
    }
    /// A fingerprint of every 32 x 32 tile.
    pub fn tiles(&self) -> Vec<u64> {
        let w = self.at.w().max(1) as usize;
        let across = w.div_ceil(TILE);
        let mut out = vec![0u64; across * (self.px.len() / 4 / w).div_ceil(TILE)];
        for (y, row) in self.px.chunks_exact(w * 4).enumerate() {
            for (t, c) in out[y / TILE * across..].iter_mut().zip(row.chunks(TILE * 4)) {
                let mut h = *t;
                for q in c.chunks(8) {
                    let mut b = [0u8; 8];
                    b[..q.len()].copy_from_slice(q);
                    h = (h ^ (u64::from_le_bytes(b) & 0x00FF_FFFF_00FF_FFFF)).wrapping_mul(0x9E37_79B9_7F4A_7C15).rotate_left(29);
                }
                *t = h;
            }
        }
        out
    }
}

/// Looks twice, a moment apart, until both looks agree: a list that is still empty or a menu half drawn never reaches the model.
pub fn finished(cam: &mut Camera, top: &mut Wnd, pid: u32) -> Result<(), String> {
    let (end, slow) = (Instant::now() + Duration::from_millis(1200), Slow::new());
    cam.shoot(&parts(top, pid)?);
    let (mut at, mut old) = (cam.at, cam.tiles());
    loop {
        nap(110)?;
        cam.shoot(&parts(top, pid)?);
        let now = cam.tiles();
        let same = at == cam.at && now.len() == old.len() && now.iter().zip(&old).filter(|(a, b)| a != b).count() <= 6;
        if same || Instant::now() > end {
            return Ok(());
        }
        slow.check(true);
        (at, old) = (cam.at, now);
    }
}

/// How long to watch the window. All in ms from the moment the action is done.
pub struct Pace {
    pub least: u64,  // when little or nothing has changed
    pub quiet: u64,  // calm needed after a big change
    pub most: u64,
}
pub struct Still {
    pub calm: bool,
}
/// Waits until the windows stop changing. A few changed tiles (a blinking caret, a small
/// spinner) are not a change, and neither is a place that changes again and again (a longer animation).
pub fn settle(top: &mut Wnd, pid: u32, pace: &Pace) -> Result<Still, String> {
    const FEW: usize = 6;
    const OFTEN: u8 = 9;
    let (t0, slow) = (Instant::now(), Slow::new());
    let mut cam = Camera::default();
    let trace = std::env::var_os("HANDS_TRACE").is_some();
    let (mut old_parts, mut old, mut hits) = (vec![], vec![], vec![]);
    let mut last = None;
    loop {
        // a busy window thread answers late: then it is still working on the action
        if unsafe { windows_sys::Win32::UI::Input::KeyboardAndMouse::IsWindowEnabled(hwnd(*top)) } == 0 && win::guest(*top).is_some() {
            return Ok(Still { calm: false }); // a dialog of another process: the hand has to go there first
        }
        let mut r = 0usize;
        let busy = unsafe { SendMessageTimeoutW(hwnd(*top), WM_NULL, 0, 0, SMTO_NORMAL, 60, &mut r) } == 0;
        let now = parts(top, pid)?;
        let t1 = Instant::now();
        cam.peek(&now);
        let t2 = Instant::now();
        let t = cam.tiles();
        let at = t0.elapsed();
        let shape: Vec<(Wnd, Rect)> = now.iter().map(|w| (*w, rect(*w))).collect();
        let mut n = 0;
        if old_parts != shape {
            if !old_parts.is_empty() {
                n = usize::MAX;
            }
            hits = vec![0u8; t.len()];
        } else {
            for i in 0..t.len() {
                if t[i] != old[i] {
                    hits[i] = hits[i].saturating_add(1);
                    n += (hits[i] < OFTEN) as usize;
                }
            }
        }
        (old_parts, old) = (shape, t);
        if n > FEW || busy {
            last = Some(at);
        }
        if trace {
            eprintln!("  settle {:4} ms, capture {:4.1} + {:.1} ms, tiles {}{}", at.as_millis(), (t2 - t1).as_secs_f32() * 1000.0, t2.elapsed().as_secs_f32() * 1000.0, n as isize, if busy { " busy" } else { "" });
        }
        let ms = Duration::from_millis;
        let calm = match last {
            Some(l) => at >= l + ms(pace.quiet) && at >= ms(pace.least.min(pace.quiet)),
            None => at >= ms(pace.least),
        };
        if calm || at >= ms(pace.most) {
            return Ok(Still { calm });
        }
        slow.check(busy || last.is_some_and(|l| at < l + ms(pace.quiet)));
        nap(20)?;
    }
}

// ---------------------------------------------------------------- reducing and PNG

/// Lanczos reduction of 4-channel pixels, first across, then down.
pub fn resize(src: &[u8], sw: usize, sh: usize, dw: usize, dh: usize) -> Vec<u8> {
    const ONE: i32 = 1 << 14;
    // for every output pixel: the first input pixel and the weights
    fn plan(from: usize, to: usize) -> Vec<(usize, Vec<i32>)> {
        let k = from as f64 / to as f64;
        let s = k.max(1.0);
        let sinc = |x: f64| if x == 0.0 { 1.0 } else { (x * std::f64::consts::PI).sin() / (x * std::f64::consts::PI) };
        (0..to).map(|i| {
            let c = (i as f64 + 0.5) * k;
            let a = ((c - 3.0 * s + 0.5) as isize).max(0) as usize;
            let b = ((c + 3.0 * s + 0.5) as usize).min(from);
            let w: Vec<f64> = (a..b).map(|x| (x as f64 + 0.5 - c) / s).map(|x| if x.abs() < 3.0 { sinc(x) * sinc(x / 3.0) } else { 0.0 }).collect();
            let sum: f64 = w.iter().sum();
            (a, w.iter().map(|v| (v / sum * ONE as f64).round() as i32).collect())
        }).collect()
    }
    let clip = |v: i32| ((v + ONE / 2) >> 14).clamp(0, 255) as u8;
    let across = plan(sw, dw);
    let mut mid = vec![0u8; dw * sh * 4];
    for (row, out) in src.chunks_exact(sw * 4).zip(mid.chunks_exact_mut(dw * 4)) {
        for ((a, w), o) in across.iter().zip(out.chunks_exact_mut(4)) {
            let mut s = [0i32; 4];
            for (p, w) in row[a * 4..].chunks_exact(4).zip(w) {
                for i in 0..4 {
                    s[i] += p[i] as i32 * w;
                }
            }
            for i in 0..4 {
                o[i] = clip(s[i]);
            }
        }
    }
    let mut out = vec![0u8; dw * dh * 4];
    let mut sum = vec![0i32; dw * 4];
    for ((a, w), o) in plan(sh, dh).iter().zip(out.chunks_exact_mut(dw * 4)) {
        sum.fill(0);
        for (row, w) in mid[a * dw * 4..].chunks_exact(dw * 4).zip(w) {
            for (s, p) in sum.iter_mut().zip(row) {
                *s += *p as i32 * w;
            }
        }
        for (o, s) in o.iter_mut().zip(&sum) {
            *o = clip(*s);
        }
    }
    out
}

pub fn png(bgrx: &[u8], w: usize, h: usize) -> Vec<u8> {
    let mut rgb = Vec::with_capacity(w * h * 3);
    bgrx.chunks_exact(4).for_each(|p| rgb.extend([p[2], p[1], p[0]]));
    let mut out = Vec::new();
    let mut e = png::Encoder::new(&mut out, w as u32, h as u32);
    e.set_color(png::ColorType::Rgb);
    e.set_compression(png::Compression::Balanced);
    e.set_filter(png::Filter::NoFilter);
    if let Ok(mut p) = e.write_header() {
        let _ = p.write_image_data(&rgb);
    }
    out
}
pub fn base64(b: &[u8]) -> String {
    const A: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut s = String::with_capacity(b.len() / 3 * 4 + 4);
    for c in b.chunks(3) {
        let v = (c[0] as u32) << 16 | (*c.get(1).unwrap_or(&0) as u32) << 8 | *c.get(2).unwrap_or(&0) as u32;
        for i in 0..4 {
            s.push(if i <= c.len() { A[(v >> (18 - 6 * i) & 63) as usize] as char } else { '=' });
        }
    }
    s
}
