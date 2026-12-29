//! What a desk may ask for. actix-web calls this an extractor, as axum does.

use actix_web::dev::Payload;
use actix_web::error::JsonPayloadError;
use actix_web::http::StatusCode;
use actix_web::http::header::AUTHORIZATION;
use actix_web::{FromRequest, HttpRequest, HttpResponse, ResponseError, web};
use desk::{Desk, Refused};
use std::convert::Infallible;
use std::fmt;
use std::future::{Ready, ready};

/// Every *no* of the desk becomes an answer, in our own words.
#[derive(Debug)]
pub struct No(pub Refused);

impl fmt::Display for No {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.0.sorry().error)
    }
}

impl ResponseError for No {
    fn status_code(&self) -> StatusCode {
        StatusCode::from_u16(self.0.status()).unwrap_or(StatusCode::INTERNAL_SERVER_ERROR)
    }

    fn error_response(&self) -> HttpResponse {
        HttpResponse::build(self.status_code()).json(self.0.sorry())
    }
}

impl From<Refused> for No {
    fn from(refused: Refused) -> Self {
        Self(refused)
    }
}

impl From<JsonPayloadError> for No {
    fn from(why: JsonPayloadError) -> Self {
        Self(match why {
            JsonPayloadError::OverflowKnownLength { .. } | JsonPayloadError::Overflow { .. } => {
                Refused::TooLong
            }
            JsonPayloadError::ContentType => Refused::Kind,
            JsonPayloadError::Deserialize(why) if why.is_data() => Refused::Wrong,
            _ => Refused::NoJson,
        })
    }
}

/// Something is wrong with the rest of the letter. Is it only too long?
impl From<actix_web::Error> for No {
    fn from(why: actix_web::Error) -> Self {
        let status = why.as_response_error().status_code();
        let too_long = status == StatusCode::PAYLOAD_TOO_LARGE;
        Self(if too_long { Refused::TooLong } else { Refused::NoJson })
    }
}

/// The badge, or an empty word. The office decides whether it knows it.
pub struct Badge(pub String);

impl Badge {
    fn of(letter: &HttpRequest) -> Self {
        let field = letter.headers().get(AUTHORIZATION).and_then(|value| value.to_str().ok());
        Self(desk::badge(field).to_owned())
    }
}

impl FromRequest for Badge {
    type Error = Infallible;
    type Future = Ready<Result<Self, Infallible>>;

    fn from_request(letter: &HttpRequest, _: &mut Payload) -> Self::Future {
        ready(Ok(Self::of(letter)))
    }
}

/// The number in the path. If it is no number, there is nothing here.
pub struct Number(pub u32);

impl Number {
    fn of(letter: &HttpRequest) -> Result<Self, No> {
        let thing = letter.match_info().get("thing").and_then(|thing| thing.parse().ok());
        thing.map(Self).ok_or(No(Refused::Nothing))
    }
}

impl FromRequest for Number {
    type Error = No;
    type Future = Ready<Result<Self, No>>;

    fn from_request(letter: &HttpRequest, _: &mut Payload) -> Self::Future {
        ready(Self::of(letter))
    }
}

/// A badge and a thing that belong together. Whoever holds this slip has asked the office already.
pub struct Hers {
    pub badge: String,
    pub thing: u32,
}

impl Hers {
    fn of(letter: &HttpRequest) -> Result<Self, No> {
        let (Badge(badge), Number(thing)) = (Badge::of(letter), Number::of(letter)?);
        let desk = letter.app_data::<web::Data<Desk>>().ok_or(No(Refused::NotStored))?;
        desk.is_hers(&badge, thing)?;
        Ok(Self { badge, thing })
    }
}

impl FromRequest for Hers {
    type Error = No;
    type Future = Ready<Result<Self, No>>;

    fn from_request(letter: &HttpRequest, _: &mut Payload) -> Self::Future {
        ready(Self::of(letter))
    }
}
