# On importe rclpy (la librairie ROS2 pour Python) et la classe Node
import rclpy
from rclpy.node import Node
# Pose = le type de message publié par turtlesim (contient x, y, theta...)
from turtlesim.msg import Pose

# Centre de la fenêtre Turtlesim, il sépare les 4 cadrans
xc, yc = 5.5, 5.5


# Notre nœud est une classe qui hérite de Node
class QuadrantNode(Node):
    def __init__(self):
        # On donne un nom au nœud
        super().__init__('quadrant_node')
        # On s'abonne au topic /turtle1/pose : à chaque message reçu,
        # la fonction pose_callback est appelée
        self.create_subscription(Pose, '/turtle1/pose', self.pose_callback, 10)
        self.last_quadrant = None # Au départ quadrant est vide, il a rien

    # Cette fonction est appelée à chaque nouvelle position de la tortue
    def pose_callback(self, msg):
        # On compare x et y au centre (5.5) pour trouver le cadran
        if msg.x >= xc and msg.y >= yc:
            quadrant = 'Q1'
        elif msg.x < xc and msg.y >= yc:
            quadrant = 'Q2'
        elif msg.x < xc and msg.y < yc:
            quadrant = 'Q3'
        else:
            quadrant = 'Q4'

        # On n'affiche que lors d'un changement de cadran pour ne pas inonder le terminal
        if quadrant != self.last_quadrant:
            # On mémorise le nouveau cadran
            self.last_quadrant = quadrant
            # On affiche le cadran et la position dans le terminal
            self.get_logger().info(
                f'Tortue dans {quadrant} (x={msg.x:.2f}, y={msg.y:.2f})')


def main(args=None):
    # On démarre ROS2
    rclpy.init(args=args)
    # On crée le nœud
    node = QuadrantNode()
    try:
        # spin = le nœud reste actif et attend les messages
        rclpy.spin(node)
    except KeyboardInterrupt:
        # Ctrl+C pour arrêter le programme
        pass
    # On ferme proprement le nœud puis ROS2
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
