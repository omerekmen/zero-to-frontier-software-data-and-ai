//! An evening for tests. It lies in a folder of its own, and disappears at the end.

use city::{Bank, Couriers};
use office::Office;
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::sync::atomic::{AtomicU32, Ordering};
use std::time::Duration;
use std::{env, fs, process};
use words::Day;

pub struct Evening(PathBuf);

impl Evening {
    pub fn new() -> Self {
        static COUNT: AtomicU32 = AtomicU32::new(0);
        let number = COUNT.fetch_add(1, Ordering::Relaxed);
        let folder = env::temp_dir().join(format!("evening-{}-{number}", process::id()));
        fs::create_dir_all(&folder).expect("there is room for a folder");
        let from = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../../evening");
        for file in ["accounts.txt", "trips.txt", "day.log"] {
            fs::copy(from.join(file), folder.join(file)).expect("copied");
        }
        Self(folder)
    }

    /// The bank needs so many milliseconds, and so many couriers are free.
    pub fn open(&self, bank: u64, couriers: usize) -> Arc<Office> {
        let bank = Bank::new(Duration::from_millis(bank));
        let couriers = Couriers::new(Duration::from_millis(5), couriers);
        Arc::new(Office::open(&self.0, Day(12), bank, couriers).expect("the folder is fine"))
    }
}

impl Drop for Evening {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}
