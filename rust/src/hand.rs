//! One agent's hand: commands to the layer inside the program, and the motion of the mouse.
use crate::arrow::{field, Arrow, Pipe, Slow};
use crate::{nap, stopped, win};
use std::fs::File;
use std::sync::Arc;
use std::time::{Duration, Instant};

pub const KEYS: [(&str, u32); 21] = [
    ("enter", 13), ("esc", 27), ("tab", 9), ("back", 8), ("delete", 46), ("home", 36), ("end", 35), ("left", 37), ("up", 38), ("right", 39),
    ("down", 40), ("ctrl", 17), ("shift", 16), ("alt", 18), ("space", 32), ("backspace", 8), ("pgup", 33), ("pgdn", 34), ("insert", 45),
    ("apps", 93), ("escape", 27),
];
/// Key name or single character -> virtual key.
pub fn vk(name: &str) -> Result<u32, String> {
    if let Some(k) = KEYS.iter().find(|k| k.0 == name) {
        return Ok(k.1);
    }
    if let Some(n) = name.strip_prefix('f').and_then(|n| n.parse::<u32>().ok()).filter(|n| (1..=12).contains(n)) {
        return Ok(111 + n);
    }
    let mut c = name.chars();
    if let (Some(c), None) = (c.next(), c.next()) {
        if c.is_ascii_alphanumeric() {
            return Ok(c.to_ascii_uppercase() as u32);
        }
        // the other keys of a US keyboard
        if let Some(i) = ";=,-./`[\\]'".chars().position(|q| q == c) {
            return Ok([0xBA, 0xBB, 0xBC, 0xBD, 0xBE, 0xBF, 0xC0, 0xDB, 0xDC, 0xDD, 0xDE][i]);
        }
    }
    let known: Vec<&str> = KEYS.iter().map(|k| k.0).collect();
    Err(format!("unknown key: {name}. Known: {}, f1..f12, latin letters, digits and ; = , - . / ` [ \\ ] '", known.join(", ")))
}
/// "ctrl+s" -> virtual keys; an empty string gives none.
pub fn combo(s: &str) -> Result<Vec<u32>, String> {
    if s.is_empty() { Ok(vec![]) } else { s.split('+').map(vk).collect() }
}

#[derive(Clone, Copy, Default, PartialEq)]
pub struct Human {
    pub clicks: i64,
    pub keys: i64,
    pub at: (i32, i32),
}

pub struct Hand {
    id: u32,
    pub pipe: Pipe,
    arrow: Arc<Arrow>,
    pub pos: (i32, i32),
    pub top: win::Wnd, // tells how the program counts pixels
    button: Option<(u32, (i32, i32))>, // held button and where it was pressed
    keys: Vec<u32>,                    // held keys
    clicked: Option<(Instant, (i32, i32), u32)>, // the last click, its place and button
}

