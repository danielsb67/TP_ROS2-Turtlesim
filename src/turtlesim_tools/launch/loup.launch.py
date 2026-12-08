from launch import LaunchDescription
from launch_ros.actions import Node


# ros2 launch appelle cette fonction : elle renvoie la liste des nœuds à lancer
def generate_launch_description():
    return LaunchDescription([
        # Le simulateur (C++, package turtlesim)
        Node(package='turtlesim', executable='turtlesim_node'),
        # Le jeu du loup : crée les proies, les fait fuir, gère les captures et le replay
        # (pour piloter le loup au clavier : ros2 run turtlesim turtle_teleop_key dans un autre terminal)
        Node(
            package='turtlesim_tools',
            executable='loup_node',
            name='loup',
            parameters=[{
                'nb_turtles': 20,
                # humain : True = tu pilotes turtle1 au clavier, False = mode démo automatique
                'humain': True,
                'vitesse_loup': 1.8,
                # vitesse des proies (un décimal, donc 1.9 et pas 2) : plus c'est grand, plus c'est dur
                # (vers 2.2 et plus, les loups automatiques n'arrivent plus à attraper la dernière proie)
                'vitesse_proie': 1.9,
                'distance_capture': 0.5,
            }],
        ),
        # La fenêtre avec le résultat de la partie et le bouton "Rejouer"
        Node(package='turtlesim_tools', executable='interface_node', name='interface_jeu'),
    ])
