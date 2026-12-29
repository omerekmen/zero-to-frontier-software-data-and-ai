//! What went wrong, in one form for everything (RFC 9457).

use crate::promise;
use axum::http::StatusCode;
use axum::http::header::CONTENT_TYPE;
use axum::response::{IntoResponse, Response};
use rules::{Mistake, WRONG, Why};

/// Whoever wants to know more finds a page there.
pub(crate) const DOCS: &str = "https://rides.example/problems/";

promise! {
    /// Something is wrong with one field.
    pub answer FieldProblem {
        /// Which field?
        must field: String,
        /// What is wrong, in one word for programs. This word never changes.
        must code: String,
        /// What is wrong, in a sentence for people. The sentence may change.
        must problem: String,
    }
}

promise! {
    /// It did not work.
    pub answer Problem {
        /// Which problem is it? This address never changes, so your program may rely on it.
        must r#type: String,
        /// The same for people. The words may change.
        must title: String,
        /// The number that stands on the envelope, too.
        must status: u32,
        /// If something is wrong in your question, here is all of it. Otherwise, the list is empty.
        must errors: Vec<FieldProblem>,
    }
}

/// One reason for a *no*, with the number that stands on the envelope.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Reason {
    /// The number.
    pub status: u16,
    /// The words.
    pub why: Why,
}

/// All reasons that can stand behind one type.
pub trait Refusal {
    /// All of them. This list goes to the paper.
    const REASONS: &'static [Reason];

    /// The one that it is now.
    fn reason(&self) -> Reason;

    /// What exactly is wrong with the question?
    fn mistakes(&self) -> &[Mistake] {
        &[]
    }
}

/// The answer to somebody whom we have to disappoint.
pub fn refuse(no: &impl Refusal) -> Response {
    let Reason { status, why: Why { word, title } } = no.reason();
    let errors = no.mistakes().iter().map(|Mistake { field, fault }| FieldProblem {
        field: field.clone(),
        code: fault.code().to_owned(),
        problem: fault.to_string(),
    });
    let problem = Problem {
        r#type: format!("{DOCS}{word}"),
        title: title.to_owned(),
        status: status.into(),
        errors: errors.collect(),
    };
    let status = StatusCode::from_u16(status).unwrap_or(StatusCode::INTERNAL_SERVER_ERROR);
    let letter = serde_json::to_vec(&problem).unwrap_or_default();
    (status, [(CONTENT_TYPE, "application/problem+json")], letter).into_response()
}

/// We can read it, but something in it is wrong. Here is everything that is wrong.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Wrong(pub Vec<Mistake>);

impl Refusal for Wrong {
    const REASONS: &'static [Reason] = &[Reason { status: 422, why: WRONG }];

    fn reason(&self) -> Reason {
        Self::REASONS[0]
    }

    fn mistakes(&self) -> &[Mistake] {
        &self.0
    }
}

impl IntoResponse for Wrong {
    fn into_response(self) -> Response {
        refuse(&self)
    }
}

/// One number for every reason, and it goes to the envelope, into the letter, and to the paper. If
/// somebody inside of the house finds one more reason, this does not compile until it stands here.
#[macro_export]
macro_rules! refusals {
    ($(#[$about:meta])+ $vis:vis $name:ident for $from:path {
        $($which:path => $status:literal,)+
    }) => {
        $(#[$about])+
        #[derive(Debug, Clone, Copy, PartialEq, Eq)]
        $vis struct $name($from);

        impl From<$from> for $name {
            fn from(no: $from) -> Self {
                Self(no)
            }
        }

        impl $crate::Refusal for $name {
            const REASONS: &'static [$crate::Reason] =
                &[$($crate::Reason { status: $status, why: $which.why() }),+];

            fn reason(&self) -> $crate::Reason {
                let status = match self.0 {
                    $($which => $status),+
                };
                $crate::Reason { status, why: self.0.why() }
            }
        }

        impl axum::response::IntoResponse for $name {
            fn into_response(self) -> axum::response::Response {
                $crate::refuse(&self)
            }
        }

        impl $crate::Gives for $name {
            fn gives(page: &mut $crate::Page<'_>) {
                page.refusals(<Self as $crate::Refusal>::REASONS);
            }
        }
    };
}
