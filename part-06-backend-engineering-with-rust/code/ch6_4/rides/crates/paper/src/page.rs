//! One page of the paper: one address, and one thing that one can do there.

use crate::problem::{DOCS, Problem, Reason};
use crate::promise::{Names, Shape};
use serde_json::{Map, Value, json};
use std::collections::BTreeMap;

/// An argument of a handler. What does it want to have, and what can go wrong with it?
pub trait Asks {
    /// Writes it on the page.
    fn asks(page: &mut Page<'_>);
}

/// The result of a handler. What can come out?
pub trait Gives {
    /// Writes it on the page.
    fn gives(page: &mut Page<'_>);
}

/// Something comes out, or it goes wrong.
impl<T: Gives, E: Gives> Gives for Result<T, E> {
    fn gives(page: &mut Page<'_>) {
        T::gives(page);
        E::gives(page);
    }
}

/// A handler whose arguments and results say what they are. So nobody has to say it again.
pub trait Told<A> {
    /// Writes everything on the page.
    fn tell(page: &mut Page<'_>);
}

macro_rules! told {
    ($($argument:ident)+) => {
        impl<F, R, $($argument: Asks),+> Told<($($argument,)+)> for F
        where
            F: Fn($($argument),+) -> R,
            R: Future<Output: Gives>,
        {
            fn tell(page: &mut Page<'_>) {
                $($argument::asks(page);)+
                R::Output::gives(page);
            }
        }
    };
}

told!(A B);
told!(A B C);
told!(A B C D);

/// One page, while we write it.
#[derive(Debug)]
pub struct Page<'a> {
    names: &'a mut Names,
    parameters: Vec<Value>,
    letter: Option<Value>,
    badge: bool,
    answers: BTreeMap<u16, Value>,
    refusals: BTreeMap<u16, Vec<Reason>>,
}

impl<'a> Page<'a> {
    pub(crate) fn new(names: &'a mut Names) -> Self {
        let (parameters, letter, badge) = (vec![], None, false);
        Self {
            names,
            parameters,
            letter,
            badge,
            answers: BTreeMap::new(),
            refusals: BTreeMap::new(),
        }
    }

    /// Everything that has a name.
    pub fn names(&mut self) -> &mut Names {
        self.names
    }

    /// Something that stands in the address, or in a header.
    pub fn parameter(&mut self, place: &str, name: &str, about: &str, must: bool, shape: &Value) {
        self.parameters.push(json!({"name": name, "in": place, "required": must,
                                    "description": about.trim(), "schema": shape}));
    }

    /// There is a letter.
    pub fn letter(&mut self, shape: &Value) {
        let content = json!({"application/json": {"schema": shape}});
        self.letter = Some(json!({"required": true, "content": content}));
    }

    /// Only for those who have a badge.
    pub fn badge(&mut self) {
        self.badge = true;
    }

    /// It has worked.
    pub fn answer(&mut self, status: u16, about: &str, shape: &Value) {
        let content = json!({"application/json": {"schema": shape}});
        self.answers.insert(status, json!({"description": about.trim(), "content": content}));
    }

    /// It has worked, and from now on, one letter comes after the other.
    pub fn stream(&mut self, status: u16, about: &str, shape: &Value) {
        let event = json!({"type": "object", "required": ["id", "event", "data"], "properties": {
            "id": {"type": "string"}, "event": {"type": "string"},
            "data": {"type": "string", "contentMediaType": "application/json",
                     "contentSchema": shape}}});
        let content = json!({"text/event-stream": {"itemSchema": event}});
        self.answers.insert(status, json!({"description": about.trim(), "content": content}));
    }

    /// These are the reasons for a *no*.
    pub fn refusals(&mut self, reasons: &[Reason]) {
        for reason in reasons {
            let known = self.refusals.entry(reason.status).or_default();
            if known.iter().all(|known| known.why != reason.why) {
                known.push(*reason);
            }
        }
    }

    /// The finished page.
    pub(crate) fn done(self, name: &str, about: &str) -> Value {
        let mut page = Map::new();
        page.insert("operationId".to_owned(), name.into());
        page.insert("summary".to_owned(), about.into());
        if self.badge {
            page.insert("security".to_owned(), json!([{"badge": []}]));
        }
        if !self.parameters.is_empty() {
            page.insert("parameters".to_owned(), self.parameters.into());
        }
        if let Some(letter) = self.letter {
            page.insert("requestBody".to_owned(), letter);
        }
        let mut answers = self.answers;
        if !self.refusals.is_empty() {
            let problem = Problem::shape(self.names);
            for (status, reasons) in self.refusals {
                answers.insert(status, refused(&problem, &reasons));
            }
        }
        let answers = answers.into_iter().map(|(status, answer)| (status.to_string(), answer));
        page.insert("responses".to_owned(), Value::Object(answers.collect()));
        Value::Object(page)
    }
}

fn refused(problem: &Value, reasons: &[Reason]) -> Value {
    let titles: Vec<&str> = reasons.iter().map(|reason| reason.why.title).collect();
    let words: Vec<String> =
        reasons.iter().map(|reason| format!("{DOCS}{}", reason.why.word)).collect();
    let which = json!({"properties": {"type": {"enum": words}}});
    let content = json!({"application/problem+json": {"schema": {"allOf": [problem, which]}}});
    json!({"description": titles.join(", or: "), "content": content})
}

impl<S> Asks for axum::extract::State<S> {
    /// This one asks us, and not the guest.
    fn asks(_: &mut Page<'_>) {}
}
