### Cell Culture Protocol Engine – Sim-to-Real Stack

This repository contains a ROS 2 Humble, simulation-first stack for automating T-flask workflows with a UR arm and Robotiq gripper. The environment is designed to run entirely inside Docker with an internal conda environment so that the host OS remains clean and the same container layout can later be used on NVIDIA Jetson Orin.

#### Quick start (development on x86)

- **1. Build the Docker image**
  - From the project root:
    - `docker build -t cellculture-ros:humble .`

- **2. Start a development container**
  - Mount the local workspace into `/ros2_ws`:
    - `docker run -it --rm -v "$(pwd)/ros2_ws:/ros2_ws" cellculture-ros:humble`
  - Inside the container, the `cellculture-ros` conda environment and ROS 2 Humble are preconfigured by the entrypoint.

- **3. Initialize the ROS 2 workspace**
  - Inside the container:
    - `mkdir -p /ros2_ws/src`
    - `cd /ros2_ws && colcon build` (after the ROS 2 packages in `src/` are created)

#### Running the demo protocol (logic-only, no ROS)

- On the host (or inside the container with the conda env active), you can exercise the protocol engine without ROS:
  - `python -m cell_culture_protocols.cli --world ros2_ws/src/cell_culture_protocols/config/world_example.yaml --protocol ros2_ws/src/cell_culture_protocols/protocols/demo_transfer.yaml`

This uses the `NoOpAdapter` to log the steps and world updates, acting as a minimal end-to-end demo for the hackathon.

#### Running with MoveIt 2 (sim adapter)

To drive the robot in simulation (Gazebo + UR + MoveIt 2), the move_group node must be running first.

1. **Terminal 1 – start the sim and move_group**  
   Inside the container (or on a machine with ROS 2 Humble and `ur_simulation_gz` installed):
   ```bash
   source /opt/ros/humble/setup.bash
   ros2 launch ur_simulation_gz ur_sim_control.launch.py ur_type:=ur10e
   ```
   (Adjust the launch pkg/args if your setup uses a different UR type or MoveIt config.)

2. **Terminal 2 – run the protocol with the sim adapter**  
   In a second terminal (same container or same ROS 2 network):
   ```bash
   cd /ros2_ws && source install/setup.bash
   python -m cell_culture_protocols.cli --adapter sim \
     --world src/cell_culture_protocols/config/world_example.yaml \
     --protocol src/cell_culture_protocols/protocols/demo_transfer.yaml
   ```
   Optional: `--move-action`, `--planning-group` (defaults: `/move_action`, `ur_manipulator`) if your move_group uses different names.

#### Jetson Orin / ARM64 notes

- The same Dockerfile is intended to be built on Jetson Orin using an ARM64-compatible ROS 2 Humble base image (or an NVIDIA-provided ROS 2 image).
- The internal `cellculture-ros` conda environment and `ros2_ws` layout remain the same; only the base image and hardware-specific configuration (robot IP, camera drivers, GPU acceleration) differ.
- All protocol logic, world configuration, and adapters are written in Python and are architecture-agnostic, so they can be reused unchanged on Orin.

#### macOS teammate quickstart

- **Prereqs**
  - Install [Docker Desktop for Mac](https://www.docker.com/products/docker-desktop/).
  - (Optional, for GUI/RViz/Gazebo) Install [XQuartz](https://www.xquartz.org/) and log out/in once after installing.

- **1. Clone and build the image**
  - In a terminal on macOS:
    - `git clone <this-repo-url>`
    - `cd CellCultureHack`
    - `docker build -t cellculture-ros:humble .`

- **2. Start a dev container (headless logic / unit tests)**
  - From the repo root:
    - `docker run -it --rm -v "$PWD/ros2_ws:/ros2_ws" cellculture-ros:humble`
  - Inside the container:
    - `cd /ros2_ws && colcon build && source install/setup.bash`
    - Run logic-only protocol:
      - `python -m cell_culture_protocols.cli --world src/cell_culture_protocols/config/world_example.yaml --protocol src/cell_culture_protocols/protocols/demo_transfer.yaml`

- **3. Optional: enable basic GUI (RViz/Gazebo)**
  - On macOS host, start XQuartz and in a terminal:
    - `export DISPLAY=:0`
    - `xhost +localhost`
  - Then run the container with X forwarding:
    - `docker run -it --rm -e DISPLAY=:0 -v /tmp/.X11-unix:/tmp/.X11-unix -v "$PWD/ros2_ws:/ros2_ws" cellculture-ros:humble`
  - Inside the container:
    - `cd /ros2_ws && source install/setup.bash`
    - **Terminal 1 – launch sim + MoveIt (may be slow on Mac, but good enough to inspect):**
      - `ros2 launch ur_simulation_gz ur_sim_moveit.launch.py ur_type:=ur10e`
    - **Terminal 2 – run the protocol with the sim adapter:**
      - On the host:
        - `docker exec -it <container_name> bash` (if you named the container, e.g. `cellculture_dev`)
      - Inside that second shell:
        - `cd /ros2_ws && source install/setup.bash`
        - `python -m cell_culture_protocols.cli --adapter sim \`
        - `  --world src/cell_culture_protocols/config/world_example.yaml \`
        - `  --protocol src/cell_culture_protocols/protocols/demo_transfer.yaml`
  - Use RViz from the same container or connect from another ROS 2 setup if desired.

macOS is best for editing, running the protocol engine, and experimenting with configurations; for smooth real-time Gazebo/RViz use and for Jetson Orin parity, prefer a native Ubuntu machine.


