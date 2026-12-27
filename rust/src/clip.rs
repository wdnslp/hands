//! The agent's own clipboard. The layer inside the programs keeps it apart from the human's; its contents lie in shared memory:
//! a small head with the number of the last copy, and one block for each copy. This side keeps the last block alive.
use crate::win::wide;
use std::sync::atomic::{AtomicI32, Ordering::SeqCst};
use std::time::{Duration, Instant};
use windows_sys::Win32::Foundation::*;
use windows_sys::Win32::System::Memory::*;

const UNICODE: u32 = 13;

struct Map {
    h: HANDLE,
    p: *mut u8,
}
impl Map {
    fn make(name: &str, size: usize) -> Result<Map, String> {
        unsafe {
            let h = CreateFileMappingW(INVALID_HANDLE_VALUE, std::ptr::null(), PAGE_READWRITE, (size as u64 >> 32) as u32, size as u32, wide(name).as_ptr());
            Map::view(h, FILE_MAP_WRITE | FILE_MAP_READ).ok_or("no shared memory for the clipboard".into())
        }
    }
    fn open(name: &str) -> Option<Map> {
        unsafe { Map::view(OpenFileMappingW(FILE_MAP_READ, 0, wide(name).as_ptr()), FILE_MAP_READ) }
    }
    unsafe fn view(h: HANDLE, how: u32) -> Option<Map> {
        if h.is_null() {
            return None;
        }
        let p = MapViewOfFile(h, how, 0, 0, 0).Value as *mut u8;
        if p.is_null() {
            CloseHandle(h);
            return None;
        }
        Some(Map { h, p })
    }
    fn size(&self) -> usize {
        let mut i = MEMORY_BASIC_INFORMATION::default();
        unsafe { VirtualQuery(self.p as _, &mut i, size_of::<MEMORY_BASIC_INFORMATION>()) };
        i.RegionSize
    }
    fn bytes(&self) -> &[u8] {
        unsafe { std::slice::from_raw_parts(self.p, self.size()) }
    }
}
impl Drop for Map {
    fn drop(&mut self) {
        unsafe {
            UnmapViewOfFile(MEMORY_MAPPED_VIEW_ADDRESS { Value: self.p as _ });
            CloseHandle(self.h);
        }
    }
}

pub struct Clip {
    slot: u32,
    head: Map,
    held: Option<(i32, Map)>,
    read: i32, // the copy that has been read last
}
impl Clip {
    /// A new server starts with an empty clipboard, even if an earlier one had the same number.
    pub fn new(slot: u32) -> Result<Clip, String> {
        let c = Clip { slot, head: Map::make(&format!("Local\\HandsClip-{slot}"), 64)?, held: None, read: -1 };
        c.cell(0).fetch_add(1, SeqCst);
        Ok(c)
    }
    fn cell(&self, i: usize) -> &AtomicI32 {
        unsafe { &*(self.head.p as *const AtomicI32).add(i) }
    }
    fn name(&self, n: i32) -> String {
        format!("Local\\HandsClip-{}-{n}", self.slot)
    }
    /// Called after every action: a fresh copy must outlive the program it was made in.
    pub fn keep(&mut self) {
        let n = self.cell(1).load(SeqCst);
        if n == self.cell(0).load(SeqCst) && self.held.as_ref().is_none_or(|h| h.0 != n) {
            self.held = Map::open(&self.name(n)).map(|m| (n, m));
        }
    }
    /// The human's clipboard is seen again until the agent copies something.
    pub fn forget(&mut self) {
        self.cell(0).fetch_add(1, SeqCst);
        self.held = None;
    }
    pub fn write(&mut self, t: &str) -> Result<(), String> {
        let w: Vec<u8> = t.replace("\r\n", "\n").replace('\n', "\r\n").encode_utf16().chain([0]).flat_map(u16::to_le_bytes).collect();
        let n = self.cell(0).load(SeqCst) + 1;
        let m = Map::make(&self.name(n), 24 + w.len())?;
        unsafe {
            (m.p as *mut u32).write(1);
            (m.p.add(8) as *mut u32).write(UNICODE);
            (m.p.add(16) as *mut u64).write(w.len() as u64);
            std::ptr::copy_nonoverlapping(w.as_ptr(), m.p.add(24), w.len());
        }
        self.held = Some((n, m));
        self.cell(1).store(n, SeqCst);
        self.cell(0).store(n, SeqCst);
        Ok(())
    }
    /// The number of the last copy.
    pub fn count(&self) -> i32 {
        self.cell(0).load(SeqCst)
    }
    /// The contents, with a word if they are the same copy as at the last reading: a copy that silently failed shows itself this way.
    pub fn news(&mut self) -> Option<String> {
        let t = self.read()?;
        let n = self.count();
        let old = std::mem::replace(&mut self.read, n) == n;
        Some(if old { format!("{t}\n(the same copy as at your last read: nothing has been copied since)") } else { t })
    }
    /// The text in it, or what else is there. None: the agent has copied nothing.
    pub fn read(&mut self) -> Option<String> {
        let end = Instant::now() + Duration::from_millis(800);
        while self.cell(1).load(SeqCst) != self.cell(0).load(SeqCst) && Instant::now() < end {
            std::thread::sleep(Duration::from_millis(20));
        }
        self.keep();
        let n = self.cell(0).load(SeqCst);
        let b = self.held.as_ref().filter(|h| h.0 == n)?.1.bytes();
        let (d, q) = (|o: usize| u32::from_le_bytes(b[o..o + 4].try_into().unwrap()), |o: usize| u64::from_le_bytes(b[o..o + 8].try_into().unwrap()) as usize);
        let (mut o, mut others) = (8, vec![]);
        for _ in 0..d(0) {
            let (f, len) = (d(o), q(o + 8));
            let v = b.get(o + 16..(o + 16).checked_add(len)?)?;
            if f == UNICODE {
                let u: Vec<u16> = v.chunks_exact(2).map(|c| u16::from_le_bytes([c[0], c[1]])).take_while(|c| *c != 0).collect();
                return Some(String::from_utf16_lossy(&u));
            }
            others.push(match f {
                8 | 17 => "a picture",
                15 => "files",
                _ => "other data",
            });
            o += 16 + len.div_ceil(16) * 16;
        }
        others.sort();
        others.dedup();
        Some(format!("(no text, but {})", if others.is_empty() { "something only its own program understands".into() } else { others.join(" and ") }))
    }
}