impl Hand {
    pub fn new(id: u32, pid: u32, arrow: Arc<Arrow>, pos: (i32, i32), top: win::Wnd) -> Result<Hand, String> {
        for _ in 0..100 {
            if let Ok(pipe) = File::options().read(true).write(true).open(win::pipe_name(pid)) {
                let mut h = Hand { id, pipe: Pipe::new(pipe), arrow, pos, top, button: None, keys: vec![], clicked: None };
                h.clean_up()?;
                h.cmd(&format!("home {id} {top}"))?; // keys go here until the first click
                return Ok(h);
            }
            nap(20)?;
        }
        Err("this program has no layer".into())
    }
    /// An earlier server with this number may have been killed off in the middle of a drag: its button is still down in the layer.
    fn clean_up(&mut self) -> Result<(), String> {
        let s = self.cmd(&format!("state {}", self.id))?;
        if field(&s, "capture=").is_some_and(|c| c.chars().any(|d| d != '0')) {
            if let Some((x, y)) = field(&s, "pos=").and_then(|p| p.split_once(',')) {
                self.cmd(&format!("up {} {x} {y} 0", self.id))?;
                self.cmd(&format!("sync {} 200", self.id))?;
            }
        }
        Ok(())
    }
    /// One command, one reply.
    pub fn cmd(&mut self, t: &str) -> Result<String, String> {
        self.pipe.ask(t).map_err(|_| "the program has closed".to_string())
    }
    /// The further main windows the program has opened for this hand.
    pub fn windows(&mut self) -> Result<String, String> {
        self.cmd(&format!("own {}", self.id))
    }
    /// A command, then wait until the program has taken it. "busy" = somebody is dragging in this very pane, the agent waits for him.
    fn ev(&mut self, t: &str) -> Result<String, String> {
        let r = self.cmd(t)?;
        if r != "ok" {
            return Ok(r);
        }
        self.arrow.touch();
        let (t0, slow) = (Instant::now(), Slow::new());
        loop {
            // the layer waits in steps of a coarse system tick, so the first moments are polled from here
            let quick = t0.elapsed() < Duration::from_millis(30);
            let r = self.cmd(&format!("sync {} {}", self.id, if quick { 0 } else { 100 }))?;
            if r != "busy" || t0.elapsed() > Duration::from_secs(30) {
                return Ok(r);
            }
            if stopped() {
                return Err("stopped".into());
            }
            slow.check(true);
            std::thread::sleep(Duration::from_micros(500));
        }
    }
    fn own(&self) -> (i32, i32) {
        win::into_program(self.top, self.pos)
    }
    fn place(&mut self, p: (i32, i32)) {
        self.pos = p;
        self.arrow.place(p);
    }
    /// Quick start, soft landing, a slight arc (none while dragging); the last step is exactly on the spot.
    pub fn go(&mut self, x: i32, y: i32) -> Result<String, String> {
        if let Some(p) = self.arrow.end_typing() {
            self.pos = p; // the cursor stands in the text now, the motion starts there
        }
        let (x0, y0) = (self.pos.0 as f64, self.pos.1 as f64);
        let (dx, dy) = (x as f64 - x0, y as f64 - y0);
        let (d, held) = (dx.hypot(dy), self.button.is_some());
        let total = (55.0 + 5.5 * d.sqrt()).min(260.0) * if held { 1.7 } else { 1.0 } / 1000.0;
        let t0 = Instant::now();
        let side = if std::time::UNIX_EPOCH.elapsed().map_or(0, |t| t.as_micros()) & 1 == 0 { 1.0 } else { -1.0 };
        let arc = if held || d < 60.0 { 0.0 } else { side * (0.05 * d).min(28.0) };
        let mut last = self.pos;
        while d > 1.0 {
            let v = t0.elapsed().as_secs_f64() / total;
            if v >= 1.0 {
                break;
            }
            if stopped() {
                return Err("stopped".into());
            }
            let v = v.powf(0.72);
            let e = v * v * v * (v * (6.0 * v - 15.0) + 10.0);
            let a = arc * (std::f64::consts::PI * e).sin();
            let q = ((x0 + dx * e - dy / d * a).round() as i32, (y0 + dy * e + dx / d * a).round() as i32);
            if q != last {
                last = q;
                self.place(q);
                let q = self.own();
                self.cmd(&format!("move {} {} {} 0", self.id, q.0, q.1))?;
            }
            std::thread::sleep(Duration::from_millis(4));
        }
        self.place((x, y));
        let o = self.own();
        self.ev(&format!("move {} {} {} 0", self.id, o.0, o.1))
    }
    fn down(&mut self, b: u32) -> Result<String, String> {
        self.arrow.end_typing();
        self.button = Some((b, self.pos));
        self.arrow.press(true);
        let o = self.own();
        self.ev(&format!("down {} {} {} {b}", self.id, o.0, o.1))
    }
    fn up(&mut self) -> Result<String, String> {
        let Some((b, _)) = self.button.take() else { return Ok("ok".into()) };
        self.arrow.press(false);
        let o = self.own();
        self.ev(&format!("up {} {} {} {b}", self.id, o.0, o.1))
    }
    pub fn click(&mut self, x: i32, y: i32, b: u32, times: i64) -> Result<String, String> {
        let mut r = self.go(x, y)?;
        // two separate clicks on one spot must not add up to a double click
        if let Some((t, p, o)) = self.clicked.take() {
            let gap = unsafe { windows_sys::Win32::UI::Input::KeyboardAndMouse::GetDoubleClickTime() } as u64 + 30;
            if o == b && (p.0 - x).abs() <= 4 && (p.1 - y).abs() <= 4 {
                nap(gap.saturating_sub(t.elapsed().as_millis() as u64))?;
            }
        }
        for i in 0..times {
            if i > 0 {
                nap(40)?;
            }
            let d = self.down(b)?;
            nap(30)?;
            r = self.up()?;
            if d != "ok" {
                return Ok(d);
            }
            self.clicked = Some((Instant::now(), (x, y), b));
        }
        Ok(r)
    }
    pub fn drag(&mut self, x: i32, y: i32, x2: i32, y2: i32) -> Result<String, String> {
        self.go(x, y)?;
        let d = self.down(0)?;
        if d != "ok" {
            self.up()?;
            return Ok(d);
        }
        nap(50)?;
        self.go(x2, y2)?;
        nap(50)?;
        self.up()
    }
    /// The button goes down at the first point, runs through all of them at an even speed and is let go at the last.
    pub fn path(&mut self, pts: &[(f64, f64)]) -> Result<String, String> {
        let at = |p: (f64, f64)| (p.0.round() as i32, p.1.round() as i32);
        let a = at(pts[0]);
        self.go(a.0, a.1)?;
        let d = self.down(0)?;
        if d != "ok" {
            self.up()?;
            return Ok(d);
        }
        nap(40)?;
        let mut marks = vec![0.0];
        for w in pts.windows(2) {
            marks.push(marks[marks.len() - 1] + (w[1].0 - w[0].0).hypot(w[1].1 - w[0].1));
        }
        let long = marks[marks.len() - 1];
        // 2.2 px a ms is about as fast as programs still draw a clean line
        let total = (long / 2200.0).clamp(0.12, 20.0);
        let (t0, mut last, mut k) = (Instant::now(), self.pos, 0);
        loop {
            if stopped() {
                return Err("stopped".into());
            }
            let s = (t0.elapsed().as_secs_f64() / total).min(1.0) * long;
            // no corner is skipped, however late this thread wakes up
            while k + 1 < marks.len() - 1 && marks[k + 1] <= s {
                k += 1;
                last = self.pass(at(pts[k]), last)?;
            }
            let (m, n) = (marks[k], marks[(k + 1).min(marks.len() - 1)]);
            let (p, q) = (pts[k], pts[(k + 1).min(pts.len() - 1)]);
            let f = if n > m { (s - m) / (n - m) } else { 1.0 };
            last = self.pass(at((p.0 + (q.0 - p.0) * f, p.1 + (q.1 - p.1) * f)), last)?;
            if s >= long {
                break;
            }
            std::thread::sleep(Duration::from_millis(4));
        }
        let o = self.own();
        self.ev(&format!("move {} {} {} 0", self.id, o.0, o.1))?;
        nap(40)?;
        self.up()
    }
    fn pass(&mut self, p: (i32, i32), last: (i32, i32)) -> Result<(i32, i32), String> {
        if p != last {
            self.place(p);
            let o = self.own();
            self.cmd(&format!("move {} {} {} 0", self.id, o.0, o.1))?;
        }
        Ok(p)
    }
    /// How often the human has clicked and typed in this program, and where last. None: an older layer that does not count.
    pub fn human(&mut self) -> Option<Human> {
        let s = self.cmd("human").ok()?;
        let n = |k: &str| field(&s, k).and_then(|v| v.parse::<i64>().ok());
        Some(Human { clicks: n("clicks=")?, keys: n("keys=")?, at: win::out_of_program(self.top, (n("x=")? as i32, n("y=")? as i32)) })
    }
    pub fn wheel(&mut self, x: i32, y: i32, n: i64) -> Result<String, String> {
        self.go(x, y)?;
        let o = self.own();
        self.ev(&format!("wheel {} {} {} {}", self.id, o.0, o.1, n * 120))
    }
    pub fn text(&mut self, t: &str) -> Result<String, String> {
        for c in t.encode_utf16() {
            if stopped() {
                return Err("stopped".into());
            }
            self.arrow.letter();
            let r = self.ev(&format!("ch {} {c}", self.id))?;
            if r != "ok" {
                return Ok(r);
            }
        }
        Ok("ok".into())
    }
    pub fn hold(&mut self, keys: &[u32]) -> Result<String, String> {
        for k in keys {
            self.keys.push(*k);
            let r = self.ev(&format!("kd {} {k}", self.id))?;
            if r != "ok" {
                return Ok(r);
            }
        }
        Ok("ok".into())
    }
    pub fn let_go(&mut self) -> Result<String, String> {
        let mut r = "ok".to_string();
        while let Some(k) = self.keys.pop() {
            r = self.ev(&format!("ku {} {k}", self.id))?;
        }
        Ok(r)
    }
    pub fn key(&mut self, keys: &[u32]) -> Result<String, String> {
        let a = self.hold(keys)?;
        let b = self.let_go()?;
        Ok(if a != "ok" { a } else { b })
    }
    /// After an interrupted action: a carried thing goes back to where it was picked up, then every button and key is let go.
    pub fn release(&mut self) {
        if let Some((b, p)) = self.button.take() {
            let back = p != self.pos;
            self.place(p);
            let p = self.own();
            if back {
                let _ = self.cmd(&format!("move {} {} {} 0", self.id, p.0, p.1));
                let _ = self.cmd(&format!("sync {} 200", self.id));
            }
            let _ = self.cmd(&format!("up {} {} {} {b}", self.id, p.0, p.1));
            let _ = self.cmd(&format!("sync {} 200", self.id));
            self.arrow.press(false);
        }
        while let Some(k) = self.keys.pop() {
            let _ = self.cmd(&format!("ku {} {k}", self.id));
            let _ = self.cmd(&format!("sync {} 200", self.id));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    /// Drives the hand through a window that has loaded the layer by itself, by lines from stdin:
    /// "go x y", "down", "up", "drag x y x2 y2", "text ...", "key enter", "wait ms". HANDS_LIVE = "pid window".
    #[test]
    #[ignore]
    fn live() {
        win::init();
        let v = std::env::var("HANDS_LIVE").unwrap();
        let (pid, top) = v.split_once(' ').map(|(a, b)| (a.parse().unwrap(), b.trim().parse().unwrap())).unwrap();
        let arrow = Arrow::new("Тест", 1);
        let mut h = Hand::new(77, pid, arrow.clone(), (win::rect(top).l + 200, win::rect(top).t + 170), top).unwrap();
        arrow.work_in(pid, 77, h.pipe.clone());
        for l in std::io::stdin().lines() {
            let l = l.unwrap();
            let (what, rest) = l.split_once(' ').unwrap_or((&l, ""));
            let n: Vec<i32> = rest.split(' ').filter_map(|v| v.parse().ok()).collect();
            let r = match what {
                "go" => h.go(n[0], n[1]),
                "down" => h.down(0),
                "up" => h.up(),
                "drag" => h.drag(n[0], n[1], n[2], n[3]),
                "text" => h.text(rest),
                "key" => h.key(&combo(rest).unwrap()),
                _ => nap(n[0] as u64).map(|_| "ok".into()),
            };
            eprintln!("{l}: {r:?}");
        }
    }
}
