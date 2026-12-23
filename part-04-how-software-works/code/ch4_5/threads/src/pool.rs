//! A few threads that take one job after the other out of a queue.

use std::sync::mpsc::{SyncSender, TrySendError, sync_channel};
use std::sync::{Arc, Mutex};
use std::thread::{self, JoinHandle};

type Job = Box<dyn FnOnce() + Send>;

pub struct Pool {
    door: Option<SyncSender<Job>>,
    threads: Vec<JoinHandle<()>>,
}

impl Pool {
    /// Starts the threads. The queue in front of them has room for `places` jobs.
    pub fn new(threads: usize, places: usize) -> Self {
        let (door, queue) = sync_channel::<Job>(places);
        let queue = Arc::new(Mutex::new(queue));
        let threads = (0..threads)
            .map(|_| {
                let queue = Arc::clone(&queue);
                thread::spawn(move || {
                    loop {
                        let job = queue.lock().unwrap().recv(); // the lock opens here
                        match job {
                            Ok(job) => job(),
                            Err(_) => return, // the door is closed, and nothing is left
                        }
                    }
                })
            })
            .collect();
        Self { door: Some(door), threads }
    }

    /// Hands over a job, and waits for a place in the queue if there is none.
    pub fn run(&self, job: impl FnOnce() + Send + 'static) {
        self.door.as_ref().unwrap().send(Box::new(job)).unwrap();
    }

    /// Hands over a job, or says at once that there is no place.
    pub fn offer(&self, job: impl FnOnce() + Send + 'static) -> bool {
        match self.door.as_ref().unwrap().try_send(Box::new(job)) {
            Ok(()) => true,
            Err(TrySendError::Full(_)) => false,
            Err(TrySendError::Disconnected(_)) => unreachable!("the threads outlive the door"),
        }
    }
}

/// No new jobs, finish the old ones, and then go home.
impl Drop for Pool {
    fn drop(&mut self) {
        drop(self.door.take());
        for thread in self.threads.drain(..) {
            let _ = thread.join();
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::atomic::{AtomicU32, Ordering::Relaxed};
    use std::sync::mpsc::channel;

    #[test]
    fn every_job_is_done_before_the_pool_goes_home() {
        let done = Arc::new(AtomicU32::new(0));
        let pool = Pool::new(4, 10);
        for _ in 0..1_000 {
            let done = Arc::clone(&done);
            pool.run(move || _ = done.fetch_add(1, Relaxed));
        }
        drop(pool);
        assert_eq!(done.load(Relaxed), 1_000);
    }

    #[test]
    fn a_full_queue_says_no() {
        let pool = Pool::new(1, 2);
        let (open, wait) = channel::<()>();
        let (tell, began) = channel();
        pool.run(move || {
            tell.send(()).unwrap();
            let _ = wait.recv(); // this thread is busy until the test lets it go
        });
        began.recv().unwrap();
        assert!(pool.offer(|| {}));
        assert!(pool.offer(|| {}));
        assert!(!pool.offer(|| {}));
        drop(open);
    }
}
