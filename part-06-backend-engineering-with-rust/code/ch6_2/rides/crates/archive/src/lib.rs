//! First stored, then told, and while it is stored, nobody stands in the yard.
//!
//! Lines are put on a truck, and the truck drives to the disk. It takes everything along that
//! lies there. In chapter 6.1, whoever came first was the driver. But a task can disappear while
//! it waits, and nobody should disappear in the middle of the road. So now there is a driver by
//! profession. He is a task of his own, and nobody waits for him.
//!
//! A [`Receipt`] still says that a line has arrived, and nobody but this crate can write one:
//!
//! ```compile_fail
//! let receipt = archive::Receipt(());
//! ```

use std::fmt;
use std::fs::{File, OpenOptions};
use std::io::{self, Read, Write};
use std::mem::take;
use std::path::Path;
use std::sync::{Arc, Mutex, MutexGuard};
use tokio::sync::{Notify, oneshot};
use tokio::task::spawn_blocking;

/// Your line lies on the truck. It is not at the disk yet.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Ticket(u64);

/// The disk has said yes. Now you may tell somebody.
#[derive(Debug, Clone, Copy)]
pub struct Receipt(());

/// The disk has said no. After this, nobody gets a receipt any more.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Broken;

impl fmt::Display for Broken {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("the disk did not store it")
    }
}

impl std::error::Error for Broken {}

/// The place where the lines wait for the truck.
#[derive(Debug, Default)]
struct Yard {
    lines: Vec<u8>,                         // everything that waits here
    put: u64,                               // so many lines were ever put here
    stored: u64,                            // and so many have arrived
    trips: u64,                             // so often, the truck has driven
    slate: Vec<(u64, oneshot::Sender<()>)>, // who wants to be woken up, and for which line
    broken: bool,
    closed: bool, // nobody will put anything here any more
}

#[derive(Debug, Default)]
struct Shared {
    yard: Mutex<Yard>,
    bell: Notify, // something lies in the yard
}

impl Shared {
    fn yard(&self) -> MutexGuard<'_, Yard> {
        self.yard.lock().expect("nobody falls over while he holds the yard")
    }
}

/// A file to which lines are only added, and never changed.
#[derive(Debug)]
pub struct Archive {
    shared: Arc<Shared>,
}

impl Archive {
    /// Opens the file in the morning, before anybody waits. It gives back what stands in it, and
    /// a receipt for all of it. Half a line at the end is cut off: nobody has a receipt for it.
    ///
    /// # Errors
    /// If the file cannot be opened, read or cut.
    pub fn open(path: &Path) -> io::Result<(Self, String, Receipt)> {
        let mut file = OpenOptions::new().create(true).read(true).append(true).open(path)?;
        let mut text = Vec::new();
        file.read_to_end(&mut text)?;
        let whole = text.iter().rposition(|&c| c == b'\n').map_or(0, |n| n + 1);
        if whole < text.len() {
            text.truncate(whole);
            file.set_len(whole as u64)?;
            file.sync_all()?;
        }
        let text = String::from_utf8(text).map_err(io::Error::other)?;
        Ok((Self::with(file), text, Receipt(())))
    }

    fn with(file: File) -> Self {
        let shared = Arc::<Shared>::default();
        tokio::spawn(drive(file, Arc::clone(&shared)));
        Self { shared }
    }

    /// Puts a line on the truck. This takes no time, and it promises nothing.
    pub fn put(&self, line: &str) -> Ticket {
        let mut yard = self.shared.yard();
        yard.lines.extend_from_slice(line.as_bytes());
        yard.lines.push(b'\n');
        yard.put += 1;
        self.shared.bell.notify_one();
        Ticket(yard.put)
    }

    /// Waits until this line has arrived. Whoever goes away in the meantime holds nobody up.
    ///
    /// # Errors
    /// [`Broken`], if the disk could not store something, now or earlier.
    pub async fn wait(&self, ticket: Ticket) -> Result<Receipt, Broken> {
        let knock = {
            let mut yard = self.shared.yard();
            if ticket.0 <= yard.stored {
                return Ok(Receipt(()));
            }
            if yard.broken {
                return Err(Broken);
            }
            let (stick, window) = oneshot::channel();
            yard.slate.push((ticket.0, stick));
            window
        };
        knock.await.map_or(Err(Broken), |()| Ok(Receipt(())))
    }

    /// How often has the truck driven?
    pub fn trips(&self) -> u64 {
        self.shared.yard().trips
    }
}

/// The driver goes home when the yard is empty, and nobody can put anything there any more.
impl Drop for Archive {
    fn drop(&mut self) {
        self.shared.yard().closed = true;
        self.shared.bell.notify_one();
    }
}

