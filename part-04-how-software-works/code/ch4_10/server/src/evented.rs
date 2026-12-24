//! One thread for all visitors. If there is a pool, it does the work of the application.

use crate::blocking::PATIENCE;
use crate::events::{Door, Line, Loop, elsewhere};
use crate::talk::{Handler, Reply, Step, Talk};
use std::io::{self, ErrorKind};
use std::mem::take;
use std::net::{Shutdown, TcpListener};
use std::rc::Rc;
use std::sync::Arc;
use std::time::{Duration, Instant};
use threads::pool::Pool;

pub fn all(door: TcpListener, handler: Arc<Handler>, pool: Option<Pool>) -> io::Result<()> {
    let events = Loop::new()?;
    let door = Door::new(door, Rc::clone(&events))?;
    events.spawn(open(door, Rc::clone(&events), handler, pool.map(Rc::new)));
    events.run()
}

async fn open(door: Door, events: Rc<Loop>, handler: Arc<Handler>, pool: Option<Rc<Pool>>) {
    loop {
        let Ok(line) = door.accept().await else {
            events.pause(Duration::from_millis(10)).await; // for example too many open files
            continue;
        };
        let (handler, pool) = (Arc::clone(&handler), pool.clone());
        events.spawn(async move {
            let _ = serve(line, handler, pool).await; // some leave before the end
        });
    }
}

/// The same as in `blocking.rs`, but at every await, the thread belongs to the others.
async fn serve(line: Line, handler: Arc<Handler>, pool: Option<Rc<Pool>>) -> io::Result<()> {
    let (mut talk, mut out) = (Talk::default(), Vec::new());
    loop {
        let until = Instant::now() + PATIENCE;
        let step = loop {
            match next(&mut talk, &mut out, &handler, pool.as_deref()).await {
                Some(Step::Listen) => {}
                Some(step) => break step,
                None => return say_no(&line).await,
            }
            let rest = until.saturating_duration_since(Instant::now());
            let bytes = line.read(|bytes| talk.hear(bytes));
            if line.events.within(rest, bytes).await.ok_or(ErrorKind::TimedOut)?? == 0 {
                return Ok(()); // the visitor has left
            }
        };
        let answer = line.write_all(&out);
        line.events.within(PATIENCE, answer).await.ok_or(ErrorKind::TimedOut)??;
        out.clear();
        if step == Step::Leave {
            return hang_up(&line).await;
        }
    }
}

/// Answers the next question. The result is `None` if there are too many of them.
async fn next(
    talk: &mut Talk,
    out: &mut Vec<u8>,
    handler: &Arc<Handler>,
    pool: Option<&Pool>,
) -> Option<Step> {
    let Some(pool) = pool else { return Some(talk.next(&**handler, out)) };
    if let Ok(None) = talk.find() {
        return Some(Step::Listen); // only complete questions go to the pool
    }
    // The whole conversation moves to another thread, and comes back.
    let (mut talk_there, mut out_there, handler) = (take(talk), take(out), Arc::clone(handler));
    let work = move || {
        let step = talk_there.next(&*handler, &mut out_there);
        (talk_there, out_there, step)
    };
    let step;
    (*talk, *out, step) = elsewhere(pool, work).await?;
    Some(step)
}

/// Nobody has time for this question. It is better to say so at once.
async fn say_no(line: &Line) -> io::Result<()> {
    let mut out = Vec::new();
    Reply::text(503, "Too many questions at once. Please try again.\n")
        .write("GET", true, &mut out);
    line.write_all(&out).await?;
    hang_up(line).await
}

async fn hang_up(line: &Line) -> io::Result<()> {
    line.stream.shutdown(Shutdown::Write)?;
    let rest = async {
        while line.read(|_| ()).await? > 0 {}
        Ok(())
    };
    line.events.within(Duration::from_secs(1), rest).await.unwrap_or(Ok(()))
}
