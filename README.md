# TP ROS 2 — Turtlesim

Travaux pratiques ROS 2 autour de `turtlesim` (contrôle multi-tortues, évitement et jeu du loup).

## Compilation

source /opt/ros/<distro>/setup.bash
colcon build --symlink-install
source install/setup.bash

## Lancement

ros2 launch turtlesim_tools two_turtles.launch.py
ros2 launch turtlesim_tools multi_turtles.launch.py
ros2 launch turtlesim_tools loup.launch.py
