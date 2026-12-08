import tkinter as tk
import rclpy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
# String = le texte d'état publié par le jeu, Trigger = le service "rejouer"
from std_msgs.msg import String
from std_srvs.srv import Trigger


# Petite fenêtre qui affiche l'état du jeu (victoire, temps, captures) et un bouton "Rejouer"
class InterfaceNode(Node):
    def __init__(self):
        super().__init__('interface_jeu')
        # Dernier texte reçu du jeu
        self.texte = 'En attente du jeu...'
        self.create_subscription(String, '/jeu/etat', self.etat_callback, 10)
        # Client du service /rejouer (créé par loup_node)
        self.client = self.create_client(Trigger, '/rejouer')
        self.construire_fenetre()

    # Appelée à chaque nouvel état publié : on mémorise juste le texte
    def etat_callback(self, msg):
        self.texte = msg.data

    # Crée la fenêtre : un texte et un bouton
    def construire_fenetre(self):
        self.fenetre = tk.Tk()
        self.fenetre.title('Jeu du loup')
        # Toujours au premier plan, pour ne pas se cacher derrière la fenêtre Turtlesim
        # (ignoré si le système ne le permet pas)
        try:
            self.fenetre.attributes('-topmost', True)
        except tk.TclError:
            pass
        self.label = tk.Label(self.fenetre, text=self.texte, font=('Arial', 14), width=34, height=5)
        self.label.pack(padx=20, pady=(15, 5))
        self.bouton = tk.Button(self.fenetre, text='Rejouer', font=('Arial', 14), command=self.rejouer)
        self.bouton.pack(pady=(0, 15))

    # Appelée quand on clique sur le bouton : on demande au jeu de recommencer (sans attendre la réponse)
    def rejouer(self):
        if self.client.service_is_ready():
            self.client.call_async(Trigger.Request())
        else:
            self.texte = 'Jeu introuvable : lance loup_node'

    # Appelée toutes les 100 ms : traite les messages ROS reçus puis met à jour le texte à l'écran
    # (c'est elle qui fait cohabiter ROS et la fenêtre : pas besoin de thread)
    def rafraichir(self):
        # Si ROS est arrêté (Ctrl+C dans le terminal), on ferme la fenêtre
        if not rclpy.ok():
            self.fenetre.destroy()
            return
        rclpy.spin_once(self, timeout_sec=0)
        couleur = 'green' if self.texte.startswith('VICTOIRE') else 'black'
        self.label.config(text=self.texte, fg=couleur)
        self.fenetre.after(100, self.rafraichir)


def main(args=None):
    rclpy.init(args=args)
    node = InterfaceNode()
    node.rafraichir()
    try:
        # La fenêtre reste ouverte jusqu'à ce qu'on la ferme
        node.fenetre.mainloop()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()
