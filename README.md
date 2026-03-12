### Cell Culture Protocol Engine – Sim-to-Real Stack

This repository contains a ROS 2 Humble, simulation-first stack for automating T-flask workflows with a UR arm and Robotiq gripper. The environment is designed to run entirely inside Docker with an internal conda environment so that the host OS remains clean and the same container layout can later be used on NVIDIA Jetson Orin.

#### Quick start (development on x86/Linux)

- **1. Build the Docker image**
  - From the project root:
    - `docker build -t cellculture-ros:humble .`

- **2. Start a development container**
  - Mount the local workspace into `/ros2_ws`:
    - `docker run -it --rm -v "$(pwd)/ros2_ws:/ros2_ws" --name cellculture_dev cellculture-ros:humble`
  - Inside the container, the `cellculture-ros` conda environment and ROS 2 Humble are preconfigured by the entrypoint.

- **3. Build and overlay the ROS 2 workspace**
  - Inside the container:
    - `cd /ros2_ws`
    - `./dev_build_and_source.sh`

#### Running the demo protocol (logic-only, no ROS)

- Inside the container (no Gazebo/MoveIt required), you can exercise the protocol engine with the NoOp adapter:
  - `cd /ros2_ws`
  - `python -m cell_culture_protocols.cli --world src/cell_culture_protocols/config/world_example.yaml --protocol src/cell_culture_protocols/protocols/demo_transfer.yaml`

This uses the `NoOpAdapter` to log the steps and world updates, acting as a minimal end-to-end demo.

#### Running with MoveIt 2 (sim adapter + planning scene)

To drive the robot in simulation (Gazebo + UR + MoveIt 2) with a realistic planning scene (table, floor, back wall):

1. **Terminal 1 – start the sim and move_group**  
   Inside the container:
   ```bash
   cd /ros2_ws
   source install/setup.bash
   ros2 launch ur_simulation_gz ur_sim_moveit.launch.py ur_type:=ur10e
   ```

2. **Terminal 2 – add table/floor/back-wall to the planning scene**  
   In another shell attached to the same container:
   ```bash
   docker exec -it cellculture_dev bash
   cd /ros2_ws && source install/setup.bash
   python -m cell_culture_protocols.add_table_to_scene \
     --frame base_link \
     --size-x 1.0 --size-y 1.0 --size-z 0.05 \
     --center-x 1.0 --center-y 0.0 --center-z 0.28
   ```

3. **Terminal 2 – (optional) visualize station poses**  
   Still in Terminal 2:
   ```bash
   cd /ros2_ws
   python -m cell_culture_protocols.visualize_stations \
     --world src/cell_culture_protocols/config/world_example.yaml
   ```
   In RViz, add a `MarkerArray` display on `/station_markers` to see pick/place/mid poses.

4. **Terminal 2 – run the protocol with the sim adapter**  
   In the same shell (after the table has been added):
   ```bash
   cd /ros2_ws
   python -m cell_culture_protocols.cli --adapter sim \
     --world src/cell_culture_protocols/config/world_example.yaml \
     --protocol src/cell_culture_protocols/protocols/demo_transfer.yaml
   ```
   The adapter uses an up–corridor–up–down pattern and MoveIt plans motions that respect the table, floor, and back wall.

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


