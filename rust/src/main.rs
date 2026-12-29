//! MCP server over stdio. The main thread only reads and answers small questions; every agent (the argument "agent") has a worker thread
//! with its own cursor, window and clipboard, so agents of one session work at the same time, and a closed stdin or a cancelled call is noticed in the middle of an action and nothing stays pressed.
#![recursion_limit = "256"]
mod arrow;
mod buttons;
mod clip;
mod hand;
mod tools;
mod view;
mod win;

use serde_json::{json, Value};
use std::io::{BufRead, Write};
use std::sync::atomic::{AtomicBool, Ordering::SeqCst};
use std::collections::HashMap;
use std::sync::{mpsc, Arc, Mutex};
use std::time::{Duration, Instant};

static QUIT: AtomicBool = AtomicBool::new(false);
static CALLS: Mutex<Calls> = Mutex::new(Calls { running: Vec::new(), dropped: Vec::new() });
struct Calls {
    running: Vec<(Value, Arc<AtomicBool>)>, // one for each agent at most
    dropped: Vec<Value>,                    // cancelled before they started
}
thread_local!(static CANCEL: Arc<AtomicBool> = Arc::new(AtomicBool::new(false)));

/// True when the running action of this thread has to let go of everything and end.
pub fn stopped() -> bool {
    QUIT.load(SeqCst) || CANCEL.with(|c| c.load(SeqCst))
}

/// Sleep that ends early with an error when the action is stopped.
pub fn nap(ms: u64) -> Result<(), String> {
    let end = Instant::now() + Duration::from_millis(ms);
    loop {
        if stopped() {
            return Err("stopped".into());
        }
        let left = end.saturating_duration_since(Instant::now());
        if left.is_zero() {
            return Ok(());
        }
        std::thread::sleep(left.min(Duration::from_millis(20)));
    }
}

fn send(v: &Value) {
    let mut s = v.to_string();
    s.push('\n');
    let mut o = std::io::stdout().lock();
    if o.write_all(s.as_bytes()).and_then(|_| o.flush()).is_err() {
        QUIT.store(true, SeqCst);
    }
}
fn answer(id: &Value, result: Value) {
    send(&json!({"jsonrpc": "2.0", "id": id, "result": result}));
}
fn refuse(id: &Value, code: i32, text: &str) {
    send(&json!({"jsonrpc": "2.0", "id": id, "error": {"code": code, "message": text}}));
}

type Job = (Value, String, Value);
const IDLE: Duration = Duration::from_secs(20 * 60); // a subagent that says nothing for so long has finished: its cursor goes

fn worker(who: String, rx: mpsc::Receiver<Job>) {
    let mut agent = tools::Agent::of(&who);
    let cancel = CANCEL.with(|c| c.clone());
    loop {
        let (id, name, args) = match rx.recv_timeout(if who.is_empty() { Duration::from_secs(1 << 30) } else { IDLE }) {
            Ok(j) => j,
            Err(mpsc::RecvTimeoutError::Timeout) => {
                agent.leave();
                continue;
            }
            Err(_) => break,
        };
        {
            let mut c = CALLS.lock().unwrap();
            if let Some(i) = c.dropped.iter().position(|d| *d == id) {
                c.dropped.remove(i);
                continue;
            }
            cancel.store(false, SeqCst);
            c.running.push((id.clone(), cancel.clone()));
        }
        if QUIT.load(SeqCst) {
            break;
        }
        let r = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| agent.call(&name, &args)))
            .unwrap_or_else(|_| Err("internal error in hands.exe".into()));
        agent.release(); // whatever happened, no button or key stays down
        let dropped = {
            let mut c = CALLS.lock().unwrap();
            c.running.retain(|r| r.0 != id);
            cancel.load(SeqCst)
        };
        if dropped || QUIT.load(SeqCst) {
            continue; // nobody waits for this answer any more
        }
        match r {
            Ok(content) => answer(&id, json!({"content": content, "isError": false})),
            Err(e) => answer(&id, json!({"content": [{"type": "text", "text": e}], "isError": true})),
        }
    }
}

