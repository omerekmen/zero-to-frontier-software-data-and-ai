//! The two posteriors of the chapter, written out with their gradients.

use crate::{Matrix, nuts::Target};
use std::{io, path::Path};

/// Eight schools (Rubin, 1981): effect_j = mu + tau z_j, x = (z_1, ..., z_8, mu, log tau).
pub struct Schools(pub Matrix);

impl Target for Schools {
    fn size(&self) -> usize {
        10
    }

    fn height(&self, x: &[f64], gradient: &mut [f64]) -> f64 {
        let (mu, tau) = (x[8], x[9].exp());
        let ratio = (tau / 5.0).powi(2);
        let (mut height, mut pulls, mut by_tau) = (0.0, 0.0, 0.0);
        for (j, row) in self.0.iter().enumerate() {
            let rest = row[0] - mu - tau * x[j];
            let pull = rest / (row[1] * row[1]);
            height -= 0.5 * (rest * pull + x[j] * x[j]);
            gradient[j] = tau * pull - x[j];
            pulls += pull;
            by_tau += pull * x[j];
        }
        gradient[8] = pulls - mu / 25.0;
        gradient[9] = tau * by_tau + 1.0 - 2.0 * ratio / (1.0 + ratio);
        height - mu * mu / 50.0 - ratio.ln_1p() + x[9]
    }
}

/// The radon in 919 houses: x = (level, uranium, first floor, log spread, log noise, and
/// one standard normal number per county), as in python/radon_model.py.
pub struct Radon {
    houses: Vec<(usize, f64, f64)>,
    uranium: Vec<f64>,
}

impl Radon {
    pub fn read(folder: impl AsRef<Path>) -> io::Result<Self> {
        let houses = Matrix::read_csv(folder.as_ref().join("houses.csv"))?;
        let uranium = Matrix::read_csv(folder.as_ref().join("uranium.csv"))?.data;
        let houses = houses.iter().map(|h| (h[0] as usize, h[1], h[2])).collect();
        Ok(Self { houses, uranium })
    }

    /// The five shared numbers and the level of every county.
    pub fn readable(&self, x: &[f64]) -> Vec<f64> {
        let mut out = vec![x[0], x[1], x[2], x[3].exp(), x[4].exp()];
        let levels = self.uranium.iter().zip(&x[5..]);
        out.extend(levels.map(|(u, z)| x[0] + x[1] * u + x[3].exp() * z));
        out
    }
}

impl Target for Radon {
    fn size(&self) -> usize {
        5 + self.uranium.len()
    }

    fn height(&self, x: &[f64], gradient: &mut [f64]) -> f64 {
        let (tau, noise) = (x[3].exp(), x[4].exp());
        let precision = 1.0 / (noise * noise);
        gradient.fill(0.0);
        let (mut fit, mut by_floor) = (0.0, 0.0);
        let (_, by_county) = gradient.split_at_mut(5);
        for &(county, floor, y) in &self.houses {
            let level = x[0] + x[1] * self.uranium[county] + tau * x[5 + county];
            let rest = y - level - x[2] * floor;
            fit += rest * rest;
            by_floor += floor * rest;
            by_county[county] += rest * precision;
        }
        let (mut total, mut by_uranium, mut by_spread, mut squares) = (0.0, 0.0, 0.0, 0.0);
        for ((pull, u), z) in by_county.iter_mut().zip(&self.uranium).zip(&x[5..]) {
            total += *pull;
            by_uranium += *pull * u;
            by_spread += *pull * z;
            squares += z * z;
            *pull = tau * *pull - z;
        }
        fit *= precision;
        gradient[0] = total - x[0] / 100.0;
        gradient[1] = by_uranium - x[1] / 100.0;
        gradient[2] = by_floor * precision - x[2] / 100.0;
        gradient[3] = tau * by_spread - tau * tau + 1.0;
        let n = self.houses.len() as f64;
        gradient[4] = fit - n - noise * noise / 4.0 + 1.0;
        let priors = (x[0] * x[0] + x[1] * x[1] + x[2] * x[2]) / 100.0;
        let priors = priors + tau * tau + noise * noise / 4.0 + squares;
        -0.5 * (fit + priors) + x[3] - (n - 1.0) * x[4]
    }
}
