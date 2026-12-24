//! One thread for each visitor, or a few threads for all of them.

use crate::talk::{Handler, Step, Talk};
use std::io::{self, ErrorKind, Read, Write};
use std::net::{Shutdown, TcpListener, TcpStream};
use std::sync::Arc;
use std::thread;
use std::time::{Duration, Instant};
use threads::pool::Pool;

/// So long a visitor may need for one complete question. Our tests have less patience.
pub const PATIENCE: Duration = Duration::from_millis(if cfg!(test) { 300 } else { 10_000 });

/// Belongs to one visitor, and waits whenever the visitor waits.
pub fn serve(mut visitor: TcpStream, handler: &Handler) -> io::Result<()> {
    visitor.set_nodelay(true)?;
    visitor.set_write_timeout(Some(PATIENCE))?;
    let (mut talk, mut out, mut room) = (Talk::default(), Vec::new(), [0; 8_192]);
    loop {
        let until = Instant::now() + PATIENCE;
        let step = loop {
            match talk.next(handler, &mut out) {
                Step::Listen => {}
                step => break step,
            }
            // So long it may still take, and not so long for every single byte.
            let rest = until.checked_duration_since(Instant::now()).ok_or(ErrorKind::TimedOut)?;
            visitor.set_read_timeout(Some(rest))?;
            match visitor.read(&mut room)? {
                0 => return Ok(()), // the visitor has left
                size => talk.hear(&room[..size]),
            }
        };
        visitor.write_all(&out)?;
        out.clear();
        if step == Step::Leave {
            return hang_up(visitor);
        }
    }
}

/// Whoever leaves too quickly can destroy the last answer on its way (chapter 4.6).
fn hang_up(mut visitor: TcpStream) -> io::Result<()> {
    visitor.shutdown(Shutdown::Write)?;
    visitor.set_read_timeout(Some(Duration::from_secs(1)))?;
    let mut room = [0; 8_192];
    for _ in 0..100 {
        if visitor.read(&mut room)? == 0 {
            break;
        }
    }
    Ok(())
}

/// The next visitor. If we have too many open files, it helps to wait for a moment.
fn next(door: &TcpListener) -> TcpStream {
    loop {
        match door.accept() {
            Ok((visitor, _)) => return visitor,
            Err(_) => thread::sleep(Duration::from_millis(10)),
        }
    }
}

pub fn a_thread_for_each(door: &TcpListener, handler: &Arc<Handler>) -> ! {
    loop {
        let (visitor, handler) = (next(door), Arc::clone(handler));
        // If the computer has no more threads, the door closes again.
        let _ = thread::Builder::new().spawn(move || serve(visitor, &*handler));
    }
}

pub fn a_pool(door: &TcpListener, handler: &Arc<Handler>, pool: &Pool) -> ! {
    loop {
        let (visitor, handler) = (next(door), Arc::clone(handler));
        // And here, if there is no place in the queue.
        pool.offer(move || _ = serve(visitor, &*handler));
    }
}
