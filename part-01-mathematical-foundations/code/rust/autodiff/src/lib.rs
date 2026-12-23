//! Chapter 1.6: automatic differentiation from scratch.
//!
//! Reverse mode records every operation on a tape (a Wengert list) and sweeps it
//! backwards once to get the whole gradient. Forward mode carries a dual number
//! through the computation and yields one directional derivative per pass.
//! Functions are written once, generically over [`Scalar`], and run unchanged on
//! `f64`, [`Dual`] and [`Var`].

use std::cell::RefCell;
use std::ops::{Add, Div, Mul, Neg, Sub};

/// The arithmetic a differentiable function may use.
pub trait Scalar:
    Copy
    + Add<Output = Self>
    + Sub<Output = Self>
    + Mul<Output = Self>
    + Div<Output = Self>
    + Neg<Output = Self>
{
    /// A constant of the same kind as `self` (for a `Var`, a new leaf on the same tape).
    fn constant(&self, c: f64) -> Self;
    fn sin(self) -> Self;
    fn exp(self) -> Self;
    fn ln(self) -> Self;
    fn tanh(self) -> Self;
    fn value(&self) -> f64;
}

impl Scalar for f64 {
    fn constant(&self, c: f64) -> Self {
        c
    }
    fn sin(self) -> Self {
        f64::sin(self)
    }
    fn exp(self) -> Self {
        f64::exp(self)
    }
    fn ln(self) -> Self {
        f64::ln(self)
    }
    fn tanh(self) -> Self {
        f64::tanh(self)
    }
    fn value(&self) -> f64 {
        *self
    }
}

// ---------------------------------------------------------------------------
// Forward mode
// ---------------------------------------------------------------------------

/// A dual number `val + dot * eps` with `eps * eps = 0`.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Dual {
    pub val: f64,
    pub dot: f64,
}

impl Add for Dual {
    type Output = Dual;
    fn add(self, o: Dual) -> Dual {
        Dual {
            val: self.val + o.val,
            dot: self.dot + o.dot,
        }
    }
}
impl Sub for Dual {
    type Output = Dual;
    fn sub(self, o: Dual) -> Dual {
        Dual {
            val: self.val - o.val,
            dot: self.dot - o.dot,
        }
    }
}
impl Mul for Dual {
    type Output = Dual;
    fn mul(self, o: Dual) -> Dual {
        Dual {
            val: self.val * o.val,
            dot: self.dot * o.val + self.val * o.dot,
        }
    }
}
impl Div for Dual {
    type Output = Dual;
    fn div(self, o: Dual) -> Dual {
        Dual {
            val: self.val / o.val,
            dot: (self.dot * o.val - self.val * o.dot) / (o.val * o.val),
        }
    }
}
impl Neg for Dual {
    type Output = Dual;
    fn neg(self) -> Dual {
        Dual {
            val: -self.val,
            dot: -self.dot,
        }
    }
}

impl Scalar for Dual {
    fn constant(&self, c: f64) -> Self {
        Dual { val: c, dot: 0.0 }
    }
    fn sin(self) -> Self {
        Dual {
            val: self.val.sin(),
            dot: self.val.cos() * self.dot,
        }
    }
    fn exp(self) -> Self {
        let e = self.val.exp();
        Dual {
            val: e,
            dot: e * self.dot,
        }
    }
    fn ln(self) -> Self {
        Dual {
            val: self.val.ln(),
            dot: self.dot / self.val,
        }
    }
    fn tanh(self) -> Self {
        let t = self.val.tanh();
        Dual {
            val: t,
            dot: (1.0 - t * t) * self.dot,
        }
    }
    fn value(&self) -> f64 {
        self.val
    }
}

// ---------------------------------------------------------------------------
// Reverse mode
// ---------------------------------------------------------------------------

/// One recorded operation: up to two parents and the local partial derivative for each.
/// A unary operation stores its parent twice with a zero second partial; a leaf points to itself.
#[derive(Clone, Copy)]
struct Node {
    parents: [usize; 2],
    partials: [f64; 2],
}

/// The tape: every operation in the order it was performed, which is a topological order.
#[derive(Default)]
pub struct Tape {
    nodes: RefCell<Vec<Node>>,
}

impl Tape {
    pub fn new() -> Self {
        Self::default()
    }

