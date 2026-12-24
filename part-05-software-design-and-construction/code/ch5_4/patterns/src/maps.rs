//! The map from Boston, and boxes around it.

use std::cell::{Cell, RefCell};
use std::collections::HashMap;

pub trait Map {
    fn km(&self, start: &str, end: &str) -> u32;
}

/// Whoever has only borrowed a map may ask it, too.
impl<M: Map> Map for &M {
    fn km(&self, start: &str, end: &str) -> u32 {
        (*self).km(start, end)
    }
}

/// This stands for a crate from outside: neither the type nor its method is ours.
pub mod miles_ahead {
    pub struct Client;

    impl Client {
        pub fn find_route(&self, start: &str, end: &str) -> f64 {
            1.25 * start.len().abs_diff(end.len()) as f64 + 3.12
        }
    }
}

/// An adapter. In Rust, it can be one `impl`, because the trait is ours.
impl Map for miles_ahead::Client {
    fn km(&self, start: &str, end: &str) -> u32 {
        (self.find_route(start, end) * 1.609344).round() as u32
    }
}

/// A decorator: it asks every question only once.
pub struct Remembering<M> {
    inner: M,
    known: RefCell<HashMap<(String, String), u32>>,
}

impl<M> Remembering<M> {
    pub fn new(inner: M) -> Self {
        Remembering { inner, known: RefCell::default() }
    }
}

impl<M: Map> Map for Remembering<M> {
    fn km(&self, start: &str, end: &str) -> u32 {
        let ask = || self.inner.km(start, end);
        *self.known.borrow_mut().entry((start.into(), end.into())).or_insert_with(ask)
    }
}

/// A decorator: it counts the questions that come past.
pub struct Counting<M> {
    inner: M,
    pub questions: Cell<u32>,
}

impl<M> Counting<M> {
    pub fn new(inner: M) -> Self {
        Counting { inner, questions: Cell::new(0) }
    }
}

impl<M: Map> Map for Counting<M> {
    fn km(&self, start: &str, end: &str) -> u32 {
        self.questions.update(|questions| questions + 1);
        self.inner.km(start, end)
    }
}
