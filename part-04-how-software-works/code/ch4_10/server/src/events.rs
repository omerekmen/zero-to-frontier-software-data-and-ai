//! An event loop: one thread, many tasks, and a kernel that says who can go on.

use crate::kernel::{Epoll, Event};
use std::cell::{Cell, RefCell};
use std::collections::{BTreeMap, HashMap};
use std::future::poll_fn;
use std::io::{self, ErrorKind, Read, Write};
use std::mem::take;
use std::net::{TcpListener, TcpStream};
use std::os::fd::{AsFd, AsRawFd};
use std::os::unix::net::UnixStream;
use std::pin::{Pin, pin};
use std::rc::Rc;
use std::sync::{Arc, Mutex};
use std::task::{Context, Poll, Wake, Waker};
use std::time::{Duration, Instant};
use threads::pool::Pool;

type Work = Pin<Box<dyn Future<Output = ()>>>;

/// The tasks that can go on. Other threads can put something in here, too.
#[derive(Default)]
struct Ready {
    tasks: Vec<u64>,
    asleep: bool,
}

struct Shared {
    ready: Mutex<Ready>,
    bell: UnixStream, // whoever writes into it wakes the loop
}

struct Ticket {
    task: u64,
    shared: Arc<Shared>,
}

/// Waking a task means: put its number on the list, and wake the loop if it sleeps.
impl Wake for Ticket {
    fn wake(self: Arc<Self>) {
        let mut ready = self.shared.ready.lock().unwrap();
        ready.tasks.push(self.task);
        if take(&mut ready.asleep) {
            let _ = (&self.shared.bell).write(b"!");
        }
    }
}

const BELL: u64 = u64::MAX;

pub struct Loop {
    epoll: Epoll,
    ear: UnixStream, // hears the bell
    shared: Arc<Shared>,
    tasks: RefCell<HashMap<u64, Work>>,
    lines: RefCell<HashMap<u64, Waker>>, // who waits for which line
    alarms: RefCell<BTreeMap<(Instant, u64), Waker>>, // and who waits for which moment
    next: Cell<u64>,
}

impl Loop {
    pub fn new() -> io::Result<Rc<Self>> {
        let (bell, ear) = UnixStream::pair()?;
        ear.set_nonblocking(true)?;
        let epoll = Epoll::new()?;
        epoll.watch(ear.as_fd(), BELL)?;
        let shared = Arc::new(Shared { ready: Mutex::default(), bell });
        let (tasks, lines, alarms, next) = Default::default();
        Ok(Rc::new(Self { epoll, ear, shared, tasks, lines, alarms, next }))
    }

    fn number(&self) -> u64 {
        self.next.replace(self.next.get() + 1)
    }

    pub fn spawn(&self, work: impl Future<Output = ()> + 'static) {
        let task = self.number();
        self.tasks.borrow_mut().insert(task, Box::pin(work));
        self.shared.ready.lock().unwrap().tasks.push(task);
    }

    /// Goes on until no task is left.
    pub fn run(&self) -> io::Result<()> {
        let mut events = [Event::default(); 256];
        while !self.tasks.borrow().is_empty() {
            let ready = take(&mut self.shared.ready.lock().unwrap().tasks);
            ready.into_iter().for_each(|task| self.step(task));
            let changed = self.epoll.wait(&mut events, self.how_long())?;
            self.shared.ready.lock().unwrap().asleep = false;
            for who in changed {
                if who == BELL {
                    while (&self.ear).read(&mut [0; 64]).is_ok() {}
                } else if let Some(waker) = self.lines.borrow_mut().remove(&who) {
                    waker.wake();
                }
            }
            let now = Instant::now();
            let mut alarms = self.alarms.borrow_mut();
            while alarms.first_key_value().is_some_and(|((moment, _), _)| *moment <= now) {
                alarms.pop_first().unwrap().1.wake();
            }
        }
        Ok(())
    }

    /// One step of one task, up to the next await.
    fn step(&self, task: u64) {
        // It is taken out of the map, because it may want to start other tasks.
        let Some(mut work) = self.tasks.borrow_mut().remove(&task) else { return };
        let waker = Waker::from(Arc::new(Ticket { task, shared: Arc::clone(&self.shared) }));
        if work.as_mut().poll(&mut Context::from_waker(&waker)).is_pending() {
            self.tasks.borrow_mut().insert(task, work);
        }
    }

