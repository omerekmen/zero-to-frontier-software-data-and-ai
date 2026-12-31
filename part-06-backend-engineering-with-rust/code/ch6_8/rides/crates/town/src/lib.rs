//! What lies on the shelf, and in which district? Everybody may ask this, and everybody gets the same
//! answer. It may be a little old, because it changes with every find.

use axum::Router;
use axum::http::StatusCode;
use axum::http::header::{CACHE_CONTROL, CONTENT_TYPE};
use axum::response::{IntoResponse, Response};
use axum::routing::get;
use board::Board;
use notes::Together;
use sqlx::postgres::PgPool;
use sqlx::types::time::Date;
use std::sync::Arc;
use std::time::Duration;

/// As long as this, nobody asks the shelf. After that, one of us does.
pub const FRESH: Duration = Duration::from_mins(1);
/// And if the shelf does not answer, or if nobody has come for a while, this old page is still better
/// than none.
pub const USABLE: Duration = Duration::from_hours(1);

/// Everything that has not gone yet, by district and kind, and already as a text.
pub const QUESTION: &str = "
    SELECT coalesce(json_agg(row), '[]')::text FROM (
        SELECT district, split_part(what, ' ', -1) AS kind, count(*)
        FROM things JOIN rides USING (ride)
        WHERE things.day > $1
        GROUP BY district, kind
        ORDER BY count(*) DESC, district, kind
    ) AS row";

/// The page of the whole town.
pub struct Town {
    lines: PgPool,
    board: Board,
    since: Date,
    ages: (Duration, Duration),
    together: Together<(), Result<Page, Down>>,
}

/// The page as JSON, and how long it stays fresh.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Page {
    /// For every district and kind: so many things.
    pub text: Arc<str>,
    /// Whoever keeps it may keep it for so long, and not longer.
    pub fresh: Duration,
}

/// The shelf does not answer, and nobody remembers anything.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Down;

impl Town {
    /// What was found after this day is still here. The page may be so old, as in [`FRESH`] and
    /// [`USABLE`].
    #[must_use]
    pub fn new(lines: PgPool, board: Board, since: Date, ages: (Duration, Duration)) -> Self {
        Self { lines, board, since, ages, together: Together::default() }
    }

    /// First we look who is on his way already in this house, then what stands on
    /// the board of all houses, and only then we go to the shelf.
    ///
    /// # Errors
    /// [`Down`]
    pub async fn page(&self) -> Result<Page, Down> {
        let (lines, board, ages) = (self.lines.clone(), self.board.clone(), self.ages);
        let since = self.since;
        let shelf = async move || {
            let page = sqlx::query_scalar::<_, String>(QUESTION).bind(since);
            page.fetch_one(&lines).await.map_err(|_| Down)
        };
        let go = || async move {
            let (text, fresh) = board.roughly("town", ages, shelf).await?;
            Ok(Page { text: text.into(), fresh })
        };
        self.together.ask((), go).await.unwrap_or(Err(Down))
    }
}

/// Everybody may come in here. The browser may remember the page, too, but only for the rest of the
/// time. Otherwise, a copy of a copy would be older than we have promised.
pub fn door(town: Arc<Town>) -> Router {
    let page = async move || -> Response {
        let Ok(Page { text, fresh }) = town.page().await else {
            return StatusCode::SERVICE_UNAVAILABLE.into_response();
        };
        let keep = format!("public, max-age={}", fresh.as_secs());
        let told = [(CONTENT_TYPE, "application/json".to_owned()), (CACHE_CONTROL, keep)];
        (told, text.to_string()).into_response()
    };
    Router::new().route("/v1/shelf", get(page))
}
