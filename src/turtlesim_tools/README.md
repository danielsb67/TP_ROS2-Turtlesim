# TP ROS2 Turtlesim

Package ROS2 en Python pour le TP « Initiation à la Robotique » (M2 MESI, Université de Strasbourg). Plusieurs nœuds pilotent le simulateur Turtlesim, du simple affichage de cadran jusqu'à un jeu du loup.

## Prérequis

- Ubuntu 22.04 et ROS2 Humble
- turtlesim et tkinter (tkinter ne sert qu'à la fenêtre « Rejouer » du jeu)
- colcon

```bash
sudo apt install ros-humble-turtlesim python3-tk python3-colcon-common-extensions
```

## Compilation

```bash
mkdir -p ~/ros2_ws/src && cd ~/ros2_ws/src
git clone https://github.com/danielsb67/TP_ROS2-Turtlesim.git turtlesim_tools
cd ~/ros2_ws
source /opt/ros/humble/setup.bash
colcon build --packages-select turtlesim_tools
source install/setup.bash
```

Les deux `source` sont à refaire dans chaque nouveau terminal. Après une modification du code ou d'un fichier launch, relance `colcon build`.

## Lancer un nœud (ros2 run)

Lance d'abord Turtlesim dans un terminal, puis un nœud dans un autre.

```bash
ros2 run turtlesim turtlesim_node
```

| Nœud | Rôle | Commande |
|---|---|---|
| quadrant_node | affiche le cadran de turtle1 (partie A) | `ros2 run turtlesim_tools quadrant_node` |
| two_turtles_node | crée turtle2 et déplace les deux tortues, avec rebond sur les murs (partie B) | `ros2 run turtlesim_tools two_turtles_node` |
| multi_turtles_node | N tortues, détection de collisions, évitement (partie C) | `ros2 run turtlesim_tools multi_turtles_node` |
| min_distance_node | publie la distance minimale entre tortues sur `/min_distance` (bonus) | `ros2 run turtlesim_tools min_distance_node` |
| loup_node | jeu du loup | `ros2 run turtlesim_tools loup_node` |
| interface_node | fenêtre avec le résultat et le bouton « Rejouer » | `ros2 run turtlesim_tools interface_node` |

Pour piloter turtle1 au clavier (avec `quadrant_node`, ou avec `loup_node` quand `humain` vaut `True`), lance `ros2 run turtlesim turtle_teleop_key` dans un autre terminal.

Ne lance qu'un seul nœud parmi `two_turtles_node`, `multi_turtles_node` et `loup_node` à la fois, car ils se disputeraient les mêmes tortues.

## Lancer avec un fichier launch (ros2 launch)

Chaque launch démarre Turtlesim et les nœuds nécessaires.

```bash
ros2 launch turtlesim_tools two_turtles.launch.py
ros2 launch turtlesim_tools multi_turtles.launch.py   # avec min_distance_node
ros2 launch turtlesim_tools loup.launch.py            # avec la fenêtre « Rejouer »
```

Les valeurs écrites dans un fichier launch remplacent les valeurs par défaut du code.

## Paramètres

On les donne en ligne de commande avec `--ros-args -p nom:=valeur`. Un nombre décimal s'écrit avec un point (`2.0` et pas `2`), sinon ROS refuse de démarrer le nœud.

```bash
ros2 run turtlesim_tools multi_turtles_node --ros-args -p nb_turtles:=6 -p evitement:=false
```

| Nœud | Paramètre | Défaut | Rôle |
|---|---|---|---|
| multi_turtles_node | `nb_turtles` | 4 | nombre de tortues |
| multi_turtles_node | `evitement` | True | True pour que les tortues s'évitent, False pour la réaction aléatoire du sujet |
| multi_turtles_node | `vitesse_max` | 2.0 | vitesse linéaire maximale |
| multi_turtles_node | `periode` | 0.1 | période du timer en secondes |
| min_distance_node | `nb_turtles` | 4 | nombre de tortues surveillées (même valeur que le nœud qui les crée) |
| loup_node | `nb_turtles` | 100 | nombre total de tortues, loup compris |
| loup_node | `humain` | True | True pour piloter turtle1 au clavier, False pour une démo automatique |
| loup_node | `vitesse_loup` | 1.8 | vitesse des loups pilotés par le nœud |
| loup_node | `vitesse_proie` | 3.0 | vitesse des proies |
| loup_node | `distance_capture` | 0.5 | distance sous laquelle une proie est capturée |

## Jeu du loup

turtle1 est le loup et part en bas à gauche, les autres tortues sont des proies qui fuient. Une proie touchée devient un loup (trait noir épais) et poursuit les autres. La partie se termine quand il n'y a plus de proie. Le bouton « Rejouer » appelle le service `/rejouer`, qu'on peut aussi appeler à la main.

```bash
ros2 service call /rejouer std_srvs/srv/Trigger
```

## Licence

MIT, voir le fichier LICENSE.
