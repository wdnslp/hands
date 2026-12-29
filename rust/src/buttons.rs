//! The buttons, fields and links of a program by number, read through Windows UI Automation (what screen readers use).
//! Only reading happens here: the clicks still go through the agent's own hand.
use crate::nap;
use crate::win::{hwnd, Rect, Wnd};
use std::cell::{Cell, RefCell};
use std::collections::{BTreeMap, HashMap};
use std::time::{Duration, Instant};
use windows::core::{Interface, BSTR};
use windows::Win32::Foundation::HWND;
use windows::Win32::System::Com::{CoCreateInstance, CoInitializeEx, CoTaskMemFree, CLSCTX_INPROC_SERVER, COINIT_MULTITHREADED};
use windows::Win32::System::Ole::SafeArrayDestroy;
use windows::Win32::UI::Accessibility::*;

const MOST: usize = 3000; // numbered things in one list
const LONG: usize = 160; // characters of one name or value
const DEEP: usize = 80;

const PROPS: [UIA_PROPERTY_ID; 18] = [
    UIA_ControlTypePropertyId, UIA_NamePropertyId, UIA_HelpTextPropertyId, UIA_BoundingRectanglePropertyId, UIA_IsOffscreenPropertyId, UIA_IsEnabledPropertyId, UIA_IsPasswordPropertyId,
    UIA_IsValuePatternAvailablePropertyId, UIA_ValueValuePropertyId, UIA_ValueIsReadOnlyPropertyId, UIA_IsTogglePatternAvailablePropertyId, UIA_ToggleToggleStatePropertyId,
    UIA_IsInvokePatternAvailablePropertyId, UIA_IsExpandCollapsePatternAvailablePropertyId, UIA_ExpandCollapseExpandCollapseStatePropertyId,
    UIA_IsSelectionItemPatternAvailablePropertyId, UIA_SelectionItemIsSelectedPropertyId, UIA_IsScrollItemPatternAvailablePropertyId,
];

type El = IUIAutomationElement;
struct Item {
    el: El,
    name: String,
    shown: String, // folded
    ready: bool,   // on the screen and not disabled
    kind: i32,
    at: Rect,
}
pub struct Buttons {
    auto: IUIAutomation,
    cache: IUIAutomationCacheRequest,
    items: BTreeMap<usize, Item>, // the last list
    known: Known,
    pages: usize, // things in the page at the last look: as many now means that its tree is complete
    empty: bool,  // a browser that has waited in vain for its page once does not wait so long again
    aimed: RefCell<Vec<(usize, Rect)>>, // what the hand went to since the last answer
    lit: Vec<Rect>,                     // and before that: it loses its highlight now
    pub scrolled: Cell<bool>,           // the last aim moved the page
    unseen: Option<Rect>,
    frame: Vec<Rect>,
    told: Option<Told>,
    pub stale: bool, // the model has seen a picture since then: the later changes count from the next action on
}
/// How everything looked when the model was last told of it.
#[derive(Default)]
struct Told {
    things: BTreeMap<usize, (String, Rect)>,
    texts: HashMap<String, Rect>,
}
pub struct Diff {
    pub text: String,
    pub news: usize,      // how many things and texts are new or different
    pub known: Vec<Rect>, // the places on the screen that the text accounts for
    pub dear: bool,       // more than allowed
}
/// A thing keeps its number from list to list, and no number is ever given to another thing.
#[derive(Default)]
struct Known {
    of: HashMap<Vec<i32>, usize>,
    last: usize,
}
impl Known {
    fn number(&mut self, auto: &IUIAutomation, e: &El) -> usize {
        let id = id(auto, e).unwrap_or_default();
        if let Some(n) = self.of.get(&id) {
            return *n;
        }
        self.last += 1;
        if !id.is_empty() {
            self.of.insert(id, self.last);
        }
        self.last
    }
}
fn id(auto: &IUIAutomation, e: &El) -> Option<Vec<i32>> {
    unsafe {
        let a = e.GetRuntimeId().ok()?;
        let mut p = std::ptr::null_mut();
        let n = auto.IntSafeArrayToNativeArray(a, &mut p);
        let _ = SafeArrayDestroy(a);
        let v = std::slice::from_raw_parts(p, n.ok()? as usize).to_vec();
        CoTaskMemFree(Some(p as _));
        Some(v)
    }
}

