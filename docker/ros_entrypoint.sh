#!/usr/bin/env bash
set -e

# Setup ROS 2 environment
if [ -f "/opt/ros/humble/setup.bash" ]; then
  source /opt/ros/humble/setup.bash
fi

# Setup conda
if [ -f "/opt/conda/etc/profile.d/conda.sh" ]; then
  source /opt/conda/etc/profile.d/conda.sh
  conda activate cellculture-ros || true
fi

exec "$@"

