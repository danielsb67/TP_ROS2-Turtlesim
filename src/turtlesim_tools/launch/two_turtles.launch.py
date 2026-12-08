from launch import LaunchDescription
from launch_ros.actions import Node


# ros2 launch appelle cette fonction : elle renvoie la liste des nœuds à lancer
def generate_launch_description():
    return LaunchDescription([
        # Le simulateur (C++, package turtlesim)
        Node(package='turtlesim', executable='turtlesim_node'),
        # Notre nœud Python : crée turtle2 et déplace les deux tortues
        Node(package='turtlesim_tools', executable='two_turtles_node'),
    ])
