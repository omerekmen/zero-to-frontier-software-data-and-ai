//! Chapter 2.10: checks for the exercises, compiled into the Python module `ridekit_exercises`.

use _ridekit as ridekit; // the chapter's crate; its library is named _ridekit in its Cargo.toml
use arrow_array::cast::AsArray;
use arrow_array::types::Float64Type;
use arrow_array::{Array, ArrayRef, Float64Array};
use arrow_schema::{DataType, Field};
use numpy::{PyArray2, PyArrayMethods, PyReadonlyArray1, PyReadonlyArray2};
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3_arrow::PyChunkedArray;
use pyo3_arrow::error::PyArrowResult;
use pyo3_arrow::input::AnyRecordBatch;
use rayon::prelude::*;
use std::collections::HashMap;
use std::sync::Arc;

/// Exercise L3.1: rides per city, from a list of city names, as a dict.
#[pyfunction]
fn count_by_city(cities: Vec<String>) -> HashMap<String, u64> {
    let mut counts = HashMap::new();
    for c in cities {
        *counts.entry(c).or_insert(0) += 1;
    }
    counts
}

/// Exercise L3.2: a fare from a city code with no range check, so a bad code panics.
#[pyfunction]
fn fare_unchecked(code: usize, distance_km: f64) -> f64 {
    let (_, base, per_km) = ridekit::TARIFF[code];
    base + per_km * distance_km
}

/// Exercise L4.3, first attempt: rows in parallel, results gathered with `flat_map_iter`.
#[pyfunction]
fn ema_rows_collect<'py>(
    py: Python<'py>,
    values: PyReadonlyArray2<'py, f64>,
    alpha: f64,
) -> PyResult<Bound<'py, PyArray2<f64>>> {
    let (rows, cols) = values.as_array().dim();
    let data = values.as_slice()?; // C-contiguous: row r is data[r * cols..(r + 1) * cols]
    let out: Vec<f64> = py.detach(|| {
        data.par_chunks(cols.max(1))
            .flat_map_iter(|row| ridekit::ema_slice(row, alpha))
            .collect()
    });
    numpy::PyArray1::from_vec(py, out).reshape([rows, cols])
}

/// The moving average of one row, written into `out` instead of a new `Vec`.
fn ema_into(x: &[f64], alpha: f64, out: &mut [f64]) {
    let mut prev = x.first().copied().unwrap_or(0.0);
    for (o, &v) in out.iter_mut().zip(x) {
        prev = alpha * v + (1.0 - alpha) * prev;
        *o = prev;
    }
}

/// Exercise L4.3: the moving average of every row of a 2-D array, rows in parallel with the GIL
/// released, each thread writing its rows straight into one preallocated output.
#[pyfunction]
fn ema_rows<'py>(
    py: Python<'py>,
    values: PyReadonlyArray2<'py, f64>,
    alpha: f64,
) -> PyResult<Bound<'py, PyArray2<f64>>> {
    let (rows, cols) = values.as_array().dim();
    let data = values.as_slice()?;
    let mut out = vec![0.0; rows * cols];
    py.detach(|| {
        out.par_chunks_mut(cols.max(1))
            .zip(data.par_chunks(cols.max(1)))
            .for_each(|(o, x)| ema_into(x, alpha, o));
    });
    numpy::PyArray1::from_vec(py, out).reshape([rows, cols])
}

/// Exercise L4.4: RunningStats that can be pickled, and so sent to another process.
#[pyclass(module = "ridekit_exercises")]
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

    fn extend(&mut self, values: PyReadonlyArray1<'_, f64>) -> PyResult<()> {
        for &x in values.as_slice()? {
            self.n += 1;
            let d = x - self.mean;
            self.mean += d / self.n as f64;
            self.m2 += d * (x - self.mean);
        }
        Ok(())
    }

    #[getter]
    fn count(&self) -> u64 {
        self.n
    }

    #[getter]
    fn mean(&self) -> f64 {
        self.mean
    }

    /// What pickle stores: the three numbers that define the state.
    fn __getstate__(&self) -> (u64, f64, f64) {
        (self.n, self.mean, self.m2)
    }

    /// What pickle calls on a fresh object made by `__new__` to restore the state.
    fn __setstate__(&mut self, state: (u64, f64, f64)) {
        (self.n, self.mean, self.m2) = state;
    }
}

/// Exercise L5.5: fares from a whole table, such as a Polars DataFrame, by column name.
#[pyfunction]
fn fare_table(py: Python<'_>, table: AnyRecordBatch) -> PyArrowResult<PyChunkedArray> {
    let reader = table.into_reader()?;
    let schema = reader.schema();
    let (ci, di) = (schema.index_of("city")?, schema.index_of("distance_km")?);
    let mut chunks: Vec<ArrayRef> = Vec::new();
    for batch in reader {
        let batch = batch?;
        let (cities, km) = (batch.column(ci).clone(), batch.column(di).clone());
        let chunk = py.detach(|| -> PyResult<ArrayRef> {
            let km = km
                .as_primitive_opt::<Float64Type>()
                .ok_or_else(|| PyValueError::new_err("distance_km must be float64"))?;
            let names: Vec<Option<&str>> = match cities.data_type() {
                DataType::Utf8View => cities.as_string_view().iter().collect(),
                DataType::Utf8 => cities.as_string::<i32>().iter().collect(),
                DataType::LargeUtf8 => cities.as_string::<i64>().iter().collect(),
                other => return Err(PyValueError::new_err(format!("city is {other}"))),
            };
            let out: Float64Array = names
                .iter()
                .zip(km.iter())
                .map(|(c, d)| {
                    let (base, per_km) = ridekit::tariff((*c)?)?;
                    Some(base + per_km * d?)
                })
                .collect();
            Ok(Arc::new(out) as ArrayRef)
        })?;
        chunks.push(chunk);
    }
    let field = Arc::new(Field::new("fare", DataType::Float64, true));
    Ok(PyChunkedArray::try_new(chunks, field)?)
}

#[pymodule]
mod ridekit_exercises {
    #[pymodule_export]
    use super::{
        RunningStats, count_by_city, ema_rows, ema_rows_collect, fare_table, fare_unchecked,
    };
}
