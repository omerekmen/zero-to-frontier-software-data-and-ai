//! Three questions to Linux that the standard library does not ask.
//! This is the only file of the crate with unsafe code.
#![allow(unsafe_code)]

use std::ffi::c_int;
use std::io;
use std::os::fd::{AsRawFd, BorrowedFd, FromRawFd, OwnedFd};
use std::time::Duration;

/// How the kernel writes an event down. On x86-64, there is no gap between the two parts.
#[derive(Clone, Copy, Default)]
#[repr(C)]
#[cfg_attr(target_arch = "x86_64", repr(packed))]
pub struct Event {
    what: u32,
    who: u64,
}

const CLOSE_ON_EXEC: c_int = 0o2_000_000;
const ADD: c_int = 1;
const READ: u32 = 1;
const WRITE: u32 = 4;
const GONE: u32 = 0x2000;
const ONLY_CHANGES: u32 = 1 << 31;

unsafe extern "C" {
    safe fn epoll_create1(flags: c_int) -> c_int;
    unsafe fn epoll_ctl(epoll: c_int, order: c_int, line: c_int, event: *mut Event) -> c_int;
    unsafe fn epoll_wait(epoll: c_int, events: *mut Event, room: c_int, ms: c_int) -> c_int;
}

/// Knows which of many lines have changed. The list of all lines lives in the kernel.
pub struct Epoll(OwnedFd);

impl Epoll {
    pub fn new() -> io::Result<Self> {
        let number = check(epoll_create1(CLOSE_ON_EXEC))?;
        // SAFETY: the kernel has just given us this number, and nobody else uses it.
        Ok(Self(unsafe { OwnedFd::from_raw_fd(number) }))
    }

    /// From now on, tell us whenever something changes on this line.
    pub fn watch(&self, line: BorrowedFd, who: u64) -> io::Result<()> {
        let mut event = Event { what: READ | WRITE | GONE | ONLY_CHANGES, who };
        // SAFETY: the kernel reads the event during this call, and does not keep it.
        check(unsafe { epoll_ctl(self.0.as_raw_fd(), ADD, line.as_raw_fd(), &raw mut event) })?;
        Ok(())
    }

    /// Sleeps until something changes, or until the time is over. Then it says who it was.
    pub fn wait<'e>(
        &self,
        events: &'e mut [Event],
        patience: Option<Duration>,
    ) -> io::Result<impl Iterator<Item = u64> + use<'e>> {
        // Rounded up, because whoever wakes up too early must sleep again.
        let ms = patience.map_or(-1, |time| time.as_micros().div_ceil(1_000) as c_int);
        let (epoll, room) = (self.0.as_raw_fd(), events.len() as c_int);
        // SAFETY: the kernel writes at most `room` events, and so many fit into the slice.
        let number = match check(unsafe { epoll_wait(epoll, events.as_mut_ptr(), room, ms) }) {
            Err(error) if error.kind() == io::ErrorKind::Interrupted => 0,
            number => number?,
        };
        Ok(events[..number as usize].iter().map(|event| event.who))
    }
}

/// In C, -1 means that something has gone wrong.
fn check(number: c_int) -> io::Result<c_int> {
    if number < 0 { Err(io::Error::last_os_error()) } else { Ok(number) }
}
