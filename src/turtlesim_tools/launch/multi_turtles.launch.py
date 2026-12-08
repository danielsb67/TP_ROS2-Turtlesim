from launch import LaunchDescription
from launch_ros.actions import Node


# ros2 launch appelle cette fonction : elle renvoie la liste des nœuds à lancer
def generate_launch_description():
    # Nombre de tortues, défini une seule fois car deux nœuds en ont besoin
    nb_turtles = 5

    return LaunchDescription([
        # Le simulateur (C++, package turtlesim)
        Node(package='turtlesim', executable='turtlesim_node'),
        # Notre nœud Python : crée nb_turtles tortues, les déplace et gère les collisions
        Node(
            package='turtlesim_tools',
            executable='multi_turtles_node',
            name='multi_turtles',
            parameters=[{
                'nb_turtles': nb_turtles,
                # evitement : True = les tortues s'évitent, False = réaction aléatoire du TP
                'evitement': True,
                # vitesse linéaire maximale et période du timer (en secondes)
                'vitesse_max': 2.0,
                'periode': 0.1,
            }],
        ),
        # Nœud du bonus : calcule la distance minimale entre tortues et la publie sur /min_distance
        Node(
            package='turtlesim_tools',
            executable='min_distance_node',
            name='min_distance',
            parameters=[{'nb_turtles': nb_turtles}],
        ),
    ])
