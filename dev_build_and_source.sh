#!/usr/bin/env bash
set -eo pipefail

# Convenience script to build the ROS 2 workspace and source the overlay.
# Intended to be run INSIDE the Docker container.

cd /ros2_ws

echo "[dev_build_and_source] Building ROS 2 workspace..."
colcon build

echo "[dev_build_and_source] Sourcing install/setup.bash..."
# The colcon-generated setup scripts rely on some variables that may be unset,
# so we avoid `set -u` (nounset) here.
source /ros2_ws/install/setup.bash

echo "[dev_build_and_source] Done. Your shell now has the workspace overlayed."

