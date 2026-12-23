//! Chapter 2.10: ride-data functions written in Rust and compiled into the Python module
//! `ridekit._ridekit` with PyO3. maturin builds the module into a wheel, and Python imports it
//! through the package `ridekit` (see `python/ridekit/`).

use arrow_array::cast::AsArray;
use arrow_array::types::Float64Type;
use arrow_array::{Array, ArrayRef, Float64Array};
use arrow_schema::{DataType, Field};
use numpy::{IntoPyArray, PyArray1, PyReadonlyArray1};
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3_arrow::PyChunkedArray;
use pyo3_arrow::error::PyArrowResult;
use pyo3_arrow::input::AnyArray;
use std::sync::Arc;

/// The tariff behind the generated rides of chapter 2.4: city, base fare and price per km.
pub const TARIFF: [(&str, f64, f64); 5] = [
    ("Lisbon", 3.25, 0.95),
    ("Porto", 3.00, 0.90),
    ("Madrid", 3.50, 1.10),
    ("Seville", 2.90, 0.85),
    ("Valencia", 3.10, 0.92),
];

/// Base fare and price per km of a city, or `None` for a city the tariff does not have.
pub fn tariff(city: &str) -> Option<(f64, f64)> {
    TARIFF.iter().find(|t| t.0 == city).map(|t| (t.1, t.2))
}

/// Exponential moving average: `out[0] = x[0]`, `out[i] = alpha x[i] + (1 - alpha) out[i - 1]`.
/// Each value depends on the one before, so the loop cannot be split into independent pieces.
pub fn ema_slice(x: &[f64], alpha: f64) -> Vec<f64> {
    let mut out = Vec::with_capacity(x.len());
    let Some(&first) = x.first() else {
        return out;
    };
    let mut prev = first;
    for &v in x {
        prev = alpha * v + (1.0 - alpha) * prev;
        out.push(prev);
    }
    out
}

/// The expected fare of one ride.
#[pyfunction]
fn fare(city: &str, distance_km: f64) -> PyResult<f64> {
    let (base, per_km) =
        tariff(city).ok_or_else(|| PyValueError::new_err(format!("unknown city {city:?}")))?;
    if distance_km.is_nan() || distance_km < 0.0 {
        return Err(PyValueError::new_err(format!(
            "distance_km must be zero or more, got {distance_km}"
        )));
    }
    Ok(base + per_km * distance_km)
}

/// Expected fares for many rides at once. Cities are given as positions in the tariff
/// (0 = Lisbon, ..., 4 = Valencia); both arrays are read in place.
#[pyfunction]
fn fares<'py>(
    py: Python<'py>,
    city_codes: PyReadonlyArray1<'py, i64>,
    distance_km: PyReadonlyArray1<'py, f64>,
) -> PyResult<Bound<'py, PyArray1<f64>>> {
    let (codes, km) = (city_codes.as_slice()?, distance_km.as_slice()?);
    if codes.len() != km.len() {
        return Err(PyValueError::new_err(
            "city_codes and distance_km differ in length",
        ));
    }
    let mut out = Vec::with_capacity(km.len());
    for (&code, &d) in codes.iter().zip(km) {
        let (_, base, per_km) = usize::try_from(code)
            .ok()
            .and_then(|i| TARIFF.get(i))
            .ok_or_else(|| PyValueError::new_err(format!("city code {code} is not 0 to 4")))?;
        out.push(base + per_km * d);
    }
    Ok(out.into_pyarray(py))
}

/// The sum of a Python sequence of floats, converted to a `Vec` first.
#[pyfunction]
fn total_list(values: Vec<f64>) -> f64 {
    values.iter().sum()
}

/// The sum of a NumPy array of float64, read where it lies.
#[pyfunction]
fn total_numpy(values: PyReadonlyArray1<'_, f64>) -> PyResult<f64> {
    Ok(values.as_slice()?.iter().sum())
}

/// Exponential moving average of a NumPy array. With `release_gil`, other Python threads may
/// run while Rust computes.
#[pyfunction]
#[pyo3(signature = (values, alpha, release_gil = true))]
fn ema<'py>(
    py: Python<'py>,
    values: PyReadonlyArray1<'py, f64>,
    alpha: f64,
    release_gil: bool,
) -> PyResult<Bound<'py, PyArray1<f64>>> {
    if !(0.0..=1.0).contains(&alpha) {
        return Err(PyValueError::new_err(format!(
            "alpha must be between 0 and 1, got {alpha}"
        )));
    }
    let x = values.as_slice()?;
    let out = if release_gil {
        py.detach(|| ema_slice(x, alpha))
    } else {
        ema_slice(x, alpha)
    };
    Ok(out.into_pyarray(py))
}

/// Count, mean and variance of a stream of numbers, updated as values arrive (Welford's method).
#[pyclass(module = "ridekit")]
#[derive(Default)]
struct RunningStats {
    n: u64,
    mean: f64,
    m2: f64,
}

#[pymethods]
impl RunningStats {
    #[new]
    fn new() -> Self {
        Self::default()
    }

    /// Add one value.
    fn push(&mut self, x: f64) {
        self.n += 1;
        let d = x - self.mean;
        self.mean += d / self.n as f64;
        self.m2 += d * (x - self.mean);
    }

