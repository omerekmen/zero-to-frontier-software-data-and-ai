//! Slips of paper that are good for a few minutes, and only once. They lie on the board, because
//! the answer may come to another house than the question.

use redis::aio::ConnectionManager;
use redis::{Client, RedisResult, cmd};
use std::time::Duration;

/// She has five tries, and then she needs new digits. All of this is one single step for Redis: so
/// a thief cannot try a hundred numbers in the same moment.
const GUESS: &str = "
    local seal = redis.call('HGET', KEYS[1], 'seal')
    if not seal then return 0 end
    if seal == ARGV[1] then return redis.call('DEL', KEYS[1]) end
    if redis.call('HINCRBY', KEYS[1], 'wrong', 1) >= 5 then redis.call('DEL', KEYS[1]) end
    return 0";

/// The place for these slips.
#[derive(Clone)]
pub(crate) struct Slips(ConnectionManager);

impl std::fmt::Debug for Slips {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("Slips")
    }
}

impl Slips {
    pub(crate) fn at(address: &str) -> RedisResult<Self> {
        let config = redis::aio::ConnectionManagerConfig::new()
            .set_max_delay(Duration::from_secs(1))
            .set_response_timeout(Some(Duration::from_secs(1)));
        Ok(Self(Client::open(address)?.get_connection_manager_lazy(config)?))
    }

    /// Puts a slip there. If one lies there already, it says no.
    pub(crate) async fn put(&self, name: &str, text: &str, good: Duration) -> RedisResult<bool> {
        let mut line = self.0.clone();
        let put: Option<String> = cmd("SET")
            .arg(name)
            .arg(text)
            .arg("NX")
            .arg("EX")
            .arg(good.as_secs())
            .query_async(&mut line)
            .await?;
        Ok(put.is_some())
    }

    /// Takes a slip away. Whoever comes a moment later finds nothing.
    pub(crate) async fn take(&self, name: &str) -> RedisResult<Option<String>> {
        cmd("GETDEL").arg(name).query_async(&mut self.0.clone()).await
    }

    /// Puts something there that somebody has to guess. The old one is gone.
    pub(crate) async fn riddle(&self, name: &str, seal: &str, good: Duration) -> RedisResult<()> {
        let mut steps = redis::pipe();
        steps.atomic().del(name).ignore();
        steps.hset(name, "seal", seal).ignore();
        steps.expire(name, good.as_secs().cast_signed()).ignore();
        steps.query_async(&mut self.0.clone()).await
    }

    /// Is this the right one? Then it is gone, and nobody can use it a second time.
    pub(crate) async fn guess(&self, name: &str, seal: &str) -> RedisResult<bool> {
        let mut guess = cmd("EVAL");
        guess.arg(GUESS).arg(1).arg(name).arg(seal);
        let done: i64 = guess.query_async(&mut self.0.clone()).await?;
        Ok(done == 1)
    }

    /// How often has this happened since the first time? After `day`, we begin again.
    pub(crate) async fn count(&self, name: &str, day: Duration) -> RedisResult<u64> {
        let mut steps = redis::pipe();
        steps.atomic().cmd("SET").arg(name).arg(0).arg("NX").arg("EX").arg(day.as_secs()).ignore();
        steps.cmd("INCR").arg(name);
        let (count,) = steps.query_async(&mut self.0.clone()).await?;
        Ok(count)
    }
}