    /// A new input variable.
    pub fn var(&self, value: f64) -> Var<'_> {
        let index = self.len();
        self.push([index, index], [0.0, 0.0]);
        Var {
            tape: self,
            index,
            value,
        }
    }

    fn push(&self, parents: [usize; 2], partials: [f64; 2]) -> usize {
        let mut nodes = self.nodes.borrow_mut();
        nodes.push(Node { parents, partials });
        nodes.len() - 1
    }

    pub fn len(&self) -> usize {
        self.nodes.borrow().len()
    }

    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }
}

/// A value computed on a tape. Copying a `Var` copies a handle, not the graph.
#[derive(Clone, Copy)]
pub struct Var<'t> {
    tape: &'t Tape,
    index: usize,
    value: f64,
}

/// Adjoints of every tape entry up to the output: d(output) / d(entry).
pub struct Gradient(Vec<f64>);

impl Gradient {
    /// The derivative of the output with respect to `v` (zero if the output does not depend on it).
    pub fn wrt(&self, v: &Var) -> f64 {
        self.0.get(v.index).copied().unwrap_or(0.0)
    }
}

impl<'t> Var<'t> {
    fn unary(self, value: f64, partial: f64) -> Self {
        let index = self.tape.push([self.index, self.index], [partial, 0.0]);
        Var {
            tape: self.tape,
            index,
            value,
        }
    }

    fn binary(self, other: Self, value: f64, d_self: f64, d_other: f64) -> Self {
        assert!(
            std::ptr::eq(self.tape, other.tape),
            "variables from different tapes"
        );
        let index = self.tape.push([self.index, other.index], [d_self, d_other]);
        Var {
            tape: self.tape,
            index,
            value,
        }
    }

    /// Reverse sweep: one pass over the tape, from this output back to the inputs.
    pub fn grad(&self) -> Gradient {
        let nodes = self.tape.nodes.borrow();
        let mut adjoint = vec![0.0; self.index + 1];
        adjoint[self.index] = 1.0;
        for i in (0..=self.index).rev() {
            let a = adjoint[i];
            if a == 0.0 {
                continue;
            }
            let node = nodes[i];
            for k in 0..2 {
                adjoint[node.parents[k]] += node.partials[k] * a;
            }
        }
        Gradient(adjoint)
    }
}

impl<'t> Add for Var<'t> {
    type Output = Var<'t>;
    fn add(self, o: Self) -> Self {
        self.binary(o, self.value + o.value, 1.0, 1.0)
    }
}
impl<'t> Sub for Var<'t> {
    type Output = Var<'t>;
    fn sub(self, o: Self) -> Self {
        self.binary(o, self.value - o.value, 1.0, -1.0)
    }
}
impl<'t> Mul for Var<'t> {
    type Output = Var<'t>;
    fn mul(self, o: Self) -> Self {
        self.binary(o, self.value * o.value, o.value, self.value)
    }
}
impl<'t> Div for Var<'t> {
    type Output = Var<'t>;
    fn div(self, o: Self) -> Self {
        self.binary(
            o,
            self.value / o.value,
            1.0 / o.value,
            -self.value / (o.value * o.value),
        )
    }
}
impl<'t> Neg for Var<'t> {
    type Output = Var<'t>;
    fn neg(self) -> Self {
        self.unary(-self.value, -1.0)
    }
}

impl Scalar for Var<'_> {
    fn constant(&self, c: f64) -> Self {
        self.tape.var(c)
    }
    fn sin(self) -> Self {
        self.unary(self.value.sin(), self.value.cos())
    }
    fn exp(self) -> Self {
        let e = self.value.exp();
        self.unary(e, e)
    }
    fn ln(self) -> Self {
        self.unary(self.value.ln(), 1.0 / self.value)
    }
    fn tanh(self) -> Self {
        let t = self.value.tanh();
        self.unary(t, 1.0 - t * t)
    }
    fn value(&self) -> f64 {
        self.value
    }
}

// ---------------------------------------------------------------------------
// Gradients of functions written once
// ---------------------------------------------------------------------------

/// Full gradient by reverse mode: one recorded evaluation, one backward sweep.
pub fn gradient_reverse<F>(f: F, x: &[f64]) -> Vec<f64>
where
    F: for<'t> Fn(&[Var<'t>]) -> Var<'t>,
{
    let tape = Tape::new();
    let vars: Vec<Var> = x.iter().map(|&v| tape.var(v)).collect();
    let g = f(&vars).grad();
    vars.iter().map(|v| g.wrt(v)).collect()
}

