//! One morning in the Café Padrão: the 23 patterns, in the way of Rust.

mod abstract_factory;
mod adapter;
mod bridge;
mod builder;
mod chain_of_responsibility;
mod command;
mod composite;
mod decorator;
mod facade;
mod factory_method;
mod flyweight;
mod interpreter;
mod iterator;
mod mediator;
mod memento;
mod observer;
mod prototype;
mod proxy;
mod singleton;
mod state;
mod strategy;
mod template_method;
mod visitor;

type Show = fn() -> Vec<String>;

/// In the order of the book: how things are made, how they fit, how they work together.
pub const SCENES: [(&str, Show); 23] = [
    ("abstract factory", abstract_factory::show),
    ("builder", builder::show),
    ("factory method", factory_method::show),
    ("prototype", prototype::show),
    ("singleton", singleton::show),
    ("adapter", adapter::show),
    ("bridge", bridge::show),
    ("composite", composite::show),
    ("decorator", decorator::show),
    ("facade", facade::show),
    ("flyweight", flyweight::show),
    ("proxy", proxy::show),
    ("chain of responsibility", chain_of_responsibility::show),
    ("command", command::show),
    ("interpreter", interpreter::show),
    ("iterator", iterator::show),
    ("mediator", mediator::show),
    ("memento", memento::show),
    ("observer", observer::show),
    ("state", state::show),
    ("strategy", strategy::show),
    ("template method", template_method::show),
    ("visitor", visitor::show),
];

pub fn all() -> String {
    let mut text = String::new();
    for (name, show) in SCENES {
        text += &format!("{name}\n");
        for line in show() {
            text += &format!("  {line}\n");
        }
    }
    text
}
