import math
import random
import rclpy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
# Spawn = le service de turtlesim qui permet de créer une nouvelle tortue
from turtlesim.srv import Spawn
# Pose = la position d'une tortue, Twist = la vitesse à lui envoyer
from turtlesim.msg import Pose
from geometry_msgs.msg import Twist

# La fenêtre Turtlesim fait environ 11 x 11, son centre est en (5.5, 5.5)
TAILLE = 11.0
CENTRE = 5.5
# Distance au bord à partir de laquelle on considère que la tortue est "près du mur"
MARGE = 1.0
# Deux tortues sont en collision si leur distance est plus petite que ça
DIST_COLLISION = 0.3
# Pendant combien de secondes une tortue garde sa réaction après une collision
DUREE_REACTION = 1.0
# Mode évitement : une tortue s'éloigne dès qu'une autre est plus proche que ça
# (plus grand que DIST_COLLISION pour réagir AVANT le contact)
DIST_EVITEMENT = 1.5


class MultiTurtlesNode(Node):
    def __init__(self):
        super().__init__('multi_turtles_node')

        # Paramètre ROS : nombre de tortues (4 par défaut, modifiable depuis le launch)
        self.declare_parameter('nb_turtles', 4)
        nb_turtles = self.get_parameter('nb_turtles').value
        # Paramètre ROS : True = les tortues s'évitent, False = réaction aléatoire du TP après collision
        self.declare_parameter('evitement', True)
        self.evitement = self.get_parameter('evitement').value
        # Paramètre ROS : vitesse linéaire maximale d'une tortue (aucune commande ne la dépasse)
        self.declare_parameter('vitesse_max', 2.0)
        self.vitesse_max = self.get_parameter('vitesse_max').value
        # Paramètre ROS : période du timer en secondes (0.1 = on commande les tortues 10 fois par seconde)
        self.declare_parameter('periode', 0.1)
        periode = self.get_parameter('periode').value

        # Client du service /spawn, on attend qu'il soit disponible
        self.client = self.create_client(Spawn, '/spawn')
        while not self.client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('En attente du service /spawn....')

        # turtle1 existe déjà (créée par turtlesim), on crée les autres : turtle2, turtle3...
        self.turtle_names = ['turtle1']
        for i in range(2, nb_turtles + 1):
            name = f'turtle{i}'
            self.spawn_turtle(name,
                              random.uniform(1.5, 9.5),
                              random.uniform(1.5, 9.5),
                              random.uniform(-math.pi, math.pi))
            self.turtle_names.append(name)

        # Un publisher, une pose et une éventuelle réaction de collision par tortue
        # (dictionnaires : la clé est le nom de la tortue)
        self.cmd_publishers = {}
        self.poses = {}
        self.reactions = {}
        for name in self.turtle_names:
            self.cmd_publishers[name] = self.create_publisher(
                Twist, f'/{name}/cmd_vel', 10)
            # n=name fige le nom pour que le callback sache de quelle tortue vient la pose
            self.create_subscription(
                Pose, f'/{name}/pose',
                lambda msg, n=name: self.pose_callback(msg, n), 10)

        # Un timer appelle update toutes les "periode" secondes
        self.timer = self.create_timer(periode, self.update)
        self.get_logger().info(f'{len(self.turtle_names)} tortues : {self.turtle_names}')

    # Crée une tortue avec le service /spawn (appelée une fois par tortue à créer)
    def spawn_turtle(self, name, x, y, theta):
        request = Spawn.Request()
        request.x = x
        request.y = y
        request.theta = theta
        request.name = name

        future = self.client.call_async(request)
        rclpy.spin_until_future_complete(self, future)
        response = future.result()
        # Si le nom est déjà pris, turtlesim renvoie un nom vide
        if response.name != name:
            self.get_logger().warning(f'Impossible de créer {name} (existe déjà ?)')
        else:
            self.get_logger().info(f'Tortue créée : {response.name}')

    # Appelée à chaque nouvelle pose : on mémorise la dernière position de la tortue
    def pose_callback(self, msg, name):
        self.poses[name] = msg

    # Temps actuel en secondes (pour savoir si une réaction de collision est finie)
    def now_seconds(self):
        return self.get_clock().now().nanoseconds / 1e9

    # Appelée à chaque tic du timer : on détecte les collisions puis on commande chaque tortue
    def update(self):
        self.check_collisions()
        for name, publisher in self.cmd_publishers.items():
            publisher.publish(self.compute_cmd(name))

    # Vrai si la tortue est encore en train de réagir à une collision
    def in_reaction(self, name):
        reaction = self.reactions.get(name)
        return reaction is not None and self.now_seconds() < reaction[1]

    # Teste toutes les paires de tortues (i, j) : une paire n'est testée qu'une fois
    def check_collisions(self):
        for i in range(len(self.turtle_names)):
            for j in range(i + 1, len(self.turtle_names)):
                ni, nj = self.turtle_names[i], self.turtle_names[j]
                pi, pj = self.poses.get(ni), self.poses.get(nj)
                # Pas encore de pose reçue pour l'une des deux : on passe
                if pi is None or pj is None:
                    continue
                d = math.sqrt((pi.x - pj.x) ** 2 + (pi.y - pj.y) ** 2)
                # On ignore une paire qui réagit déjà, sinon la collision serait comptée en boucle
                if d < DIST_COLLISION and not self.in_reaction(ni) and not self.in_reaction(nj):
                    self.handle_collision(ni, nj)

    # Réaction à une collision : chaque tortue avance en tournant d'un angle aléatoire
    # (cette commande n'est appliquée que dans le mode du TP ; en mode évitement, on garde
    # seulement l'heure de fin pour ne pas afficher la même collision à chaque tic)
    def handle_collision(self, name_i, name_j):
        self.get_logger().info(f'Collision entre {name_i} et {name_j}')
        fin = self.now_seconds() + DUREE_REACTION
        for name in [name_i, name_j]:
            cmd = Twist()
            cmd.linear.x = min(1.0, self.vitesse_max)
            cmd.angular.z = random.uniform(-3.0, 3.0)
            # On garde la commande et l'heure de fin : compute_cmd la renverra pendant 1 seconde
            self.reactions[name] = (cmd, fin)

    # Renvoie True si la tortue est trop proche d'un des 4 bords de la fenêtre
    def near_wall(self, pose):
        return (pose.x < MARGE or pose.x > TAILLE - MARGE
                or pose.y < MARGE or pose.y > TAILLE - MARGE)

    # Commande qui oriente la tortue vers angle_voulu : elle tourne sur place tant qu'elle
    # n'est pas à peu près dans la bonne direction, puis elle avance à la vitesse donnée
    def steer_towards(self, pose, angle_voulu, vitesse):
        cmd = Twist()
        # Écart d'angle ramené entre -pi et pi (sinon la tortue pourrait tourner dans le mauvais sens)
        ecart = math.atan2(math.sin(angle_voulu - pose.theta),
                           math.cos(angle_voulu - pose.theta))
        cmd.angular.z = 3.0 * ecart
        if abs(ecart) < 1.0:
            # min(...) : on ne dépasse jamais la vitesse maximale
            cmd.linear.x = min(vitesse, self.vitesse_max)
        return cmd

    # Renvoie (nom, distance) de la tortue la plus proche de `name` ((None, inf) s'il n'y en a pas)
    def nearest_turtle(self, name):
        pose = self.poses[name]
        proche, d_min = None, float('inf')
        for autre in self.turtle_names:
            p = self.poses.get(autre)
            if autre == name or p is None:
                continue
            d = math.sqrt((pose.x - p.x) ** 2 + (pose.y - p.y) ** 2)
            if d < d_min:
                proche, d_min = autre, d
        return proche, d_min

    # Calcule la vitesse à envoyer à une tortue
    # (par ordre de priorité : mur, évitement, réaction du TP, hasard)
    def compute_cmd(self, name):
        cmd = Twist()
        pose = self.poses.get(name)

        # Pas encore de pose reçue : déplacement aléatoire
        if pose is None:
            cmd.linear.x = random.uniform(0.0, self.vitesse_max)
            cmd.angular.z = random.uniform(-3.0, 3.0)
            return cmd

        # 1) Près d'un mur : on vise le centre de la fenêtre pour s'éloigner du bord
        if self.near_wall(pose):
            return self.steer_towards(pose, math.atan2(CENTRE - pose.y, CENTRE - pose.x), 1.5)

        # 2) Mode évitement : si une autre tortue est trop proche, on s'en éloigne
        #    (angle voulu = direction opposée à celle de l'autre tortue)
        if self.evitement:
            autre, d = self.nearest_turtle(name)
            if autre is not None and d < DIST_EVITEMENT:
                p = self.poses[autre]
                return self.steer_towards(pose, math.atan2(pose.y - p.y, pose.x - p.x), 1.0)

        # 3) Mode du TP : après une collision, on applique la réaction aléatoire mémorisée
        if not self.evitement and self.in_reaction(name):
            return self.reactions[name][0]

        # 4) Sinon : déplacement aléatoire
        cmd.linear.x = random.uniform(0.0, self.vitesse_max)
        cmd.angular.z = random.uniform(-3.0, 3.0)
        return cmd


def main(args=None):
    # On démarre ROS2
    rclpy.init(args=args)
    # On crée le nœud (les tortues sont créées dans __init__)
    node = MultiTurtlesNode()
    try:
        # Le nœud reste actif
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        # Ctrl+C pour arrêter le programme (selon la version de ROS2, spin lève l'une ou l'autre exception)
        pass
    node.destroy_node()
    # try_shutdown ne plante pas si ROS2 est déjà arrêté par le Ctrl+C
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()