/// Full gradient by forward mode: one pass per input, seeding that input's derivative with 1.
pub fn gradient_forward<F>(f: F, x: &[f64]) -> Vec<f64>
where
    F: Fn(&[Dual]) -> Dual,
{
    (0..x.len())
        .map(|i| {
            let duals: Vec<Dual> = x
                .iter()
                .enumerate()
                .map(|(j, &v)| Dual {
                    val: v,
                    dot: if i == j { 1.0 } else { 0.0 },
                })
                .collect();
            f(&duals).dot
        })
        .collect()
}

/// The chapter's running example: log(x1) + x1 x2 - sin(x2).
pub fn example<S: Scalar>(x1: S, x2: S) -> S {
    x1.ln() + x1 * x2 - x2.sin()
}

/// The Rosenbrock function in n dimensions: sum of 100 (x[i+1] - x[i]^2)^2 + (1 - x[i])^2.
pub fn rosenbrock<S: Scalar>(x: &[S]) -> S {
    let mut total = x[0].constant(0.0);
    for w in x.windows(2) {
        let (a, b) = (w[0], w[1]);
        let t = b - a * a;
        let u = a.constant(1.0) - a;
        total = total + a.constant(100.0) * t * t + u * u;
    }
    total
}

#[cfg(test)]
mod tests {
    use super::*;

    fn rosenbrock_grad_exact(x: &[f64]) -> Vec<f64> {
        let n = x.len();
        (0..n)
            .map(|i| {
                let mut g = 0.0;
                if i + 1 < n {
                    g += -400.0 * x[i] * (x[i + 1] - x[i] * x[i]) - 2.0 * (1.0 - x[i]);
                }
                if i > 0 {
                    g += 200.0 * (x[i] - x[i - 1] * x[i - 1]);
                }
                g
            })
            .collect()
    }

    #[test]
    fn example_gradient_both_modes() {
        let exact = [0.5 + 5.0, 2.0 - 5.0f64.cos()];
        let rev = gradient_reverse(|v| example(v[0], v[1]), &[2.0, 5.0]);
        let fwd = gradient_forward(|v| example(v[0], v[1]), &[2.0, 5.0]);
        for k in 0..2 {
            assert!((rev[k] - exact[k]).abs() < 1e-14);
            assert!((fwd[k] - exact[k]).abs() < 1e-14);
        }
    }

    #[test]
    fn tape_records_one_node_per_operation() {
        let tape = Tape::new();
        let (x1, x2) = (tape.var(2.0), tape.var(5.0));
        let f = example(x1, x2);
        assert_eq!(tape.len(), 7); // 2 inputs + ln, mul, add, sin, sub
        assert!((f.value() - (2.0f64.ln() + 10.0 - 5.0f64.sin())).abs() < 1e-14);
    }

    #[test]
    fn rosenbrock_matches_hand_derivation() {
        let x = [-1.2, 1.0, 0.3, -0.7, 2.0, 0.9];
        let exact = rosenbrock_grad_exact(&x);
        let rev = gradient_reverse(|v| rosenbrock(v), &x);
        let fwd = gradient_forward(rosenbrock, &x);
        for i in 0..x.len() {
            assert!((rev[i] - exact[i]).abs() < 1e-10, "reverse, component {i}");
            assert!((fwd[i] - exact[i]).abs() < 1e-10, "forward, component {i}");
        }
    }

    #[test]
    fn reverse_matches_central_differences() {
        // A function using every operation: exp, ln, tanh, sin, division, negation.
        fn g<S: Scalar>(v: &[S]) -> S {
            let one = v[0].constant(1.0);
            (one + (-v[0] * v[1]).exp()).ln() + v[2].tanh() / (one + v[0] * v[0]) - v[1].sin()
        }
        let x = [0.3, -1.1, 0.8];
        let rev = gradient_reverse(|v| g(v), &x);
        let h = 1e-6;
        for i in 0..x.len() {
            let (mut up, mut down) = (x, x);
            up[i] += h;
            down[i] -= h;
            let num = (g(&up) - g(&down)) / (2.0 * h);
            assert!(
                (rev[i] - num).abs() < 1e-8,
                "component {i}: {} vs {num}",
                rev[i]
            );
        }
    }

    #[test]
    fn unused_and_later_variables_have_zero_gradient() {
        let tape = Tape::new();
        let (a, b, unused) = (tape.var(1.5), tape.var(-2.0), tape.var(7.0));
        let f = a * b;
        let later = tape.var(3.0);
        let g = f.grad();
        assert_eq!(g.wrt(&a), -2.0);
        assert_eq!(g.wrt(&b), 1.5);
        assert_eq!(g.wrt(&unused), 0.0);
        assert_eq!(g.wrt(&later), 0.0);
    }
}
