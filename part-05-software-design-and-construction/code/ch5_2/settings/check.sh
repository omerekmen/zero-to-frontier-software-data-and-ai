#!/bin/sh
# The formatter and the linter for a whole folder, always in the same version.
uvx ruff@0.17.7 format .
uvx ruff@0.17.7 check .
