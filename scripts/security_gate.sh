#!/bin/shset -eu
# Synthetic lab gate; pytest failures stop this job.
python -m pytest -q