fn why(e: windows::core::Error) -> String {
    format!("the program does not tell its buttons ({}): work by the picture", e.message().trim())
}
fn flag(e: &El, id: UIA_PROPERTY_ID) -> bool {
    unsafe { e.GetCachedPropertyValueEx(id, true) }.ok().and_then(|v| bool::try_from(&v).ok()).unwrap_or(false)
}
fn number(e: &El, id: UIA_PROPERTY_ID) -> i32 {
    unsafe { e.GetCachedPropertyValueEx(id, true) }.ok().and_then(|v| i32::try_from(&v).ok()).unwrap_or(-1)
}
fn words(e: &El, id: UIA_PROPERTY_ID) -> String {
    clean(&unsafe { e.GetCachedPropertyValueEx(id, true) }.ok().and_then(|v| BSTR::try_from(&v).ok()).map(|b| b.to_string()).unwrap_or_default())
}
/// About how many tokens a text costs: short words, numbers and signs weigh more than prose, letters outside of ASCII more still.
pub fn price(s: &str) -> usize {
    let a = s.chars().filter(char::is_ascii).count();
    a / 3 + (s.chars().count() - a) / 2 + 1
}
/// One line, no invisible marks.
fn clean(s: &str) -> String {
    let s: String = s.chars().map(|c| if c.is_control() { ' ' } else { c }).filter(|c| !matches!(*c, '\u{200b}'..='\u{200f}' | '\u{202a}'..='\u{202e}' | '\u{fffc}' | '\u{feff}')).collect();
    s.split_whitespace().collect::<Vec<_>>().join(" ")
}
/// For comparing: small letters, and Cyrillic letters that look like Latin ones count as those (Excalidraw writes "Cтрелка" with a Latin C).
fn fold(s: &str) -> String {
    let pair = |c| "аaеeёeоoрpсcуyхxкkмmтtвbнhіiјjѕs".chars().collect::<Vec<_>>().chunks(2).find(|p| p[0] == c).map_or(c, |p| p[1]);
    s.to_lowercase().chars().map(|c| if c.is_ascii() { c } else { pair(c) }).collect()
}
/// How alike two folded names are, 0 to 1: shared pairs of letters.
fn alike(a: &str, b: &str) -> f64 {
    let two = |s: &str| s.chars().zip(s.chars().skip(1)).collect::<Vec<_>>();
    let (x, mut y) = (two(a), two(b));
    let all = (x.len() + y.len()).max(1) as f64;
    let same = x.iter().filter(|p| y.iter().position(|q| q == *p).map(|i| y.swap_remove(i)).is_some()).count();
    2.0 * same as f64 / all
}
/// A long text around the place that was looked for.
fn around(s: &str, find: &str, most: usize) -> String {
    let c: Vec<char> = s.chars().collect();
    if c.len() <= most {
        return s.into();
    }
    let hit = if find.is_empty() { 0 } else { fold(s).find(find).map_or(0, |b| fold(s)[..b].chars().count()) };
    let from = hit.saturating_sub(most / 2).min(c.len() - most);
    format!("{}{}{}", if from > 0 { "…" } else { "" }, c[from..from + most].iter().collect::<String>(), if from + most < c.len() { "…" } else { "" })
}
fn short(s: &str) -> String {
    if s.chars().count() > LONG { s.chars().take(LONG).chain(['…']).collect() } else { s.into() }
}
fn kids(e: &El) -> Vec<El> {
    let Ok(a) = (unsafe { e.GetCachedChildren() }) else { return vec![] };
    (0..unsafe { a.Length() }.unwrap_or(0)).filter_map(|i| unsafe { a.GetElement(i) }.ok()).collect()
}
fn kind(t: i32) -> &'static str {
    match t {
        50000 => "button", 50002 => "checkbox", 50003 => "list box", 50004 => "field", 50005 => "link", 50007 => "item", 50011 => "menu", 50013 => "option",
        50015 => "slider", 50016 => "number", 50019 => "tab", 50024 => "tree item", 50029 => "row", 50030 => "text area", 50031 => "button", 50035 => "column", _ => "thing",
    }
}

