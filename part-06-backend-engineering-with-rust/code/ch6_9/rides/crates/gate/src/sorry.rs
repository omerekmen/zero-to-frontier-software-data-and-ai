//! All the ways in which this door says no. They have the same form as in chapter 6.4.

use axum::http::HeaderValue;
use axum::http::header::WWW_AUTHENTICATE;
use axum::response::{IntoResponse, Response};
use paper::{Reason, Refusal, refuse};
use porter::No;
use rights::Refused;
use rules::Why;

/// Why not?
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub(crate) enum Sorry {
    /// This does not open the door.
    WhoAreYou,
    /// We know you, and this is not for you.
    NotForYou,
    /// We know you, but this is dangerous.
    ShowYourKey,
    /// Your browser was on another page when it has written this.
    NotFromThere,
    /// Nobody can call this number.
    NoSuchNumber,
    /// We do not understand this letter.
    NotReadable,
    /// There is nothing here, or it is not yours.
    Nothing,
    /// Something of ours does not answer.
    NotNow,
}

const fn reason(status: u16, word: &'static str, title: &'static str) -> Reason {
    Reason { status, why: Why { word, title } }
}

impl Refusal for Sorry {
    const REASONS: &'static [Reason] = &[
        reason(401, "who-are-you", "This does not open the door. Please begin again"),
        reason(403, "not-for-you", "We know you, but this is not for you"),
        reason(401, "show-your-key", "Please show us your key once more. Then you can do it"),
        reason(403, "not-from-there", "This letter comes from a page of somebody else"),
        reason(422, "no-such-number", "Please write the number with the country, such as +351 ..."),
        reason(422, "not-readable", "We do not understand this letter"),
        reason(404, "nothing-here", "There is nothing here, or it is not yours"),
        reason(503, "not-now", "We cannot look at the moment. Please ask again a little later"),
    ];

    fn reason(&self) -> Reason {
        Self::REASONS[*self as usize]
    }
}

impl IntoResponse for Sorry {
    fn into_response(self) -> Response {
        let mut answer = refuse(&self);
        let hint = match self {
            Self::WhoAreYou => "Bearer",
            // So a program understands that a new badge would not help, but a new proof does (RFC 9470).
            Self::ShowYourKey => {
                r#"Bearer error="insufficient_user_authentication", acr_values="key", max_age="300""#
            }
            _ => return answer,
        };
        answer.headers_mut().insert(WWW_AUTHENTICATE, HeaderValue::from_static(hint));
        answer
    }
}

impl From<No> for Sorry {
    fn from(no: No) -> Self {
        match no {
            No::Stranger => Self::WhoAreYou,
            No::Down => Self::NotNow,
        }
    }
}

impl From<Refused> for Sorry {
    fn from(refused: Refused) -> Self {
        match refused {
            Refused::NotForYou => Self::NotForYou,
            Refused::ShowYourKey => Self::ShowYourKey,
        }
    }
}

impl From<sqlx::Error> for Sorry {
    fn from(_: sqlx::Error) -> Self {
        Self::NotNow
    }
}
