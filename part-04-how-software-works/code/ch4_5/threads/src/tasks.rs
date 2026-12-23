//! Many tasks take turns in one thread: an executor for async functions, made by hand.

use std::collections::BTreeMap;
use std::future::poll_fn;
use std::pin::Pin;
use std::sync::mpsc::{Receiver, RecvTimeoutError, Sender, channel};
use std::sync::{Arc, LazyLock, Mutex};
use std::task::{Context, Poll, Wake, Waker};
use std::thread;
use std::time::{Duration, Instant};

type Work = Pin<Box<dyn Future<Output = ()> + Send>>;

struct Task {
    work: Mutex<Work>,
    ready: Sender<Arc<Task>>, // the queue of the tasks that can go on
}

/// Waking a task means: put it back into the queue.
impl Wake for Task {
    fn wake(self: Arc<Self>) {
        let ready = self.ready.clone();
        let _ = ready.send(self);
    }
}

/// Runs all tasks to their ends, in this thread.
pub fn run(tasks: impl IntoIterator<Item = impl Future<Output = ()> + Send + 'static>) {
    let (ready, queue) = channel();
    for task in tasks {
        let work = Mutex::new(Box::pin(task) as Work);
        ready.send(Arc::new(Task { work, ready: ready.clone() })).unwrap();
    }
    drop(ready); // now only the tasks can put something into the queue
    while let Ok(task) = queue.recv() {
        let waker = Waker::from(Arc::clone(&task));
        let mut context = Context::from_waker(&waker);
        // One step, up to the next await. A finished task disappears here.
        let _ = task.work.lock().unwrap().as_mut().poll(&mut context);
    }
}

type Alarm = (Instant, Waker);
static CLOCK: LazyLock<Sender<Alarm>> = LazyLock::new(|| {
    let (sender, alarms) = channel();
    thread::spawn(move || ring(alarms));
    sender
});

/// One thread sleeps for all of them, and wakes every task at its time.
fn ring(alarms: Receiver<Alarm>) {
    let mut waiting: BTreeMap<Instant, Vec<Waker>> = BTreeMap::new();
    loop {
        let next = waiting.keys().next().copied();
        let rest =
            next.map_or(Duration::MAX, |next| next.saturating_duration_since(Instant::now()));
        match alarms.recv_timeout(rest) {
            Ok((moment, waker)) => waiting.entry(moment).or_default().push(waker),
            Err(RecvTimeoutError::Timeout) => {
                waiting.pop_first().into_iter().flat_map(|(_, wakers)| wakers).for_each(Waker::wake)
            }
            Err(RecvTimeoutError::Disconnected) => return,
        }
    }
}

/// Steps back for some time. Meanwhile, the thread belongs to the others.
pub async fn pause(time: Duration) {
    let until = Instant::now() + time;
    poll_fn(|context| {
        if Instant::now() >= until {
            return Poll::Ready(());
        }
        CLOCK.send((until, context.waker().clone())).unwrap();
        Poll::Pending
    })
    .await;
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_thousand_pauses_take_as_long_as_one() {
        let done = Arc::new(Mutex::new(Vec::new()));
        let begin = Instant::now();
        run((0..1_000).map(|number| {
            let done = Arc::clone(&done);
            async move {
                pause(Duration::from_millis(100 - number / 10)).await;
                done.lock().unwrap().push(number);
            }
        }));
        assert!(begin.elapsed() < Duration::from_millis(1_000));
        let done = done.lock().unwrap();
        assert_eq!(done.len(), 1_000);
        assert!(done[0] > 900, "the shortest pause ends first, not number {}", done[0]);
    }
}
