//! Three things that other programs only borrow: a lock, a pool of threads, and a place
//! where many tasks share one thread. All of them are made by hand.

pub mod lock;
pub mod pool;
pub mod tasks;
