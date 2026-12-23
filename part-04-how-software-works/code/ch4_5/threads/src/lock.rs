//! Two locks. The first one waits by asking again and again, the second one sleeps.

use std::cell::UnsafeCell;
use std::ffi::c_long;
use std::marker::PhantomData;
use std::ops::{Deref, DerefMut};
use std::sync::atomic::Ordering::{Acquire, Relaxed, Release};
use std::sync::atomic::{AtomicBool, AtomicU32};

/// Whoever wants to come in asks until the door is open.
pub struct Spin {
    busy: AtomicBool,
}

impl Spin {
    pub const fn new() -> Self {
        Self { busy: AtomicBool::new(false) }
    }

    pub fn with<R>(&self, work: impl FnOnce() -> R) -> R {
        while self.busy.swap(true, Acquire) {
            std::hint::spin_loop();
        }
        let result = work();
        self.busy.store(false, Release);
        result
    }
}

impl Default for Spin {
    fn default() -> Self {
        Self::new()
    }
}

const OPEN: u32 = 0;
const CLOSED: u32 = 1;
const WANTED: u32 = 2; // closed, and somebody sleeps in front of it

/// A lock that owns its value. There is no way to the value that does not go through it.
pub struct Lock<T> {
    state: AtomicU32,
    value: UnsafeCell<T>,
}

// SAFETY: only the thread that has closed the lock can reach the value.
unsafe impl<T: Send> Sync for Lock<T> {}

/// The right to use the value. The lock opens when it disappears.
pub struct Guard<'a, T> {
    lock: &'a Lock<T>,
    like: PhantomData<&'a mut T>, // may only go where the value itself may go
}

impl<T> Lock<T> {
    pub const fn new(value: T) -> Self {
        Self { state: AtomicU32::new(OPEN), value: UnsafeCell::new(value) }
    }

    pub fn lock(&self) -> Guard<'_, T> {
        let first = self.state.compare_exchange(OPEN, CLOSED, Acquire, Relaxed);
        if first.is_err() {
            // Somebody is inside. Say that we are waiting, and sleep until it opens.
            while self.state.swap(WANTED, Acquire) != OPEN {
                sleep_while(&self.state, WANTED);
            }
        }
        Guard { lock: self, like: PhantomData }
    }
}

impl<T> Drop for Guard<'_, T> {
    fn drop(&mut self) {
        if self.lock.state.swap(OPEN, Release) == WANTED {
            wake_one(&self.lock.state);
        }
    }
}

impl<T> Deref for Guard<'_, T> {
    type Target = T;
    fn deref(&self) -> &T {
        // SAFETY: the guard exists, so the lock is ours.
        unsafe { &*self.lock.value.get() }
    }
}

impl<T> DerefMut for Guard<'_, T> {
    fn deref_mut(&mut self) -> &mut T {
        // SAFETY: the guard exists, so the lock is ours.
        unsafe { &mut *self.lock.value.get() }
    }
}

unsafe extern "C" {
    fn syscall(number: c_long, ...) -> c_long;
}

const FUTEX: c_long = if cfg!(target_arch = "aarch64") { 98 } else { 202 };
const WAIT: c_long = 128;
const WAKE: c_long = 129;

/// Sleeps in the kernel, but only if the number still has this value.
fn sleep_while(number: &AtomicU32, value: u32) {
    // SAFETY: the address is valid, and the kernel only reads from it.
    unsafe { syscall(FUTEX, number.as_ptr(), WAIT, value, std::ptr::null::<()>()) };
}

fn wake_one(number: &AtomicU32) {
    // SAFETY: the kernel only uses the address as a name.
    unsafe { syscall(FUTEX, number.as_ptr(), WAKE, 1) };
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::thread;

    #[test]
    fn eight_threads_lose_nothing() {
        let count = Lock::new(0);
        thread::scope(|all| {
            for _ in 0..8 {
                all.spawn(|| (0..100_000).for_each(|_| *count.lock() += 1));
            }
        });
        assert_eq!(*count.lock(), 800_000);
    }

    #[test]
    fn whoever_spins_loses_nothing_either() {
        struct Count(UnsafeCell<u32>);
        // SAFETY: the test only touches the value inside of the lock.
        unsafe impl Sync for Count {}
        impl Count {
            fn add(&self) {
                // SAFETY: called only while the lock is closed.
                unsafe { *self.0.get() += 1 }
            }
        }
        let (spin, count) = (Spin::new(), Count(UnsafeCell::new(0)));
        thread::scope(|all| {
            for _ in 0..2 {
                all.spawn(|| (0..100_000).for_each(|_| spin.with(|| count.add())));
            }
        });
        assert_eq!(count.0.into_inner(), 200_000);
    }
}