struct Line {
    n: usize, // 0: plain text
    text: String,
    away: bool,
    own: bool, // the browser's own buttons, the title bar
    keep: bool, // tabs and the address are worth telling all the same
    at: Rect,
}
impl Line {
    fn show(&self, find: &str, most: usize) -> String {
        if self.n == 0 { around(&self.text, find, most) } else { format!("#{} {}{}", self.n, self.text, if self.away { " (scrolled away)" } else { "" }) }
    }
}
/// What to put into a list.
pub struct Ask<'a> {
    pub find: &'a str,
    pub text: bool,
    pub most: usize, // tokens
}
struct Walk<'a> {
    auto: &'a IUIAutomation,
    known: &'a mut Known,
    unseen: Option<Rect>, // a window kept out of sight: Windows calls all of it off screen, what lies inside of it is not
    browser: bool, // this window belongs to one: its documents are pages
    lines: Vec<Line>,
    frame: Vec<Rect>, // title bars and what lies above a page: they light up and blink for reasons of their own
    items: BTreeMap<usize, Item>,
    seen: Vec<(i32, i32, i32, i32, i32, String)>,
    more: usize,
    pages: usize, // things inside web pages: none yet means the browser is still building its tree
}
impl Walk<'_> {
    fn visit(&mut self, e: &El, deep: usize, above: &str, web: bool, bar: bool) {
        let t = unsafe { e.CachedControlType() }.map_or(0, |t| t.0);
        if t == 50014 || deep > DEEP {
            return; // scroll bars: the wheel is there for that
        }
        let r = unsafe { e.CachedBoundingRectangle() }.unwrap_or_default();
        let off = unsafe { e.CachedIsOffscreen() }.is_ok_and(|b| b.as_bool()) && !within(self.unseen, r.left, r.top, r.right, r.bottom);
        let real = r.right > r.left && r.bottom > r.top;
        // what is scrolled away counts too, if it can be brought into view
        let shown = real && !off || off && web && real && flag(e, UIA_IsScrollItemPatternAvailablePropertyId);
        let mut name = clean(&unsafe { e.CachedName() }.map(|b| b.to_string()).unwrap_or_default());
        let page = self.browser && t == 50030;
        let web_before = web;
        let web = web || page;
        let bar = bar || t == 50037;
        let at = Rect { l: r.left, t: r.top, r: r.right, b: r.bottom };
        if page && real && !web_before {
            self.frame.push(Rect { l: at.l - 50, t: at.t - 400, r: at.r + 50, b: at.t - 17 });
            self.frame.push(Rect { l: at.r - 8, t: at.t, r: at.r + 20, b: at.b }); // the scroll bar
        } else if t == 50037 {
            self.frame.push(at);
        }
        let mut told = String::new();
        if shown && !page && deep > 0 {
            if web {
                self.pages += 1;
            }
            // in a page every bullet is an "item": those count only if something can be done with them
            let plain = kind(t) != "thing" && !(web && matches!(t, 50007 | 50029));
            let acts = plain || !matches!(t, 50032 | 50033 | 50037 | 50008 | 50018 | 50021 | 50010 | 50009 | 50020)
                && [UIA_IsInvokePatternAvailablePropertyId, UIA_IsTogglePatternAvailablePropertyId, UIA_IsExpandCollapsePatternAvailablePropertyId, UIA_IsSelectionItemPatternAvailablePropertyId].iter().any(|p| flag(e, *p));
            if acts {
                if name.is_empty() {
                    name = words(e, UIA_HelpTextPropertyId);
                }
                if name.is_empty() {
                    name = self.inner(e, 0);
                }
                // Windows 11 tells how much memory each browser tab takes, a little different every time
                if !web && t == 50019 && ["MB", "GB", "KB", "МБ", "ГБ", "КБ"].iter().any(|u| name.ends_with(u)) {
                    if let Some(i) = name.rfind(" – ").or_else(|| name.rfind(" - ")) {
                        name.truncate(i);
                    }
                }
                let secret = unsafe { e.CachedIsPassword() }.is_ok_and(|b| b.as_bool());
                let mut l = format!("{} \"{}\"", kind(t), short(&name));
                if secret {
                    l += " (password)";
                } else if matches!(t, 50003 | 50004 | 50015 | 50016) && flag(e, UIA_IsValuePatternAvailablePropertyId) {
                    l += &format!(" = \"{}\"", short(&words(e, UIA_ValueValuePropertyId)));
                }
                if flag(e, UIA_IsTogglePatternAvailablePropertyId) {
                    l += [" [ ]", " [x]", " [-]"].get(number(e, UIA_ToggleToggleStatePropertyId) as usize).unwrap_or(&"");
                } else if flag(e, UIA_IsSelectionItemPatternAvailablePropertyId) && flag(e, UIA_SelectionItemIsSelectedPropertyId) {
                    l += " [x]";
                } else if t == 50013 {
                    l += " [ ]";
                }
                if flag(e, UIA_IsExpandCollapsePatternAvailablePropertyId) && number(e, UIA_ExpandCollapseExpandCollapseStatePropertyId) == 1 {
                    l += " open";
                }
                if !unsafe { e.CachedIsEnabled() }.map_or(true, |b| b.as_bool()) {
                    l += " disabled";
                }
                if matches!(t, 50007 | 50029) {
                    let mut cells = vec![];
                    self.cells(e, &name, 0, &mut cells);
                    for c in cells {
                        l += &format!(" | {}", short(&c));
                    }
                }
                let key = (t, r.left, r.top, r.right, r.bottom, name.clone());
                // a dialog is told twice: by itself and inside its owner
                if !self.seen.contains(&key) {
                    self.seen.push(key);
                    if self.items.len() < MOST {
                        let n = self.known.number(self.auto, e);
                        self.items.insert(n, Item { el: e.clone(), name: raw(e), shown: fold(&name), ready: !off && unsafe { e.CachedIsEnabled() }.map_or(true, |b| b.as_bool()), kind: t, at });
                        self.lines.push(Line { n, text: l, away: off, own: bar || self.browser && !web, keep: matches!(t, 50019 | 50004), at });
                    } else {
                        self.more += 1;
                    }
                }
                told = name.clone();
            } else if t == 50020 && !name.is_empty() && !above.contains(&name) && self.lines.last().is_none_or(|q| q.text != name) && self.lines.len() < 2 * MOST {
                self.lines.push(Line { n: 0, text: name.clone(), away: off, own: self.browser && !web, keep: false, at });
            }
        }
        let above = if told.is_empty() { above } else { &told };
        let row = matches!(t, 50007 | 50029) && !told.is_empty();
        let all = kids(e);
        // links cut a sentence into pieces: a paragraph is told as a whole, its links keep their numbers
        let mut runs = if web && told.is_empty() { paragraphs(&all) } else { vec![] }.into_iter().peekable();
        for (i, k) in all.iter().enumerate() {
            while runs.next_if(|r| r.1 <= i).is_some() {}
            let run = runs.peek().filter(|r| r.0 <= i);
            if let Some((from, _, p, away, at)) = run {
                if *from == i && !above.contains(p.as_str()) && self.lines.len() < 2 * MOST {
                    self.lines.push(Line { n: 0, text: p.clone(), away: *away, own: false, keep: false, at: *at });
                }
            }
            if !(row && cell(k, above)) {
                self.visit(k, deep + 1, run.map_or(above, |r| r.2.as_str()), web, bar);
            }
        }
    }
    /// What the columns of a row say; they belong to its line.
    fn cells(&self, e: &El, name: &str, deep: usize, out: &mut Vec<String>) {
        for k in kids(e) {
            if cell(&k, name) {
                let v = words(&k, UIA_ValueValuePropertyId);
                if !v.is_empty() && v != name && out.len() < 8 {
                    out.push(v);
                }
            } else if deep < 2 {
                self.cells(&k, name, deep + 1, out);
            }
        }
    }
    /// The words inside a nameless button.
    fn inner(&self, e: &El, deep: usize) -> String {
        if deep > 4 {
            return String::new();
        }
        let mut v: Vec<String> = vec![];
        for k in kids(e) {
            let n = clean(&raw(&k));
            v.push(if n.is_empty() { self.inner(&k, deep + 1) } else { n });
        }
        v.retain(|s| !s.is_empty());
        v.truncate(6);
        v.join(" ")
    }
}
/// The words of a piece of a sentence: bare text, a link, something raised or marked. None for anything else.
fn piece(e: &El, deep: usize) -> Option<String> {
    let t = unsafe { e.CachedControlType() }.map_or(0, |t| t.0);
    let n = raw(e);
    match t {
        50020 | 50005 if !n.is_empty() => Some(n),
        50020 | 50005 | 50026 if deep < 4 => {
            let k = kids(e);
            if k.is_empty() { None } else { k.iter().map(|k| piece(k, deep + 1)).collect() }
        }
        _ => None,
    }
}
/// Neighbours that make up one paragraph: from, to, its text, scrolled away, its place. The page tells no paragraphs, so the gaps between the lines do.
fn paragraphs(all: &[El]) -> Vec<(usize, usize, String, bool, Rect)> {
    let mut out: Vec<(usize, usize, String, bool, Rect)> = vec![];
    let (mut line, mut bottom, mut top, mut bare) = (0, 0, 0, false);
    let mut run: Option<(usize, String, bool)> = None;
    let mut close = |run: &mut Option<(usize, String, bool)>, to: usize, bare: bool| {
        if let Some((from, s, away)) = run.take().filter(|r| bare && to - r.0 > 1) {
            let at = all[from..to].iter().filter_map(|e| unsafe { e.CachedBoundingRectangle() }.ok()).filter(|r| r.bottom > r.top).map(|r| Rect { l: r.left, t: r.top, r: r.right, b: r.bottom })
                .reduce(|a, r| Rect { l: a.l.min(r.l), t: a.t.min(r.t), r: a.r.max(r.r), b: a.b.max(r.b) }).unwrap_or_default();
            out.push((from, to, clean(&s), away, at));
        }
    };
    for (i, e) in all.iter().enumerate() {
        let r = unsafe { e.CachedBoundingRectangle() }.unwrap_or_default();
        let Some(p) = piece(e, 0).filter(|_| r.bottom > r.top) else {
            close(&mut run, i, bare);
            continue;
        };
        let h = r.bottom - r.top;
        if run.is_some() && (r.top - bottom > line.min(h) * 6 / 10 || r.bottom < top) {
            close(&mut run, i, bare);
        }
        let words = unsafe { e.CachedControlType() }.is_ok_and(|t| t.0 == 50020);
        match &mut run {
            Some((_, s, away)) => {
                s.push_str(&p);
                *away &= unsafe { e.CachedIsOffscreen() }.is_ok_and(|b| b.as_bool());
                (line, bottom, bare) = (line.min(h), bottom.max(r.bottom), bare || words);
            }
            None => {
                run = Some((i, p, unsafe { e.CachedIsOffscreen() }.is_ok_and(|b| b.as_bool())));
                (line, bottom, top, bare) = (h, r.bottom, r.top, words);
            }
        }
    }
    close(&mut run, all.len(), bare);
    out
}
/// A column of a row that is only there to be read, or repeats the name of the row.
fn cell(e: &El, row: &str) -> bool {
    unsafe { e.CachedControlType() }.is_ok_and(|t| t.0 == 50004) && flag(e, UIA_IsValuePatternAvailablePropertyId)
        && (flag(e, UIA_ValueIsReadOnlyPropertyId) || words(e, UIA_ValueValuePropertyId) == row)
}
/// The middle lies inside of this window.
fn within(w: Option<Rect>, l: i32, t: i32, r: i32, b: i32) -> bool {
    w.is_some_and(|w| r > l && b > t && (l + r) / 2 > w.l && (l + r) / 2 < w.r && (t + b) / 2 > w.t && (t + b) / 2 < w.b)
}
fn raw(e: &El) -> String {
    unsafe { e.CachedName() }.map(|b| b.to_string()).unwrap_or_default()
}