const VERSIONS: [&str; 4] = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"];

/// The workers, each made when its agent first calls.
struct Team {
    all: HashMap<String, mpsc::Sender<Job>>,
    gone: mpsc::Sender<()>,
}
impl Team {
    fn give(&mut self, who: String, j: Job) {
        let gone = &self.gone;
        let tx = self.all.entry(who.clone()).or_insert_with(|| {
            let ((tx, rx), gone) = (mpsc::channel(), gone.clone());
            std::thread::spawn(move || {
                worker(who, rx);
                drop(gone);
            });
            tx
        });
        let _ = tx.send(j);
    }
}

fn handle(m: Value, team: &mut Team) {
    let (id, method, p) = (m.get("id").cloned(), m["method"].as_str().unwrap_or("").to_string(), &m["params"]);
    let Some(id) = id else {
        if method == "notifications/cancelled" {
            let mut c = CALLS.lock().unwrap();
            let who = p["requestId"].clone();
            if let Some(r) = c.running.iter().find(|r| r.0 == who) {
                r.1.store(true, SeqCst);
            } else if c.dropped.len() < 64 {
                c.dropped.push(who);
            }
        }
        return;
    };
    match method.as_str() {
        "initialize" => {
            let want = p["protocolVersion"].as_str().unwrap_or("");
            let v = VERSIONS.iter().find(|v| **v == want).unwrap_or(&VERSIONS[0]);
            answer(&id, json!({"protocolVersion": v, "capabilities": {"tools": {"listChanged": false}},
                "serverInfo": {"name": "hands", "version": env!("CARGO_PKG_VERSION")}, "instructions": tools::INSTRUCTIONS}));
        }
        "ping" => answer(&id, json!({})),
        "tools/list" => answer(&id, json!({"tools": tools::list()})),
        "tools/call" => {
            let args = if p["arguments"].is_object() { p["arguments"].clone() } else { json!({}) };
            let who = args["agent"].as_str().unwrap_or("").trim().chars().take(24).collect();
            team.give(who, (id, p["name"].as_str().unwrap_or("").to_string(), args));
        }
        "" => {} // an answer to something we never asked
        _ => refuse(&id, -32601, "method not found"), // at once: newer clients probe with server/discover first
    }
}

/// Ctrl+C or a closing console: give the worker a moment to let go.
unsafe extern "system" fn on_console(_: u32) -> i32 {
    QUIT.store(true, SeqCst);
    std::thread::sleep(Duration::from_millis(1500));
    0
}

fn main() {
    win::init();
    unsafe { windows_sys::Win32::System::Console::SetConsoleCtrlHandler(Some(on_console), 1) };
    std::panic::set_hook(Box::new(|i| eprintln!("hands: {i}")));
    let (gone, ended) = mpsc::channel::<()>();
    let mut team = Team { all: HashMap::new(), gone };
    let mut input = std::io::stdin().lock();
    let mut line = Vec::new();
    loop {
        line.clear();
        match input.read_until(b'\n', &mut line) {
            Ok(n) if n > 0 => {}
            _ => break,
        }
        if line.iter().all(|c| c.is_ascii_whitespace()) {
            continue;
        }
        match serde_json::from_slice::<Value>(&line) {
            Ok(m) if m.is_object() => handle(m, &mut team),
            Ok(_) => refuse(&Value::Null, -32600, "one JSON-RPC message per line, please"),
            Err(_) => refuse(&Value::Null, -32700, "not JSON"),
        }
    }
    // stdin is closed: the running action stops, lets go of its button and keys, and the worker ends
    QUIT.store(true, SeqCst);
    drop(team); // each worker holds a sender of "gone": the wait ends with the last of them
    let _ = ended.recv_timeout(Duration::from_secs(3));
    std::process::exit(0);
}
