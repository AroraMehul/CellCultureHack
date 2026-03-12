FROM osrf/ros:humble-desktop

ENV DEBIAN_FRONTEND=noninteractive

# Install ROS 2 tools and simulation dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-humble-ur-simulation-gz \
    ros-humble-moveit \
    ros-humble-gazebo-ros-pkgs \
    python3-colcon-common-extensions \
    build-essential \
    git \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install Miniconda
ENV CONDA_DIR=/opt/conda
RUN curl -fsSL https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh -o /tmp/miniconda.sh && \
    bash /tmp/miniconda.sh -b -p ${CONDA_DIR} && \
    rm /tmp/miniconda.sh

ENV PATH=${CONDA_DIR}/bin:${PATH}

# Accept Anaconda Terms of Service and create conda environment for project
RUN conda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/main && \
    conda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/r && \
    conda update -y conda && \
    conda create -y -n cellculture-ros python=3.10 && \
    conda clean -a -y

# Install Python tooling inside the environment
RUN bash -lc "source ${CONDA_DIR}/etc/profile.d/conda.sh && \
    conda activate cellculture-ros && \
    pip install --no-cache-dir numpy pyyaml mypy ruff"

# Create workspace directory
WORKDIR /ros2_ws

# Default entrypoint: activate conda env and source ROS 2
COPY docker/ros_entrypoint.sh /ros_entrypoint.sh
RUN chmod +x /ros_entrypoint.sh

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]

