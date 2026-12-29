//! The tower stands between a program and its database, and counts every flight.
//!
//! A flight goes there and comes back. As long as a program goes on talking and does not wait for
//! an answer, all of it is one flight. The tower can also make the way longer, as if the database
//! stood in the next building, or in another city.

use std::io::{self, Read, Write};
use std::net::{Shutdown, TcpListener, TcpStream};
use std::os::unix::net::UnixStream;
use std::path::Path;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering::Relaxed};
use std::sync::{Arc, mpsc};
use std::thread;
use std::time::{Duration, Instant};

/// What the tower has seen.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct Count {
    /// So many lines were opened.
    pub lines: u64,
    /// So many flights went there and back.
    pub flights: u64,
    /// So many bytes were on board on the way there.
    pub there: u64,
    /// And so many on the way back.
    pub back: u64,
}

#[derive(Debug, Default)]
struct Books {
    lines: AtomicU64,
    flights: AtomicU64,
    there: AtomicU64,
    back: AtomicU64,
}

/// A tower in front of a database. It works until the program ends.
#[derive(Debug, Clone)]
pub struct Tower {
    port: u16,
    books: Arc<Books>,
}

impl Tower {
    /// Builds a tower in front of the database whose socket lies in this folder. There and back,
    /// every flight takes so much longer.
    ///
    /// # Errors
    /// If there is no port left.
    pub fn open(folder: &Path, way: Duration) -> io::Result<Self> {
        let door = TcpListener::bind(("127.0.0.1", 0))?;
        let (port, books) = (door.local_addr()?.port(), Arc::<Books>::default());
        let (socket, tower) = (folder.join(".s.PGSQL.5432"), Self { port, books });
        let books = Arc::clone(&tower.books);
        thread::spawn(move || {
            for program in door.incoming().flatten() {
                if let Ok(database) = UnixStream::connect(&socket) {
                    let _ = connect(program, database, way / 2, &books); // the next one, please
                }
            }
        });
        Ok(tower)
    }

    /// Ask for the database at this port of our own computer.
    #[must_use]
    pub fn port(&self) -> u16 {
        self.port
    }

    /// What has happened since the last time? After this, the books begin at 0 again.
    #[must_use]
    pub fn count(&self) -> Count {
        let Books { lines, flights, there, back } = &*self.books;
        let [lines, flights, there, back] =
            [lines, flights, there, back].map(|n| n.swap(0, Relaxed));
        Count { lines, flights, there, back }
    }
}

/// One line, and two porters: one for the way there, and one for the way back.
fn connect(
    program: TcpStream,
    database: UnixStream,
    half: Duration,
    books: &Arc<Books>,
) -> io::Result<()> {
    program.set_nodelay(true)?;
    books.lines.fetch_add(1, Relaxed);
    let waiting = Arc::new(AtomicBool::new(true)); // for a new flight
    let (from, to) = (program.try_clone()?, database.try_clone()?);
    let (page, flag) = (Arc::clone(books), Arc::clone(&waiting));
    porter(from, to, half, move |bytes| {
        page.flights.fetch_add(u64::from(flag.swap(false, Relaxed)), Relaxed);
        page.there.fetch_add(bytes, Relaxed);
    });
    let page = Arc::clone(books);
    porter(database, program, half, move |bytes| {
        waiting.store(true, Relaxed);
        page.back.fetch_add(bytes, Relaxed);
    });
    Ok(())
}

/// Something that one can hang up.
trait Phone: Send + 'static {
    fn hang_up(&self);
}

impl Phone for TcpStream {
    fn hang_up(&self) {
        let _ = self.shutdown(Shutdown::Both);
    }
}

impl Phone for UnixStream {
    fn hang_up(&self) {
        let _ = self.shutdown(Shutdown::Both);
    }
}

/// Carries everything from one side to the other. Whatever takes off arrives after half of the way,
/// and in the meantime, the next one can already take off.
fn porter(
    mut from: impl Read + Phone,
    mut to: impl Write + Phone,
    half: Duration,
    seen: impl Fn(u64) + Send + 'static,
) {
    let (take_off, landing) = mpsc::channel::<(Instant, Vec<u8>)>();
    thread::spawn(move || {
        for (due, bytes) in landing {
            wait_until(due);
            if to.write_all(&bytes).is_err() {
                break;
            }
        }
        to.hang_up();
    });
    thread::spawn(move || {
        let mut board = vec![0; 1 << 16];
        while let Ok(n @ 1..) = from.read(&mut board) {
            seen(n as u64);
            if take_off.send((Instant::now() + half, board[..n].to_vec())).is_err() {
                break;
            }
        }
        from.hang_up();
    });
}

/// Whoever sleeps always wakes up a little too late. So we get up early, and look at the clock.
fn wait_until(due: Instant) {
    let left = due.saturating_duration_since(Instant::now());
    thread::sleep(left.saturating_sub(Duration::from_micros(150)));
    while Instant::now() < due {
        thread::yield_now();
    }
}
