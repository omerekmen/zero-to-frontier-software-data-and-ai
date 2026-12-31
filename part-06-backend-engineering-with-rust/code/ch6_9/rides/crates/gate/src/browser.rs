//! A browser is not a program of ours: it sends our cookie with every letter to our house, even if a
//! page of somebody else has written this letter. So whoever comes with a cookie and wants to change
//! something has to come from a page of our own.

use crate::sorry::Sorry;
use axum::extract::{Request, State};
use axum::http::header::{AUTHORIZATION, COOKIE, ORIGIN, SET_COOKIE};
use axum::http::{HeaderMap, HeaderName, HeaderValue};
use axum::middleware::Next;
use axum::response::{IntoResponse, Response};
use porter::Porter;
use std::sync::Arc;

/// With this beginning, the browser promises us: only over a line that nobody can read, only from this
/// very house, and only for the whole house.
const NAME: &str = "__Host-badge";

/// This letter comes out of a browser, from a page of our own.
#[derive(Debug, Clone, Copy)]
pub(crate) struct Browser;

/// The cookie. No script can read it (`HttpOnly`), it never goes over an open line (`Secure`), and it
/// does not come along if a page of somebody else sends a form (`SameSite`).
pub(crate) fn cookie(badge: &str, seconds: u64) -> [(HeaderName, String); 1] {
    let words = "Path=/; Secure; HttpOnly; SameSite=Lax";
    [(SET_COOKIE, format!("{NAME}={badge}; Max-Age={seconds}; {words}"))]
}

/// The badge out of the cookies. If somebody has slipped in a second one, we take neither.
fn badge(headers: &HeaderMap) -> Option<&str> {
    let mut ours = headers
        .get_all(COOKIE)
        .iter()
        .filter_map(|cookies| cookies.to_str().ok())
        .flat_map(|cookies| cookies.split("; "))
        .filter_map(|cookie| cookie.strip_prefix(NAME)?.strip_prefix('='));
    let badge = ours.next()?;
    ours.next().is_none().then_some(badge)
}

/// Stands in front of the whole house, also in front of the doors of chapter 6.4. Behind it, there is
/// only one way to show a badge.
pub async fn only_from_our_own_pages(
    State(porter): State<Arc<Porter>>,
    mut letter: Request,
    next: Next,
) -> Response {
    let headers = letter.headers();
    let ours =
        headers.get(ORIGIN).map(|origin| origin.as_bytes() == porter.site().origin.as_bytes());
    let cookie = badge(headers).filter(|_| !headers.contains_key(AUTHORIZATION)).map(str::to_owned);
    let changes = !letter.method().is_safe();
    // `Some(false)` is a page of somebody else. `None` is no page at all, and then nobody may send us
    // a cookie either.
    if changes && (ours == Some(false) || (cookie.is_some() && ours.is_none())) {
        return Sorry::NotFromThere.into_response();
    }
    if ours == Some(true) {
        letter.extensions_mut().insert(Browser);
    }
    if let Some(badge) =
        cookie.and_then(|badge| HeaderValue::try_from(format!("Bearer {badge}")).ok())
    {
        letter.headers_mut().insert(AUTHORIZATION, badge);
    }
    next.run(letter).await
}