const NONE: &str = "This program tells of no buttons (it draws everything itself): work by the picture.";
const HINT: &str = "more, mostly scrolled away: buttons with find=\"text\", or all=true";
pub const ALL: usize = 6000; // tokens of a list with all=true
const FOUND: usize = 700; // and of a search
/// As much as the price allows: what is scrolled away goes first, then the end of the list.
fn fit(mut l: Vec<Line>, find: &str, most: usize, more: usize, hint: &str) -> String {
    let cost = |l: &Line| price(&l.show(find, 600));
    let was = l.len();
    // a few things below the edge are worth telling, a long page is not
    if most < ALL && (l.iter().map(cost).sum::<usize>() > most || l.iter().filter(|l| l.away).map(cost).sum::<usize>() > 150) {
        l.retain(|l| !l.away);
    }
    let mut sum = 0;
    l.retain(|l| {
        sum += cost(l);
        sum <= most
    });
    let left = was - l.len() + more;
    let mut t = l.iter().map(|l| l.show(find, 600)).collect::<Vec<_>>().join("\n");
    if left > 0 {
        t += &format!("\n({left} {hint})");
    }
    t
}

impl Buttons {
    /// One agent after another: Windows refuses at times when several threads start this at once.
    pub fn new() -> Result<Buttons, String> {
        static ONE: std::sync::Mutex<()> = std::sync::Mutex::new(());
        let _one = ONE.lock().unwrap_or_else(|e| e.into_inner());
        for _ in 0..4 {
            if let Ok(b) = Buttons::start() {
                return Ok(b);
            }
            nap(150)?;
        }
        Buttons::start()
    }
    fn start() -> Result<Buttons, String> {
        unsafe {
            let _ = CoInitializeEx(None, COINIT_MULTITHREADED); // this thread belongs to one agent and lives as long as its server
            let auto: IUIAutomation = CoCreateInstance(&CUIAutomation8, None, CLSCTX_INPROC_SERVER).map_err(why)?;
            if let Ok(a) = auto.cast::<IUIAutomation2>() {
                let _ = a.SetConnectionTimeout(2000);
                let _ = a.SetTransactionTimeout(6000);
            }
            let cache = auto.CreateCacheRequest().map_err(why)?;
            for p in PROPS {
                cache.AddProperty(p).map_err(why)?;
            }
            cache.SetTreeScope(TreeScope_Subtree).map_err(why)?;
            cache.SetTreeFilter(&auto.ControlViewCondition().map_err(why)?).map_err(why)?;
            Ok(Buttons { auto, cache, items: BTreeMap::new(), known: Known::default(), pages: 0, empty: false, aimed: Default::default(), lit: vec![], scrolled: Cell::new(false), unseen: None, frame: vec![], told: None, stale: false })
        }
    }
    /// The list for these windows, the topmost first.
    pub fn list(&mut self, parts: &[Wnd], ask: &Ask) -> Result<String, String> {
        let find = fold(ask.find.trim());
        let (mut lines, more) = self.walk(parts)?;
        // after a search the later changes are told against this moment, not as one whole list
        if find.is_empty() || self.told.is_none() || self.stale {
            self.tell(&lines);
        }
        if !find.is_empty() {
            lines.retain(|l| fold(&l.text).contains(&find));
            lines.iter_mut().for_each(|l| l.away = l.away && l.n > 0);
            if lines.is_empty() {
                return Ok(format!("nothing here contains \"{}\", neither buttons nor text.{}", ask.find.trim(), self.near(&find)));
            }
            return Ok(fit(lines, &find, if ask.most < ALL { ask.most.min(FOUND) } else { ALL }, 0, "more places with this text left out: take a longer piece of it"));
        }
        if lines.iter().all(|l| l.own && !l.keep) {
            return Ok(NONE.into());
        }
        let was = lines.len();
        if ask.most < ALL {
            lines.retain(|l| !l.own || l.keep);
        }
        let own = was - lines.len();
        lines.retain(|l| ask.text || l.n > 0);
        let mut t = fit(lines, "", ask.most, more, HINT);
        if own > 0 {
            t += &format!("\n(and {own} of the window itself, such as back or close: at=\"=name\" or find works for them too)");
        }
        Ok(t)
    }
    fn tell(&mut self, lines: &[Line]) {
        let mut t = Told::default();
        for l in lines {
            if l.n > 0 { t.things.insert(l.n, (l.text.clone(), l.at)); } else { t.texts.insert(l.text.clone(), l.at); }
        }
        self.told = Some(t);
        self.stale = false;
        let a = self.aimed.take();
        self.light(&a);
    }
    /// The last few places it used: a highlight may still come or go there.
    fn light(&mut self, a: &[(usize, Rect)]) {
        self.lit.extend(a.iter().map(|a| a.1));
        let n = self.lit.len().saturating_sub(6);
        self.lit.drain(..n);
    }
    /// From here on changes are told against how it is now.
    pub fn mark(&mut self, parts: &[Wnd]) -> Result<(), String> {
        let (lines, _) = self.walk(parts)?;
        self.tell(&lines);
        Ok(())
    }
    /// Only what is new, different or gone since the model was last told, plain text included: that is where errors are written.
    /// None: the program tells of nothing.
    pub fn changes(&mut self, parts: &[Wnd], most: usize) -> Result<Option<Diff>, String> {
        let aimed = self.aimed.take();
        let (lines, _) = self.walk(parts)?;
        if lines.iter().all(|l| l.own && !l.keep) {
            return Ok(None);
        }
        let was = self.told.take().unwrap_or_default();
        self.tell(&lines);
        let now = self.told.as_ref().unwrap();
        let mut known: Vec<Rect> = self.lit.iter().chain(&self.frame).copied().chain(aimed.iter().map(|a| a.1)).collect();
        let gone: Vec<usize> = was.things.keys().filter(|n| !now.things.contains_key(n)).copied().collect();
        known.extend(gone.iter().map(|n| was.things[n].1));
        known.extend(was.texts.iter().filter(|(t, _)| !now.texts.contains_key(*t)).map(|(_, r)| *r));
        let (mut new, mut away) = (vec![], 0);
        for l in lines {
            let old = if l.n > 0 { was.things.get(&l.n).map(|o| (o.0 == l.text, o.1)) } else { was.texts.get(&l.text).map(|r| (true, *r)) };
            // the state of what it has just used is told in any case: a picture in between may have shown another one
            let used = (l.text.contains(" [") || l.text.contains(" = ")) && aimed.iter().any(|a| a.0 == l.n);
            if let Some((_, r)) = old.filter(|o| o.1 != l.at) {
                known.extend([r, l.at]); // it only moved
            }
            if used || !old.is_some_and(|o| o.0) {
                known.push(l.at);
                if l.away { away += 1 } else { new.push(l) }
            }
        }
        // single letters and counters come after what can be used
        new.sort_by_key(|l| l.n == 0);
        let news = new.len();
        let dear = new.iter().map(|l| price(&l.show("", 600))).sum::<usize>() > most;
        let mut out: Vec<String> = vec![];
        if news > 0 && !dear {
            out.push(format!("Now:\n{}", new.iter().map(|l| l.show("", 600)).collect::<Vec<_>>().join("\n")));
        }
        if away > 0 {
            out.push(format!("({away} more changed out of view)"));
        }
        if !gone.is_empty() {
            out.push(if gone.len() > 5 { format!("Gone: {} things.", gone.len()) } else { format!("Gone: {}", gone.iter().map(|n| format!("#{n}")).collect::<Vec<_>>().join(" ")) });
        }
        let lost: Vec<&str> = was.texts.iter().filter(|(t, r)| r.w() > 0 && !now.texts.contains_key(*t)).map(|(t, _)| t.as_str()).collect();
        if let [t] = lost[..] {
            out.push(format!("No longer there: \"{}\"", short(t)));
        }
        self.light(&aimed);
        Ok(Some(Diff { text: out.join("\n"), news, known, dear }))
    }
    /// The number of the only thing called so. loose: a part of the name will do, then its whole name comes back too.
    pub fn called(&mut self, parts: &[Wnd], name: &str, loose: bool) -> Result<(usize, Option<String>), String> {
        let want = fold(name.trim());
        if want.is_empty() {
            return Err("the name after = is missing".into());
        }
        let (lines, _) = self.walk(parts)?;
        if self.told.is_none() || self.stale {
            self.tell(&lines);
        }
        let mut hits: Vec<(usize, bool)> = self.items.iter().filter(|(_, i)| if loose { i.shown.contains(&want) } else { i.shown == want }).map(|(n, i)| (*n, i.ready)).collect();
        if hits.iter().any(|h| h.1) {
            hits.retain(|h| h.1);
        }
        // of twins the one in sight counts; two that lie upon each other are one thing
        if hits.len() > 1 {
            let seen: Vec<_> = hits.iter().copied().filter(|h| parts.iter().any(|p| { let (r, q) = (crate::win::rect(*p), self.items[&h.0].at); let (x, y) = ((q.l + q.r) / 2, (q.t + q.b) / 2); q.w() > 3 && q.h() > 3 && x >= r.l && x < r.r && y >= r.t && y < r.b })).collect();
            if !seen.is_empty() {
                hits = seen;
            }
            let a = self.items[&hits[0].0].at;
            if hits.iter().all(|h| { let b = self.items[&h.0].at; let (w, k) = (a.r.min(b.r) - a.l.max(b.l), a.b.min(b.b) - a.t.max(b.t)); w > 0 && k > 0 && (w * k) as i64 * 10 >= 8 * (a.w() as i64 * a.h() as i64).max(b.w() as i64 * b.h() as i64) }) {
                hits.sort_by_key(|h| self.items[&h.0].kind != 50004);
                hits.truncate(1);
            }
        }
        match hits[..] {
            [(n, _)] => Ok((n, loose.then(|| clean(&self.items[&n].name)))),
            [] => Err(format!("nothing is called \"{name}\" here.{}", self.near(&want))),
            _ => {
                let l: Vec<String> = hits.iter().take(8).filter_map(|h| lines.iter().find(|l| l.n == h.0)).map(|l| l.show("", 600)).collect();
                Err(format!("{} things are called \"{name}\", take one by number: {}", hits.len(), l.join("; ")))
            }
        }
    }
    /// What the last list has instead: the most alike names, or else the first ones on the screen.
    pub fn near(&self, want: &str) -> String {
        let want = fold(want);
        let mut v: Vec<(f64, usize, &Item)> = self.items.iter().filter(|(_, i)| i.ready && !i.shown.is_empty() && i.shown.chars().count() < 60).map(|(n, i)| (alike(&want, &i.shown), *n, i)).collect();
        let some = v.iter().any(|x| x.0 > 0.4);
        if some {
            v.retain(|x| x.0 > 0.4);
            v.sort_by(|a, b| b.0.total_cmp(&a.0));
        }
        let l: Vec<String> = v.iter().take(if some { 5 } else { 30 }).map(|(_, n, i)| format!("#{n} \"{}\"", clean(if i.name.is_empty() { &i.shown } else { &i.name }))).collect();
        if l.is_empty() { String::new() } else { format!(" {}: {}", if some { "Alike" } else { "There are" }, l.join(", ")) }
    }
    /// Is there anything called so, or a text with this in it? What stands in a field does not count: it may just have been typed.
    pub fn has(&mut self, parts: &[Wnd], text: &str) -> Result<bool, String> {
        let (want, (lines, _)) = (fold(text.trim()), self.walk(parts)?);
        Ok(self.items.values().any(|i| i.shown.contains(&want)) || lines.iter().any(|l| l.n == 0 && fold(&l.text).contains(&want)))
    }
    fn walk(&mut self, parts: &[Wnd]) -> Result<(Vec<Line>, usize), String> {
        let old = std::mem::take(&mut self.items);
        let first = self.known.last;
        let end = Instant::now() + Duration::from_millis(4000);
        let (mut before, mut round) = (self.pages, 0);
        loop {
            let mut w = Walk { auto: &self.auto, known: &mut self.known, unseen: None, browser: false, lines: vec![], frame: vec![], items: BTreeMap::new(), seen: vec![], more: 0, pages: 0 };
            let (mut bad, mut web) = (None, false);
            for p in parts {
                w.browser = ["Chrome_WidgetWin", "MozillaWindowClass"].iter().any(|c| crate::win::class(*p).starts_with(c));
                web |= w.browser;
                w.unseen = (!w.browser && crate::win::hidden(*p)).then(|| crate::win::rect(*p));
                self.unseen = w.unseen;
                let (from, page) = (w.lines.len(), w.pages);
                let root = unsafe { self.auto.ElementFromHandle(HWND(hwnd(*p) as _)).and_then(|e| e.BuildUpdatedCache(&self.cache)) };
                match root {
                    Ok(e) => w.visit(&e, 0, "", false, false),
                    Err(e) => bad = Some(e), // a menu may have closed meanwhile
                }
                if w.unseen.is_some() {
                    // Windows leaves out what is inside of a window kept from the screen, but answers for each of its parts
                    for c in crate::win::children(*p) {
                        if let Ok(e) = unsafe { self.auto.ElementFromHandle(HWND(hwnd(c) as _)).and_then(|e| e.BuildUpdatedCache(&self.cache)) } {
                            w.visit(&e, 1, "", false, false);
                        }
                    }
                }
                if w.browser && w.pages == page {
                    w.lines[from..].iter_mut().for_each(|l| l.own = false); // a menu of the browser, not the frame around a page
                }
            }
            // a browser starts to build the tree of its page only when first asked, and hands it over in pieces
            round += 1;
            let more = match w.pages {
                0 => !self.empty || round < 2,
                n => n.abs_diff(before) * 50 > before && (self.pages == 0 || round < 3),
            };
            if web && more && Instant::now() < end {
                before = w.pages;
                nap(120)?;
                continue;
            }
            if w.items.is_empty() && w.lines.is_empty() {
                if let Some(e) = bad {
                    if Instant::now() < end {
                        nap(200)?; // several agents asking a browser at once for the first time
                        continue;
                    }
                    return Err(why(e));
                }
            }
            let (mut lines, more, pages, mut items) = (w.lines, w.more, w.pages, w.items);
            self.empty = web && pages == 0;
            self.frame = w.frame;
            self.pages = pages;
            // pages often draw a thing anew that is the same for the eye: then it keeps its number too
            let lost: Vec<(usize, &Item)> = old.iter().filter(|(n, _)| !items.contains_key(n)).map(|(n, i)| (*n, i)).collect();
            let mut same: BTreeMap<usize, usize> = BTreeMap::new();
            if !lost.is_empty() {
                for (n, i) in items.range(first + 1..) {
                    let twin = lost.iter().find(|(m, o)| o.kind == i.kind && o.shown == i.shown && (o.at.l - i.at.l).abs() <= 8 && (o.at.t - i.at.t).abs() <= 8 && !same.values().any(|v| v == m));
                    if let Some((m, _)) = twin {
                        same.insert(*n, *m);
                    }
                }
            }
            if !same.is_empty() {
                lines.iter_mut().for_each(|l| l.n = *same.get(&l.n).unwrap_or(&l.n));
                items = items.into_iter().map(|(n, i)| (*same.get(&n).unwrap_or(&n), i)).collect();
                self.known.of.values_mut().for_each(|v| *v = *same.get(v).unwrap_or(v));
            }
            self.items = items;
            return Ok((lines, more));
        }
    }
    pub fn forget(&mut self) {
        self.items.clear();
        self.told = None;
        self.pages = 0;
        self.empty = false;
    }
    /// Where number n is right now, on the screen; what is scrolled away is brought into view first.
    /// rest waits until the picture stands still: while a page glides, its tree still tells old places.
    pub fn place(&self, n: usize, rest: impl FnOnce() -> Result<(), String>) -> Result<Rect, String> {
        let old = |t: &str| format!("#{n} {t}: call buttons again");
        let i = self.items.get(&n).ok_or_else(|| old("is not in the last list"))?;
        let gone = |_| old("is not there any more");
        unsafe {
            // lists reuse their rows for other things; but Play that is Pause now, or a counter, stays where it was
            if i.el.CurrentName().map_err(gone)?.to_string() != i.name {
                let r = i.el.CurrentBoundingRectangle().map_err(gone)?;
                if matches!(i.kind, 50007 | 50024 | 50029) || (r.left - i.at.l).abs() > 6 || (r.top - i.at.t).abs() > 6 {
                    return Err(old("has another name now"));
                }
            }
            let get = || -> Result<(Rect, bool), String> {
                let r = i.el.CurrentBoundingRectangle().map_err(gone)?;
                Ok((Rect { l: r.left, t: r.top, r: r.right, b: r.bottom }, i.el.CurrentIsOffscreen().is_ok_and(|b| b.as_bool()) && !within(self.unseen, r.left, r.top, r.right, r.bottom)))
            };
            let (mut r, mut off) = get()?;
            if off || r.w() < 1 || r.h() < 1 {
                if let Ok(s) = i.el.GetCurrentPatternAs::<IUIAutomationScrollItemPattern>(UIA_ScrollItemPatternId) {
                    let _ = s.ScrollIntoView();
                }
                self.scrolled.set(true);
                rest()?;
                // Edge tells the last few pixels of a glide up to half a second late
                let end = Instant::now() + Duration::from_millis(3000);
                let mut same = 0;
                while Instant::now() < end && same < 12 {
                    nap(50)?;
                    let (q, o) = get()?;
                    same = if !o && (q.l, q.t) == (r.l, r.t) { same + 1 } else { 0 };
                    (r, off) = (q, o);
                }
            }
            if off || r.w() < 1 || r.h() < 1 {
                return Err(old("cannot be seen now"));
            }
            if !i.el.CurrentIsEnabled().map_or(true, |b| b.as_bool()) {
                return Err(format!("#{n} is disabled now"));
            }
            self.aimed.borrow_mut().push((n, r));
            // the middle of a link that runs over two lines may lie beside it; its last line always starts in the lower left corner
            if i.kind == 50005 && r.h() > 26 && kids(&i.el).iter().all(|k| k.CachedControlType().is_ok_and(|t| t.0 == 50020)) {
                return Ok(Rect { l: r.l, t: r.b - 16, r: r.l + 12.min(r.w()), b: r.b });
            }
            // a styled checkbox hides the real one, a dot, behind its label
            if r.w() < 5 || r.h() < 5 {
                if let Ok(q) = i.el.CurrentLabeledBy().and_then(|l| l.CurrentBoundingRectangle()) {
                    if q.right - q.left > 4 && q.bottom - q.top > 4 {
                        return Ok(Rect { l: q.left, t: q.top, r: q.right, b: q.bottom });
                    }
                }
            }
            Ok(r)
        }
    }
}
