//! All pages together.

use crate::page::{Page, Told};
use crate::promise::Names;
use axum::Router;
use axum::handler::Handler;
use axum::http::Method;
use axum::routing::{MethodFilter, on};
use serde_json::{Map, Value, json};

/// The router and the paper, and they grow together. So nothing can stand in only one of them.
#[derive(Debug)]
pub struct Book<S> {
    router: Router<S>,
    pages: Map<String, Value>,
    names: Names,
}

impl<S: Clone + Send + Sync + 'static> Default for Book<S> {
    fn default() -> Self {
        Self { router: Router::new(), pages: Map::new(), names: Names::default() }
    }
}

impl<S: Clone + Send + Sync + 'static> Book<S> {
    /// One more page. Its name becomes the name of a function in the programs of others, so it is
    /// a promise, too.
    ///
    /// # Panics
    /// If the method is a strange one, such as `CONNECT`. This happens in the morning, or never.
    #[must_use]
    pub fn page<H, T, A>(self, name: &str, how: &Method, path: &str, about: &str, who: H) -> Self
    where
        H: Handler<T, S> + Told<A>,
        T: 'static,
    {
        let Self { router, mut pages, mut names } = self;
        let mut page = Page::new(&mut names);
        H::tell(&mut page);
        let page = page.done(name, about);
        let address = pages.entry(path).or_insert_with(|| json!({}));
        address[how.as_str().to_ascii_lowercase()] = page;
        let how = MethodFilter::try_from(how.clone()).expect("a method that everybody knows");
        Self { router: router.route(path, on(how, who)), pages, names }
    }

    /// The router, and the paper that belongs to it.
    pub fn close(self, title: &str, version: &str, about: &str) -> (Router<S>, Value) {
        let Self { router, pages, names } = self;
        let names: Map<_, _> =
            names.0.into_iter().map(|(name, shape)| (name.to_owned(), shape)).collect();
        let badge = json!({"type": "http", "scheme": "bearer"});
        let paper = json!({
            "openapi": "3.2.0",
            "info": {"title": title, "version": version, "description": about},
            "paths": pages,
            "components": {"securitySchemes": {"badge": badge}, "schemas": names},
        });
        (router, paper)
    }
}
