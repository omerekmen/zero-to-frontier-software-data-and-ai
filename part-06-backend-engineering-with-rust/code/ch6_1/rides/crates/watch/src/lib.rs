//! What happens in one request, and how long does it take?

use std::fmt::Write;
use std::sync::Mutex;
use std::time::{Duration, Instant};

/// One station on the way of a request.
#[derive(Debug, Clone, Copy)]
pub struct Station {
    /// What happens here?
    pub name: &'static str,
    /// When does it begin, counted from the beginning of the request?
    pub from: Duration,
    /// And when does it end?
    pub to: Duration,
}

/// The watch of one request.
#[derive(Debug)]
pub struct Watch {
    began: Instant,
    stations: Mutex<Vec<Station>>,
}

impl Watch {
    /// The request comes in.
    #[must_use]
    pub fn start() -> Self {
        Self {
            began: Instant::now(),
            stations: Mutex::default(),
        }
    }

    /// Does some work, and writes down how long it took.
    pub fn station<T>(&self, name: &'static str, work: impl FnOnce() -> T) -> T {
        let from = self.began.elapsed();
        let result = work();
        let to = self.began.elapsed();
        if let Ok(mut stations) = self.stations.lock() {
            stations.push(Station { name, from, to });
        }
        result
    }

    /// All stations, in the order in which they began.
    #[must_use]
    pub fn stations(&self) -> Vec<Station> {
        let mut all = self.stations.lock().map_or_else(|_| vec![], |s| s.clone());
        all.sort_by_key(|station| station.from);
        all
    }

    /// The whole request in one line, in millionths of a second.
    #[must_use]
    pub fn line(&self) -> String {
        let mut line = String::new();
        for Station { name, from, to } in self.stations() {
            let _ = write!(line, " {name}={}", (to - from).as_micros());
        }
        line
    }

    /// The same as a picture, with one sign for every `step`.
    #[must_use]
    pub fn picture(&self, step: Duration) -> String {
        let signs = |t: Duration| (t.as_secs_f64() / step.as_secs_f64()).round() as usize;
        let mut picture = String::new();
        for Station { name, from, to } in self.stations() {
            let (space, bar) = (signs(from), signs(to).saturating_sub(signs(from)));
            let ms = (to - from).as_millis();
            let _ = writeln!(
                picture,
                "{name:24}{ms:4} ms  {:space$}{}",
                "",
                "#".repeat(bar.max(1))
            );
        }
        picture
    }
}

#[cfg(test)]
mod tests {
    use super::Watch;
    use std::thread;
    use std::time::Duration;

    #[test]
    fn two_things_at_once_overlap() {
        let watch = Watch::start();
        thread::scope(|s| {
            for name in ["bank", "courier"] {
                let watch = &watch;
                s.spawn(move || watch.station(name, || thread::sleep(Duration::from_millis(20))));
            }
        });
        let both = watch.stations();
        assert_eq!(both.len(), 2);
        assert!(both[1].from < both[0].to);
        assert!(watch.line().contains("bank="));
        assert_eq!(watch.picture(Duration::from_millis(5)).lines().count(), 2);
    }
}
