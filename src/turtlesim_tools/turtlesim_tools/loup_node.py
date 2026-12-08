import math
import random
import rclpy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
# Spawn = créer une tortue, TeleportAbsolute = la déplacer, SetPen = changer la couleur de son trait
from turtlesim.srv import Spawn, SetPen, TeleportAbsolute
from turtlesim.msg import Pose
from geometry_msgs.msg import Twist
# String = message texte (état du jeu), Trigger = service "fais ça" (rejouer), Empty = service sans données (/clear)
from std_msgs.msg import String
from std_srvs.srv import Trigger, Empty
from turtlesim_tools.geometrie import (
    distance, pres_du_mur, angle_vers, angle_fuite, commande_vers, CENTRE)

# Distance au bord à partir de laquelle une proie s'en éloigne
MARGE = 1.0
# Distance minimale au bord pour TOUTES les tortues : le dessin d'une tortue fait environ 1.1 de large,
# donc en dessous de 0.6 elle déborde de la fenêtre. Loup comme proie, on se tourne vers le centre avant d'y arriver.
MARGE_SECURITE = 0.7
# Pour un loup, la zone est plus petite que pour une proie : il doit pouvoir suivre une proie de près le long d'un mur
MARGE_LOUP = MARGE_SECURITE
# Où le loup (turtle1) démarre : en bas à gauche
DEPART_LOUP = (1.0, 1.0)
# Une proie se met à fuir quand un loup est plus proche que ça
RAYON_FUITE = 3.0


