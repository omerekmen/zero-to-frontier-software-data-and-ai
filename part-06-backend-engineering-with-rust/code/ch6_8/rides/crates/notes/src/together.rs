//! Many want to know the same thing at the same moment. One goes, and all others wait for him.

use std::collections::HashMap;
use std::hash::Hash;
use std::sync::{Arc, Mutex, PoisonError};
use tokio::sync::watch;

type Way<K, V> = Mutex<HashMap<K, watch::Receiver<Option<V>>>>;

/// Who is on his way, and for what?
#[derive(Debug)]
pub struct Together<K, V> {
    way: Arc<Way<K, V>>,
}

impl<K, V> Default for Together<K, V> {
    fn default() -> Self {
        Self { way: Arc::default() }
    }
}

/// Whoever goes takes his name from the list when he is back, even if he has fallen.
struct Gone<K: Eq + Hash, V> {
    way: Arc<Way<K, V>>,
    key: K,
}

impl<K: Eq + Hash, V> Drop for Gone<K, V> {
    fn drop(&mut self) {
        self.way.lock().unwrap_or_else(PoisonError::into_inner).remove(&self.key);
    }
}

impl<K, V> Together<K, V>
where
    K: Clone + Eq + Hash + Send + 'static,
    V: Clone + Send + Sync + 'static,
{
    /// If somebody is on his way for this key already, we wait for his answer. If not, `go` sets
    /// out. It is a task of its own, so it comes home even if everybody who waits hangs up.
    ///
    /// `None` means that whoever went has fallen.
    pub async fn ask<F>(&self, key: K, go: impl FnOnce() -> F) -> Option<V>
    where
        F: Future<Output = V> + Send + 'static,
    {
        let mut answer = {
            let mut way = self.way.lock().unwrap_or_else(PoisonError::into_inner);
            if let Some(answer) = way.get(&key) {
                answer.clone()
            } else {
                let (tell, answer) = watch::channel(None);
                way.insert(key.clone(), answer.clone());
                let gone = Gone { way: Arc::clone(&self.way), key };
                let go = go();
                tokio::spawn(async move {
                    let answer = go.await;
                    drop(gone); // whoever comes from now on goes himself
                    let _ = tell.send(Some(answer));
                });
                answer
            }
        };
        answer.wait_for(Option::is_some).await.ok()?.clone()
    }
}

#[cfg(test)]
mod tests {
    use super::Together;
    use std::sync::Arc;
    use std::sync::atomic::{AtomicU32, Ordering};
    use std::time::Duration;
    use tokio::task::JoinSet;
    use tokio::time::{sleep, timeout};

    #[tokio::test(start_paused = true)]
    async fn five_hundred_ask_and_one_goes() {
        let (together, went) = (Arc::new(Together::default()), Arc::new(AtomicU32::new(0)));
        let mut guests = JoinSet::new();
        for _ in 0..500 {
            let (together, went) = (Arc::clone(&together), Arc::clone(&went));
            guests.spawn(async move {
                let go = || async move {
                    sleep(Duration::from_millis(12)).await;
                    went.fetch_add(1, Ordering::Relaxed) + 1
                };
                together.ask("shelf", go).await
            });
        }
        assert!(guests.join_all().await.iter().all(|&answer| answer == Some(1)));
        assert_eq!(went.load(Ordering::Relaxed), 1);
    }

    #[tokio::test(start_paused = true)]
    async fn the_first_one_hangs_up_and_the_second_one_gets_the_answer() {
        let together = Together::default();
        let go = || async {
            sleep(Duration::from_millis(100)).await;
            148
        };
        let first = timeout(Duration::from_millis(10), together.ask("hotel", go)).await;
        assert!(first.is_err());
        assert_eq!(together.ask("hotel", || async { unreachable!() }).await, Some(148));
    }

    #[tokio::test]
    async fn if_somebody_falls_the_next_one_can_go() {
        let together: Together<_, u32> = Together::default();
        assert_eq!(together.ask("hotel", || async { panic!("he falls") }).await, None);
        assert_eq!(together.ask("hotel", || async { 148 }).await, Some(148));
    }
}