/// The driver. He takes along everything that lies there, and when he is back, he knocks at the
/// windows of those whose lines have arrived, and at no others.
async fn drive(file: File, shared: Arc<Shared>) {
    let file = Arc::new(file);
    loop {
        let (load, last, closed) = {
            let mut yard = shared.yard();
            (take(&mut yard.lines), yard.put, yard.closed)
        };
        if load.is_empty() {
            if closed {
                return;
            }
            shared.bell.notified().await;
            continue;
        }
        let road = Arc::clone(&file);
        let trip = move || (&*road).write_all(&load).and_then(|()| road.sync_data());
        let there = spawn_blocking(trip).await;

        let mut yard = shared.yard();
        yard.trips += 1;
        if !matches!(there, Ok(Ok(()))) {
            yard.broken = true;
            yard.slate.clear(); // whoever still waits hears that nobody will knock
            return;
        }
        yard.stored = last;
        let slate = take(&mut yard.slate).into_iter();
        let (now, later): (Vec<_>, Vec<_>) = slate.partition(|(line, _)| *line <= last);
        yard.slate = later;
        drop(yard);
        for (_, stick) in now {
            let _ = stick.send(()); // perhaps he does not wait any more
        }
    }
}

#[cfg(test)]
mod tests {
    use super::{Archive, Broken};
    use std::fs;
    use std::future::poll_fn;
    use std::path::PathBuf;
    use std::sync::Arc;
    use std::task::Poll;
    use std::time::Duration;
    use tokio::time::timeout;

    fn place(name: &str) -> PathBuf {
        let path = std::env::temp_dir().join(format!("archive-{}-{name}", std::process::id()));
        let _ = fs::remove_file(&path);
        path
    }

    #[tokio::test]
    async fn a_receipt_means_that_it_stands_in_the_file() {
        let path = place("receipt");
        let (archive, before, _) = Archive::open(&path).unwrap();
        assert_eq!(before, "");
        archive.wait(archive.put("bring 3 1 720")).await.unwrap();
        assert_eq!(fs::read_to_string(&path).unwrap(), "bring 3 1 720\n");
    }

    #[tokio::test(flavor = "multi_thread", worker_threads = 2)]
    async fn many_people_share_the_truck_and_nothing_gets_lost() {
        let path = place("many");
        let (archive, ..) = Archive::open(&path).unwrap();
        let archive = Arc::new(archive);
        let people: Vec<_> = (0..500)
            .map(|person| {
                let archive = Arc::clone(&archive);
                tokio::spawn(async move {
                    for n in 0..4 {
                        archive.wait(archive.put(&format!("{person} {n}"))).await.unwrap();
                    }
                })
            })
            .collect();
        for person in people {
            person.await.unwrap();
        }
        assert!(archive.trips() < 2_000);
        assert_eq!(fs::read_to_string(&path).unwrap().lines().count(), 2_000);
    }

    #[tokio::test]
    async fn whoever_goes_away_holds_nobody_up() {
        let path = place("away");
        let (archive, ..) = Archive::open(&path).unwrap();
        for n in 0..100 {
            let mut wait = Box::pin(archive.wait(archive.put(&format!("impatient {n}"))));
            let one_look = poll_fn(|context| Poll::Ready(wait.as_mut().poll(context).is_ready()));
            assert!(!one_look.await); // he falls asleep, and in the next moment, he is gone
        }
        let patient = archive.wait(archive.put("patient"));
        timeout(Duration::from_secs(5), patient).await.unwrap().unwrap();
        assert_eq!(fs::read_to_string(&path).unwrap().lines().count(), 101);
    }

    #[tokio::test]
    async fn half_a_line_is_cut_off() {
        let path = place("half");
        fs::write(&path, "found 3 7 10 black umbrella\nbring 3 1 7").unwrap();
        let (archive, before, _) = Archive::open(&path).unwrap();
        assert_eq!(before, "found 3 7 10 black umbrella\n");
        archive.wait(archive.put("bring 3 1 720")).await.unwrap();
        let after = fs::read_to_string(&path).unwrap();
        assert_eq!(after, "found 3 7 10 black umbrella\nbring 3 1 720\n");
    }

    /// `/dev/full` says yes to everybody who opens it, and no to everybody who writes.
    #[tokio::test]
    async fn if_the_disk_is_full_nobody_gets_a_receipt() {
        let full = fs::OpenOptions::new().write(true).open("/dev/full").unwrap();
        let archive = Archive::with(full);
        let (first, second) = (archive.put("one"), archive.put("two"));
        assert_eq!(archive.wait(first).await.unwrap_err(), Broken);
        assert_eq!(archive.wait(second).await.unwrap_err(), Broken);
        assert_eq!(archive.wait(archive.put("three")).await.unwrap_err(), Broken);
    }

    #[test]
    fn what_lies_on_the_truck_is_stored_before_the_driver_goes_home() {
        let path = place("home");
        let runtime = tokio::runtime::Builder::new_current_thread().enable_all().build().unwrap();
        runtime.block_on(async {
            let (archive, ..) = Archive::open(&path).unwrap();
            archive.put("nobody waits for this line");
            drop(archive);
            tokio::time::sleep(Duration::from_millis(100)).await;
        });
        assert_eq!(fs::read_to_string(&path).unwrap(), "nobody waits for this line\n");
    }
}