    /// How long may the thread sleep? Not at all, if somebody can go on.
    fn how_long(&self) -> Option<Duration> {
        let mut ready = self.shared.ready.lock().unwrap();
        if !ready.tasks.is_empty() {
            return Some(Duration::ZERO);
        }
        ready.asleep = true;
        let alarms = self.alarms.borrow();
        let ((moment, _), _) = alarms.first_key_value()?;
        Some(moment.saturating_duration_since(Instant::now()))
    }

    /// Tries something. If it is too early, the task steps back until the line has changed.
    async fn patiently<T>(
        &self,
        line: &impl AsRawFd,
        mut attempt: impl FnMut() -> io::Result<T>,
    ) -> io::Result<T> {
        poll_fn(|context| match attempt() {
            Err(error) if error.kind() == ErrorKind::WouldBlock => {
                let waker = context.waker().clone();
                self.lines.borrow_mut().insert(line.as_raw_fd() as u64, waker);
                Poll::Pending
            }
            answer => Poll::Ready(answer),
        })
        .await
    }

    /// Waits for the work, but not for ever.
    pub async fn within<T>(&self, limit: Duration, work: impl Future<Output = T>) -> Option<T> {
        let alarm = (Instant::now() + limit, self.number());
        let mut work = pin!(work);
        let answer = poll_fn(|context| {
            if let Poll::Ready(answer) = work.as_mut().poll(context) {
                return Poll::Ready(Some(answer));
            }
            if Instant::now() >= alarm.0 {
                return Poll::Ready(None);
            }
            self.alarms.borrow_mut().entry(alarm).or_insert_with(|| context.waker().clone());
            Poll::Pending
        })
        .await;
        self.alarms.borrow_mut().remove(&alarm);
        answer
    }

    pub async fn pause(&self, time: Duration) {
        let _: Option<()> = self.within(time, std::future::pending()).await;
    }
}

/// A door that does not make the thread wait.
pub struct Door {
    door: TcpListener,
    events: Rc<Loop>,
}

impl Door {
    pub fn new(door: TcpListener, events: Rc<Loop>) -> io::Result<Self> {
        door.set_nonblocking(true)?;
        events.epoll.watch(door.as_fd(), door.as_raw_fd() as u64)?;
        Ok(Self { door, events })
    }

    pub async fn accept(&self) -> io::Result<Line> {
        let (stream, _) = self.events.patiently(&self.door, || self.door.accept()).await?;
        stream.set_nonblocking(true)?;
        stream.set_nodelay(true)?;
        self.events.epoll.watch(stream.as_fd(), stream.as_raw_fd() as u64)?;
        Ok(Line { stream, events: Rc::clone(&self.events) })
    }
}

/// And a connection that does not make it wait, either.
pub struct Line {
    pub stream: TcpStream,
    pub events: Rc<Loop>,
}

impl Line {
    /// Reads what is there, and passes it on. Whoever is silent needs no room for it.
    pub async fn read(&self, mut hear: impl FnMut(&[u8])) -> io::Result<usize> {
        let attempt = || {
            let mut room = [0; 8_192];
            let size = (&self.stream).read(&mut room)?;
            hear(&room[..size]);
            Ok(size)
        };
        self.events.patiently(&self.stream, attempt).await
    }

    pub async fn write_all(&self, mut data: &[u8]) -> io::Result<()> {
        while !data.is_empty() {
            let attempt = || (&self.stream).write(data);
            let size = self.events.patiently(&self.stream, attempt).await?;
            data = &data[size..];
        }
        Ok(())
    }
}

/// Lets a thread of the pool do the work. Meanwhile, our own thread belongs to the others.
/// The answer is `None` if the queue in front of the pool is full.
pub async fn elsewhere<T: Send + 'static>(
    pool: &Pool,
    work: impl FnOnce() -> T + Send + 'static,
) -> Option<T> {
    let place = Arc::new(Mutex::new((None, None::<Waker>)));
    let other_side = Arc::clone(&place);
    let taken = pool.offer(move || {
        let answer = work();
        let mut place = other_side.lock().unwrap();
        place.0 = Some(answer);
        if let Some(waker) = place.1.take() {
            waker.wake();
        }
    });
    if !taken {
        return None;
    }
    let answer = poll_fn(|context| {
        let mut place = place.lock().unwrap();
        if let Some(answer) = place.0.take() {
            return Poll::Ready(answer);
        }
        place.1 = Some(context.waker().clone());
        Poll::Pending
    });
    Some(answer.await)
}
