import math

# Petites fonctions de géométrie, sans ROS : elles prennent des nombres et renvoient des nombres.
# Une "pose" est n'importe quel objet qui a des attributs x, y et theta (comme le message Pose).

# La fenêtre Turtlesim fait environ 11 x 11, son centre est en (5.5, 5.5)
TAILLE = 11.0
CENTRE = 5.5


# Distance entre deux poses (Pythagore)
def distance(a, b):
    return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2)


# Vrai si la tortue est à moins de "marge" d'un des 4 bords
def pres_du_mur(pose, marge):
    return (pose.x < marge or pose.x > TAILLE - marge
            or pose.y < marge or pose.y > TAILLE - marge)


# Angle de la direction qui va de la pose vers le point (x, y)
def angle_vers(pose, x, y):
    return math.atan2(y - pose.y, x - pose.x)


# Angle de fuite d'une proie qui s'éloigne d'un loup.
# Près d'un mur, on enlève la partie du mouvement qui irait vers le mur : la proie
# glisse alors le long du mur au lieu de s'y coller et de repartir dans l'autre sens.
def angle_fuite(pose, loup, marge):
    # Direction pour s'éloigner du loup
    dx = pose.x - loup.x
    dy = pose.y - loup.y
    # La fuite pousse-t-elle la proie contre un mur proche ?
    contre_x = (pose.x < marge and dx < 0) or (pose.x > TAILLE - marge and dx > 0)
    contre_y = (pose.y < marge and dy < 0) or (pose.y > TAILLE - marge and dy > 0)

    # Dans un coin, aucune direction de glissement n'est libre : on vise le centre
    if contre_x and contre_y:
        return angle_vers(pose, CENTRE, CENTRE)
    if contre_x:
        dx = 0.0
        # Loup presque de face : le signe de dy changerait sans arrêt, on glisse toujours vers le milieu du mur
        if abs(dy) < 0.3:
            dy = math.copysign(1.0, CENTRE - pose.y)
    if contre_y:
        dy = 0.0
        if abs(dx) < 0.3:
            dx = math.copysign(1.0, CENTRE - pose.x)
    return math.atan2(dy, dx)


# Renvoie (vitesse_avant, vitesse_rotation) pour tourner la tortue vers angle_voulu :
# elle tourne sur place tant qu'elle n'est pas à peu près dans la bonne direction,
# puis elle avance à la vitesse donnée
def commande_vers(pose, angle_voulu, vitesse):
    # Écart d'angle ramené entre -pi et pi (sinon la tortue pourrait tourner dans le mauvais sens)
    ecart = math.atan2(math.sin(angle_voulu - pose.theta),
                       math.cos(angle_voulu - pose.theta))
    avant = vitesse if abs(ecart) < 1.0 else 0.0
    return avant, 3.0 * ecart
