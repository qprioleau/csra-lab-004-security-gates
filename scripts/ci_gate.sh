#!/bin/sh
set -eu
docker build -f Dockerfile.ci -t csra-lab-004-ci .
docker run --rm --network none csra-lab-004-ci
