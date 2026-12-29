//! The types that the scribe has made out of `lost.proto`. Nobody writes in them by hand.

#[expect(missing_docs, reason = "the scribe has not written a word for everything")]
#[allow(clippy::all, clippy::pedantic, reason = "a machine has written it")]
#[rustfmt::skip]
mod lost;

pub use lost::*;
