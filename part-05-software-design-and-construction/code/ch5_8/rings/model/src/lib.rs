//! The rules of Rides. They would be the same with a telephone and a sheet of paper.
//! The files are those of chapter 5.7. They have only learned `Clone`, and `Request::driver`.

pub mod billing;
pub mod booking;
pub mod driving;
pub mod money;

/// A rule says no, and tells you why.
#[derive(Debug, PartialEq, Eq)]
pub struct NotPossible(pub &'static str);