class LoupNode(Node):
    def __init__(self):
        super().__init__('loup_node')

        # Paramètres ROS (les décimaux s'écrivent avec un point : 1.5 et pas 1)
        self.declare_parameter('nb_turtles', 100)
        self.declare_parameter('humain', True)
        self.declare_parameter('vitesse_loup', 1.8)
        self.declare_parameter('vitesse_proie', 3.0)
        self.declare_parameter('distance_capture', 0.5)
        nb_turtles = self.get_parameter('nb_turtles').value
        # humain = True : c'est toi qui pilotes turtle1 avec le clavier (turtle_teleop_key)
        # humain = False : le nœud pilote aussi turtle1 (mode démo)
        self.humain = self.get_parameter('humain').value
        self.vitesse_loup = self.get_parameter('vitesse_loup').value
        self.vitesse_proie = self.get_parameter('vitesse_proie').value
        self.distance_capture = self.get_parameter('distance_capture').value

        self.turtle_names = [f'turtle{i}' for i in range(1, nb_turtles + 1)]
        # Rôle de chaque tortue : 'loup' ou 'proie' (turtle1 est le loup au départ)
        self.roles = {name: 'proie' for name in self.turtle_names}
        self.roles['turtle1'] = 'loup'
        # Nombre de captures faites par chaque tortue (pour le résultat de fin de partie)
        self.captures = {name: 0 for name in self.turtle_names}
        # État de la partie : 'jeu', 'pause' (tortues en train d'être replacées) ou 'victoire'
        self.etat = 'jeu'
        self.duree_finale = 0.0

        # Clients des services : créer une tortue, la déplacer, régler son trait, effacer l'écran
        self.spawn_client = self.create_client(Spawn, '/spawn')
        self.clear_client = self.create_client(Empty, '/clear')
        self.pen_clients = {name: self.create_client(SetPen, f'/{name}/set_pen')
                            for name in self.turtle_names}
        self.teleport_clients = {name: self.create_client(TeleportAbsolute, f'/{name}/teleport_absolute')
                                 for name in self.turtle_names}

        # 1) On place le loup en bas à gauche. Le crayon est levé pendant le déplacement,
        #    sinon un trait serait dessiné entre le centre et le coin.
        self.appeler(self.pen_clients['turtle1'], self.requete_crayon('turtle1', leve=True))
        self.appeler(self.teleport_clients['turtle1'], self.requete_teleport('turtle1'))

        # 2) Les proies démarrent au centre (avec un tout petit décalage au hasard)
        for name in self.turtle_names[1:]:
            x, y, theta = self.position_depart(name)
            self.spawn_turtle(name, x, y, theta)

        # 3) On règle le trait de chacune : noir et épais pour le loup, blanc et fin pour les proies
        for name in self.turtle_names:
            self.regler_crayon(name)

        # Un publisher par tortue pilotée par le nœud, une pose par tortue
        # (si humain = True, turtle1 n'a pas de publisher : c'est le clavier qui la commande)
        self.cmd_publishers = {}
        self.poses = {}
        for name in self.turtle_names:
            if name == 'turtle1' and self.humain:
                continue
            self.cmd_publishers[name] = self.create_publisher(Twist, f'/{name}/cmd_vel', 10)
        for name in self.turtle_names:
            # n=name fige le nom pour que le callback sache de quelle tortue vient la pose
            self.create_subscription(
                Pose, f'/{name}/pose',
                lambda msg, n=name: self.pose_callback(msg, n), 10)

        # On publie l'état du jeu sur /jeu/etat (lu par la fenêtre avec le bouton)
        self.pub_etat = self.create_publisher(String, '/jeu/etat', 10)
        # Service /rejouer : quand on l'appelle (bouton), une nouvelle partie commence
        self.create_service(Trigger, '/rejouer', self.rejouer_callback)

        # Un timer appelle update toutes les 0.1 seconde (c'est la boucle du jeu)
        self.debut = self.now_seconds()
        self.timer = self.create_timer(0.1, self.update)
        # Un timer qui publie l'état une fois par seconde
        self.create_timer(1.0, self.publier_etat)
        # Un timer qui ne sert qu'une fois, après un replay : il relance la partie
        # (on le crée puis on l'arrête tout de suite, rejouer le redémarrera)
        self.timer_reprise = self.create_timer(0.5, self.reprendre)
        self.timer_reprise.cancel()

        self.get_logger().info(
            f'Jeu du loup : {len(self.proies())} proies. '
            + ('Pilote turtle1 avec turtle_teleop_key !' if self.humain
               else 'Mode démo : turtle1 est pilotée par le nœud.'))

    # ---------- Appels de services ----------

    # Appel d'un service en attendant la réponse (réservé au démarrage : ça bloque le nœud)
    def appeler(self, client, requete):
        while not client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info(f'En attente du service {client.srv_name}....')
        future = client.call_async(requete)
        rclpy.spin_until_future_complete(self, future)
        return future.result()

    # Crée une tortue avec le service /spawn
    def spawn_turtle(self, name, x, y, theta):
        requete = Spawn.Request()
        requete.x, requete.y, requete.theta, requete.name = x, y, theta, name
        reponse = self.appeler(self.spawn_client, requete)
        # Si le nom est déjà pris, turtlesim renvoie un nom vide
        if reponse.name != name:
            self.get_logger().warning(f'Impossible de créer {name} (existe déjà ?)')

    # Position de départ d'une tortue : le loup en bas à gauche, les proies au centre
    def position_depart(self, name):
        if name == 'turtle1':
            return DEPART_LOUP[0], DEPART_LOUP[1], 0.0
        return (CENTRE + random.uniform(-0.5, 0.5),
                CENTRE + random.uniform(-0.5, 0.5),
                random.uniform(-math.pi, math.pi))

    # Prépare une requête de téléportation vers la position de départ de la tortue
    def requete_teleport(self, name):
        requete = TeleportAbsolute.Request()
        requete.x, requete.y, requete.theta = self.position_depart(name)
        return requete

    # Prépare une requête SetPen : trait noir épais pour un loup, blanc fin pour une proie
    def requete_crayon(self, name, leve=False):
        requete = SetPen.Request()
        if self.roles[name] == 'loup':
            requete.r, requete.g, requete.b, requete.width = 0, 0, 0, 6
        else:
            requete.r, requete.g, requete.b, requete.width = 255, 255, 255, 2
        # off = 1 : le crayon est levé (la tortue ne dessine pas)
        requete.off = 1 if leve else 0
        return requete

    # Change le trait d'une tortue SANS attendre la réponse : appelée pendant le jeu,
    # elle ne doit pas bloquer le timer
    def regler_crayon(self, name):
        client = self.pen_clients[name]
        client.wait_for_service()
        client.call_async(self.requete_crayon(name))

    # ---------- Données du jeu ----------

    # Appelée à chaque nouvelle pose : on mémorise la dernière position de la tortue
    def pose_callback(self, msg, name):
        self.poses[name] = msg

    # Temps actuel en secondes
    def now_seconds(self):
        return self.get_clock().now().nanoseconds / 1e9

    # Listes des tortues selon leur rôle
    def loups(self):
        return [n for n in self.turtle_names if self.roles[n] == 'loup']

    def proies(self):
        return [n for n in self.turtle_names if self.roles[n] == 'proie']

    # Renvoie la pose de la tortue la plus proche de `name` parmi `candidats` (None s'il n'y en a pas)
    def plus_proche(self, name, candidats):
        pose = self.poses[name]
        meilleure, d_min = None, float('inf')
        for autre in candidats:
            p = self.poses.get(autre)
            if autre == name or p is None:
                continue
            d = distance(pose, p)
            if d < d_min:
                meilleure, d_min = p, d
        return meilleure

    # Texte du classement : les tortues qui ont fait au moins une capture, de la meilleure à la moins bonne
    def texte_scores(self):
        classement = sorted(((c, n) for n, c in self.captures.items() if c > 0), reverse=True)
        return ', '.join(f'{n} : {c}' for c, n in classement)

    # Immobilise les tortues pilotées par le nœud (vitesse nulle)
    def immobiliser(self):
        for publisher in self.cmd_publishers.values():
            publisher.publish(Twist())

    # ---------- Boucle du jeu ----------

    # Appelée à chaque tic du timer : captures d'abord, puis commande de chaque tortue pilotée
    def update(self):
        self.check_captures()
        if not self.proies():
            self.fin_du_jeu()
            return
        for name, publisher in self.cmd_publishers.items():
            cmd = self.compute_cmd(name)
            if cmd is not None:
                publisher.publish(cmd)

    # Une proie qui touche un loup est capturée
    def check_captures(self):
        for proie in self.proies():
            p = self.poses.get(proie)
            if p is None:
                continue
            for loup in self.loups():
                pose_loup = self.poses.get(loup)
                if pose_loup is not None and distance(p, pose_loup) < self.distance_capture:
                    self.capturer(proie, loup)
                    break

    # La proie attrapée devient un loup : nouveau rôle et trait noir épais
    def capturer(self, proie, loup):
        self.roles[proie] = 'loup'
        self.captures[loup] += 1
        self.regler_crayon(proie)
        self.get_logger().info(
            f'{proie} attrapée par {loup} ! Il reste {len(self.proies())} proie(s) '
            f'({self.now_seconds() - self.debut:.1f} s)')

    # Plus aucune proie : victoire. On arrête le timer, on immobilise les tortues et on affiche le résultat
    def fin_du_jeu(self):
        self.timer.cancel()
        self.immobiliser()
        self.etat = 'victoire'
        self.duree_finale = self.now_seconds() - self.debut
        self.get_logger().info(
            f'VICTOIRE en {self.duree_finale:.1f} s. Captures : {self.texte_scores()}')
        self.publier_etat()

    # ---------- Replay ----------

    # Appelée quand quelqu'un appelle le service /rejouer (le bouton de la fenêtre, ou la ligne de commande)
    def rejouer_callback(self, requete, reponse):
        self.demarrer_partie()
        reponse.success = True
        reponse.message = 'Nouvelle partie lancée'
        return reponse

    # Première moitié du replay : pause, remise à zéro, et chaque tortue retourne à sa place de départ.
    # On n'attend pas les réponses des services (on est dans un callback, ça bloquerait le nœud) :
    # la deuxième moitié est faite par reprendre(), 0.5 s plus tard
    def demarrer_partie(self):
        self.timer.cancel()
        self.etat = 'pause'
        self.immobiliser()
        for name in self.turtle_names:
            self.roles[name] = 'proie'
            self.captures[name] = 0
        self.roles['turtle1'] = 'loup'
        for name in self.turtle_names:
            self.teleport_clients[name].call_async(self.requete_teleport(name))
        self.timer_reprise.reset()
        self.publier_etat()

    # Deuxième moitié du replay : on efface les traits laissés par les déplacements,
    # on remet les crayons selon les rôles, puis on relance la boucle du jeu
    def reprendre(self):
        # Ce timer ne doit se déclencher qu'une seule fois
        self.timer_reprise.cancel()
        self.clear_client.call_async(Empty.Request())
        for name in self.turtle_names:
            self.regler_crayon(name)
        self.debut = self.now_seconds()
        self.etat = 'jeu'
        self.timer.reset()
        self.get_logger().info('Nouvelle partie !')
        self.publier_etat()

    # ---------- État du jeu ----------

    # Publie un texte résumant la partie (affiché dans la fenêtre du bouton Rejouer)
    def publier_etat(self):
        msg = String()
        if self.etat == 'victoire':
            msg.data = (f'VICTOIRE !\nTemps : {self.duree_finale:.1f} s\n'
                        f'Captures : {self.texte_scores()}')
        elif self.etat == 'pause':
            msg.data = 'Nouvelle partie...'
        else:
            temps = self.now_seconds() - self.debut
            msg.data = f'En cours\nProies restantes : {len(self.proies())}\nTemps : {temps:.0f} s'
        self.pub_etat.publish(msg)

    # ---------- Comportement des tortues ----------

    # Calcule la commande d'une tortue selon son rôle (None si on n'a pas encore sa pose)
    def compute_cmd(self, name):
        pose = self.poses.get(name)
        if pose is None:
            return None
        est_loup = self.roles[name] == 'loup'
        vitesse = self.vitesse_loup if est_loup else self.vitesse_proie

        if est_loup:
            if pres_du_mur(pose, MARGE_LOUP):
                # 1) Loup tout contre un mur : il se tourne vers le centre pour ne pas s'y coller
                avant, rotation = commande_vers(pose, angle_vers(pose, CENTRE, CENTRE), vitesse)
            else:
                # 2) Loup : il fonce vers la proie la plus proche (même le long d'un mur)
                cible = self.plus_proche(name, self.proies())
                if cible is None:
                    avant, rotation = 0.0, 0.0
                else:
                    avant, rotation = commande_vers(pose, angle_vers(pose, cible.x, cible.y), vitesse)
        else:
            loup = self.plus_proche(name, self.loups())
            if pres_du_mur(pose, MARGE_SECURITE):
                # 0) Trop près du bord, même en fuyant : on revient vers le centre, la tortue ne doit pas sortir de la fenêtre
                avant, rotation = commande_vers(pose, angle_vers(pose, CENTRE, CENTRE), vitesse)
            elif loup is not None and distance(pose, loup) < RAYON_FUITE:
                # 3) Proie avec un loup proche : elle fuit, en glissant le long du mur s'il y en a un
                avant, rotation = commande_vers(pose, angle_fuite(pose, loup, MARGE), vitesse)
            elif pres_du_mur(pose, MARGE):
                # 4) Proie près d'un mur mais sans loup proche : elle revient vers le centre
                avant, rotation = commande_vers(pose, angle_vers(pose, CENTRE, CENTRE), vitesse)
            else:
                # 5) Sinon elle se promène au hasard
                avant = random.uniform(0.0, vitesse)
                rotation = random.uniform(-3.0, 3.0)

        cmd = Twist()
        cmd.linear.x = avant
        cmd.angular.z = rotation
        return cmd


def main(args=None):
    # On démarre ROS2
    rclpy.init(args=args)
    # On crée le nœud (les tortues sont créées dans __init__)
    node = LoupNode()
    try:
        # Le nœud reste actif
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        # Ctrl+C pour arrêter le programme
        pass
    node.destroy_node()
    # try_shutdown ne plante pas si ROS2 est déjà arrêté par le Ctrl+C
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()
