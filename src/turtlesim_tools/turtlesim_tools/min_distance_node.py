import math
import rclpy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
# Pose = la position d'une tortue, Float32 = un nombre à virgule (pour publier la distance)
from turtlesim.msg import Pose
from std_msgs.msg import Float32


class MinDistanceNode(Node):
    def __init__(self):
        super().__init__('min_distance_node')

        # Paramètre ROS : nombre de tortues à surveiller (doit être le même que pour multi_turtles_node)
        self.declare_parameter('nb_turtles', 4)
        nb_turtles = self.get_parameter('nb_turtles').value

        # Dernière pose connue de chaque tortue (clé = nom de la tortue)
        self.poses = {}
        for i in range(1, nb_turtles + 1):
            name = f'turtle{i}'
            # n=name fige le nom pour que le callback sache de quelle tortue vient la pose
            self.create_subscription(
                Pose, f'/{name}/pose',
                lambda msg, n=name: self.pose_callback(msg, n), 10)

        # On publie la distance minimale actuelle sur /min_distance (on peut l'enregistrer avec ros2 bag)
        self.publisher = self.create_publisher(Float32, '/min_distance', 10)

        # Plus petite distance vue depuis le début, et les deux tortues concernées
        self.record = float('inf')
        self.record_paire = None
        self.actuelle = float('inf')

        # Un timer calcule la distance 10 fois par seconde, un autre affiche un résumé toutes les 5 s
        self.create_timer(0.1, self.compute)
        self.create_timer(5.0, self.report)

    # Appelée à chaque nouvelle pose : on mémorise la dernière position de la tortue
    def pose_callback(self, msg, name):
        self.poses[name] = msg

    # Cherche la paire de tortues la plus proche, la publie et met à jour le record
    def compute(self):
        noms = sorted(self.poses)
        # Il faut au moins deux tortues pour avoir une distance
        if len(noms) < 2:
            return
        d_min, paire = float('inf'), None
        for i in range(len(noms)):
            for j in range(i + 1, len(noms)):
                a, b = self.poses[noms[i]], self.poses[noms[j]]
                d = math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2)
                if d < d_min:
                    d_min, paire = d, (noms[i], noms[j])

        self.actuelle = d_min
        msg = Float32()
        msg.data = d_min
        self.publisher.publish(msg)

        # Nouveau record : on le mémorise
        if d_min < self.record:
            self.record = d_min
            self.record_paire = paire

    # Résumé affiché dans le terminal
    def report(self):
        if self.record_paire is None:
            self.get_logger().info('En attente des poses des tortues...')
            return
        self.get_logger().info(
            f'Distance min actuelle : {self.actuelle:.2f} | '
            f'record : {self.record:.2f} ({self.record_paire[0]} / {self.record_paire[1]})')


def main(args=None):
    rclpy.init(args=args)
    node = MinDistanceNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        # Ctrl+C pour arrêter le programme
        pass
    node.destroy_node()
    # try_shutdown ne plante pas si ROS2 est déjà arrêté par le Ctrl+C
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()
