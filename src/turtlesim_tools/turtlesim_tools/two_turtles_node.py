import random # Primodial, pour tout ce qui est aléatoire
import rclpy
from rclpy.node import Node
# Spawn = le service de turtlesim qui permet de créer une nouvelle tortue
from turtlesim.srv import Spawn
# Twist = le message pour envoyer une vitesse (linéaire et angulaire)
from geometry_msgs.msg import Twist
from turtlesim.msg import Pose # Pour recevoir les positions des tortues
import math

# La fenêtre Turtlesim fait environ 11 x 11, son centre est en (5.5, 5.5)
TAILLE = 11.0
CENTRE = 5.5
# Distance au bord à partir de laquelle on considère que la tortue est "près du mur"
MARGE = 1.0


class TwoTurtlesNode(Node):
    def __init__(self):
        # On donne un nom au nœud
        super().__init__('two_turtles_node')
        # On crée un client pour appeler le service /spawn
        self.client = self.create_client(Spawn,'/spawn')

        # On attend que le service /spawn soit disponible (si turtlesim n'est pas encore lancé)
        while not self.client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('En attente du service /spawn....')

        # On prépare la requête : position, orientation et nom de la nouvelle tortue
        request = Spawn.Request()
        request.x = 3.5
        request.y = 3.5
        request.theta = 0.0
        request.name = 'turtle2'

        # On envoie la requête et on attend la réponse
        future = self.client.call_async(request)
        rclpy.spin_until_future_complete(self, future)
        response = future.result()
        # La réponse contient le nom de la tortue créée
        self.get_logger().info(f'Tortue créée : {response.name}')

        # Un publisher par tortue pour pouvoir leur envoyer des vitesses
        # (rangés dans un dictionnaire : on peut ensuite faire une boucle sur les tortues)
        self.cmd_publishers = {
            'turtle1': self.create_publisher(Twist, '/turtle1/cmd_vel', 10),
            'turtle2': self.create_publisher(Twist, '/turtle2/cmd_vel', 10),
        }

        # Dictionnaire qui garde la dernière pose reçue de chaque tortue (clé = nom de la tortue)
        self.poses = {}

        # On s'abonne à la pose de chaque tortue
        # (n='turtle1' fige le nom pour que le callback sache de quelle tortue vient le message)
        self.create_subscription(
            Pose, '/turtle1/pose',
            lambda msg, n='turtle1': self.pose_callback(msg, n), 10)
        self.create_subscription(
            Pose, '/turtle2/pose',
            lambda msg, n='turtle2': self.pose_callback(msg, n), 10)

        # Un timer appelle move_turtles toutes les 0.1 seconde
        self.timer = self.create_timer(0.1, self.move_turtles)

    # Appelée à chaque nouvelle pose : on mémorise juste la dernière position de la tortue
    def pose_callback(self, msg, name):
        self.poses[name] = msg

    # Cette fonction est appelée à chaque tic du timer : elle envoie une vitesse à chaque tortue
    def move_turtles(self):
        # Même logique pour toutes les tortues : on calcule leur commande puis on la publie
        for name, publisher in self.cmd_publishers.items():
            publisher.publish(self.calcul_cmd(name))

    # Renvoie True si la tortue est trop proche d'un des 4 bords de la fenêtre
    def proche_mur(self, pose):
        return (pose.x < MARGE or pose.x > TAILLE - MARGE
                or pose.y < MARGE or pose.y > TAILLE - MARGE)

    # Calcule la vitesse à envoyer à une tortue
    def calcul_cmd(self, name):
        cmd = Twist()
        pose = self.poses.get(name)

        # Pas encore de pose reçue, ou loin des murs : déplacement aléatoire
        # linear.x = vitesse pour avancer, angular.z = vitesse pour tourner
        if pose is None or not self.proche_mur(pose):
            cmd.linear.x = random.uniform(0.0, 2.0)
            cmd.angular.z = random.uniform(-3.0, 3.0)
            return cmd

        # Près d'un mur : on vise le centre de la fenêtre pour s'éloigner du bord
        angle_voulu = math.atan2(CENTRE - pose.y, CENTRE - pose.x)
        # Écart entre l'angle voulu et l'orientation actuelle, ramené entre -pi et pi
        # (sinon la tortue pourrait tourner dans le mauvais sens)
        ecart = math.atan2(math.sin(angle_voulu - pose.theta),
                           math.cos(angle_voulu - pose.theta))
        cmd.angular.z = 3.0 * ecart
        # Si la tortue n'est pas encore tournée vers le centre, elle tourne sur place
        # pour ne pas foncer dans le mur, sinon elle avance
        if abs(ecart) < 1.0:
            cmd.linear.x = 1.5
        return cmd


def main(args=None):
    # On démarre ROS2
    rclpy.init(args=args)
    # On crée le nœud (la tortue 2 est créée dans __init__)
    node = TwoTurtlesNode()
    # Le nœud reste actif
    rclpy.spin(node)
    # On ferme ROS2 proprement
    rclpy.shutdown()
