//! What a desk may ask for. axum calls this an extractor: something that can be taken out of a
//! letter, or a reason why not.

use axum::Json;
use axum::body::{Bytes, HttpBody};
use axum::extract::rejection::{BytesRejection, JsonRejection};
use axum::extract::{FromRequest, FromRequestParts, Path, Request};
use axum::http::StatusCode;
use axum::http::header::AUTHORIZATION;
use axum::http::request::Parts;
use axum::response::{IntoResponse, Response};
use desk::{Desk, LONGEST_PHOTO, Refused};
use std::convert::Infallible;
use std::sync::Arc;

/// Every *no* of the desk becomes an answer, in our own words.
#[derive(Debug)]
pub struct No(pub Refused);

impl IntoResponse for No {
    fn into_response(self) -> Response {
        let status = StatusCode::from_u16(self.0.status());
        (status.unwrap_or(StatusCode::INTERNAL_SERVER_ERROR), Json(self.0.sorry())).into_response()
    }
}

impl From<Refused> for No {
    fn from(refused: Refused) -> Self {
        Self(refused)
    }
}

impl From<JsonRejection> for No {
    fn from(why: JsonRejection) -> Self {
        Self(match why {
            JsonRejection::JsonDataError(_) => Refused::Wrong,
            JsonRejection::MissingJsonContentType(_) => Refused::Kind,
            JsonRejection::BytesRejection(why) => return why.into(),
            _ => Refused::NoJson,
        })
    }
}

impl From<BytesRejection> for No {
    fn from(why: BytesRejection) -> Self {
        let too_long = why.status() == StatusCode::PAYLOAD_TOO_LARGE;
        Self(if too_long { Refused::TooLong } else { Refused::NoJson })
    }
}

/// The badge, or an empty word. The office decides whether it knows it.
pub struct Badge(pub String);

impl<S: Sync> FromRequestParts<S> for Badge {
    type Rejection = Infallible;

    async fn from_request_parts(head: &mut Parts, _: &S) -> Result<Self, Infallible> {
        let field = head.headers.get(AUTHORIZATION).and_then(|value| value.to_str().ok());
        Ok(Self(desk::badge(field).to_owned()))
    }
}

/// The number in the path. If it is no number, there is nothing here.
pub struct Number(pub u32);

impl<S: Send + Sync> FromRequestParts<S> for Number {
    type Rejection = No;

    async fn from_request_parts(head: &mut Parts, desk: &S) -> Result<Self, No> {
        let number = Path::<u32>::from_request_parts(head, desk).await;
        number.map(|Path(thing)| Self(thing)).map_err(|_| No(Refused::Nothing))
    }
}

/// A badge and a thing that belong together. Whoever holds this slip has asked the office already.
pub struct Hers {
    pub badge: String,
    pub thing: u32,
}

impl FromRequestParts<Arc<Desk>> for Hers {
    type Rejection = No;

    async fn from_request_parts(head: &mut Parts, desk: &Arc<Desk>) -> Result<Self, No> {
        let Ok(Badge(badge)) = Badge::from_request_parts(head, desk).await;
        let Number(thing) = Number::from_request_parts(head, desk).await?;
        desk.is_hers(&badge, thing)?;
        Ok(Self { badge, thing })
    }
}

/// The photo. If the envelope says that it is too long, we say no at once. The limit of axum would
/// first read two million signs, and only then it would find out.
pub struct Photo(pub Bytes);

impl<S: Send + Sync> FromRequest<S> for Photo {
    type Rejection = No;

    async fn from_request(letter: Request, desk: &S) -> Result<Self, No> {
        if letter.body().size_hint().lower() > LONGEST_PHOTO as u64 {
            return Err(No(Refused::TooLong));
        }
        Ok(Self(Bytes::from_request(letter, desk).await?))
    }
}
