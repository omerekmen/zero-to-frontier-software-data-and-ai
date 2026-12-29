//! Answers of those who have good news.

use crate::page::{Gives, Page};
use crate::promise::Shape;
use axum::Json;
use axum::response::sse::{Event, KeepAlive, Sse};
use axum::response::{IntoResponse, Response};
use futures_util::{Stream, StreamExt};
use serde::Serialize;
use std::marker::PhantomData;

impl<T: Shape> Gives for Json<T> {
    fn gives(page: &mut Page<'_>) {
        let shape = T::shape(page.names());
        page.answer(200, "Here it is", &shape);
    }
}

/// One letter after the other, and the line stays open.
#[derive(Debug)]
pub struct Letters<T>(Response, PhantomData<T>);

impl<T: Shape + Serialize> Letters<T> {
    /// Every letter has a number. Whoever has lost the line says which one he has read last. If
    /// there is no news, we say so every 15 seconds. Otherwise, nobody could tell silence from a
    /// line that is cut.
    pub fn new(name: &'static str, news: impl Stream<Item = (String, T)> + Send + 'static) -> Self {
        let events =
            news.map(move |(id, letter)| Event::default().id(id).event(name).json_data(letter));
        let answer = Sse::new(events).keep_alive(KeepAlive::default());
        Self(answer.into_response(), PhantomData)
    }
}

impl<T> IntoResponse for Letters<T> {
    fn into_response(self) -> Response {
        self.0
    }
}

impl<T: Shape> Gives for Letters<T> {
    fn gives(page: &mut Page<'_>) {
        let shape = T::shape(page.names());
        page.stream(200, "First what you have missed, and then everything new", &shape);
    }
}

/// One line for every good end, and it goes to the envelope and to the paper.
#[macro_export]
macro_rules! answers {
    ($(#[$about:meta])+ $vis:vis enum $name:ident($letter:ty) {
        $($which:ident => $status:literal $told:literal,)+
    }) => {
        $(#[$about])+
        #[derive(Debug, Clone, PartialEq, Eq)]
        $vis enum $name {
            $(#[doc = $told] $which($letter),)+
        }

        impl axum::response::IntoResponse for $name {
            fn into_response(self) -> axum::response::Response {
                let (status, letter) = match self {
                    $(Self::$which(letter) => ($status, letter),)+
                };
                let status = axum::http::StatusCode::from_u16(status).unwrap_or_default();
                (status, axum::Json(letter)).into_response()
            }
        }

        impl $crate::Gives for $name {
            fn gives(page: &mut $crate::Page<'_>) {
                let shape = <$letter as $crate::Shape>::shape(page.names());
                $(page.answer($status, $told, &shape);)+
            }
        }
    };
}