    /// Add every value of a NumPy array of float64.
    fn extend(&mut self, values: PyReadonlyArray1<'_, f64>) -> PyResult<()> {
        for &x in values.as_slice()? {
            self.push(x);
        }
        Ok(())
    }

    /// Fold in the statistics of another stream (the pairwise formula of Chan, Golub and LeVeque).
    fn merge(&mut self, other: PyRef<'_, Self>) {
        if other.n == 0 {
            return;
        }
        let n = self.n + other.n;
        let d = other.mean - self.mean;
        self.mean += d * other.n as f64 / n as f64;
        self.m2 += other.m2 + d * d * (self.n as f64) * (other.n as f64) / n as f64;
        self.n = n;
    }

    #[getter]
    fn count(&self) -> u64 {
        self.n
    }

    #[getter]
    fn mean(&self) -> f64 {
        if self.n == 0 { f64::NAN } else { self.mean }
    }

    /// The sample variance, dividing by n - 1.
    #[getter]
    fn variance(&self) -> f64 {
        if self.n < 2 {
            f64::NAN
        } else {
            self.m2 / (self.n - 1) as f64
        }
    }

    fn __repr__(&self) -> String {
        format!(
            "RunningStats(count={}, mean={:.4}, variance={:.4})",
            self.n,
            self.mean(),
            self.variance()
        )
    }
}

/// Base fare and price per km for each row of an Arrow string array; null where the city is null.
fn tariff_rows(cities: &ArrayRef) -> PyResult<Vec<Option<(f64, f64)>>> {
    let look = |c: Option<&str>| -> PyResult<Option<(f64, f64)>> {
        match c {
            None => Ok(None),
            Some(c) => tariff(c)
                .map(Some)
                .ok_or_else(|| PyValueError::new_err(format!("unknown city {c:?}"))),
        }
    };
    match cities.data_type() {
        DataType::Utf8 => cities.as_string::<i32>().iter().map(look).collect(),
        DataType::LargeUtf8 => cities.as_string::<i64>().iter().map(look).collect(),
        DataType::Utf8View => cities.as_string_view().iter().map(look).collect(),
        other => Err(PyValueError::new_err(format!(
            "cities must be strings, got Arrow type {other}"
        ))),
    }
}

/// Expected fares from two Arrow columns, such as Polars Series or PyArrow arrays, received
/// without copying through the Arrow PyCapsule interface. Returns an Arrow chunked array with
/// nulls where an input is null.
#[pyfunction]
fn fare_arrow(
    py: Python<'_>,
    cities: AnyArray,
    distance_km: AnyArray,
) -> PyArrowResult<PyChunkedArray> {
    let (cities, _) = cities.into_chunked_array()?.into_inner();
    let (km, _) = distance_km.into_chunked_array()?.into_inner();
    let lengths = |c: &[ArrayRef]| c.iter().map(|a| a.len()).collect::<Vec<_>>();
    if lengths(&cities) != lengths(&km) {
        return Err(
            PyValueError::new_err("the two columns are chunked differently; rechunk them").into(),
        );
    }
    let chunks = py.detach(|| -> PyResult<Vec<ArrayRef>> {
        cities
            .iter()
            .zip(&km)
            .map(|(c, d)| {
                let d = d.as_primitive_opt::<Float64Type>().ok_or_else(|| {
                    PyValueError::new_err(format!(
                        "distance_km must be float64, got {}",
                        d.data_type()
                    ))
                })?;
                let out: Float64Array = tariff_rows(c)?
                    .into_iter()
                    .zip(d.iter())
                    .map(|(t, d)| Some(t?.0 + t?.1 * d?))
                    .collect();
                Ok(Arc::new(out) as ArrayRef)
            })
            .collect()
    })?;
    let field = Arc::new(Field::new("fare", DataType::Float64, true));
    Ok(PyChunkedArray::try_new(chunks, field)?)
}

/// Where the first chunk of a float64 Arrow column keeps its numbers, to check from Python that
/// nothing was copied on the way in.
#[pyfunction]
fn values_address(values: AnyArray) -> PyArrowResult<usize> {
    let (chunks, _) = values.into_chunked_array()?.into_inner();
    let first = chunks
        .first()
        .and_then(|c| c.as_primitive_opt::<Float64Type>())
        .ok_or_else(|| PyValueError::new_err("expected a non-empty float64 column"))?;
    Ok(first.values().as_ptr() as usize)
}

/// The module Python imports as `ridekit._ridekit`.
#[pymodule]
mod _ridekit {
    #[pymodule_export]
    use super::{
        RunningStats, ema, fare, fare_arrow, fares, total_list, total_numpy, values_address,
    };
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn tariff_knows_the_five_cities() {
        assert_eq!(tariff("Madrid"), Some((3.50, 1.10)));
        assert_eq!(tariff("Paris"), None);
    }

    #[test]
    fn ema_starts_at_the_first_value_and_follows_the_recurrence() {
        let out = ema_slice(&[10.0, 20.0, 20.0], 0.5);
        assert_eq!(out, vec![10.0, 15.0, 17.5]);
        assert!(ema_slice(&[], 0.5).is_empty());
    }
}
