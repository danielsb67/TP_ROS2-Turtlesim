#!/bin/bash
# Enchaîne les étapes pour faire les captures d'écran du rapport.
# Tout se passe dans cette fenêtre de terminal.

# Job control : chaque processus lancé en arrière-plan a son propre groupe
# et peut recevoir SIGINT (sinon bash l'ignore, et ros2 bag ne s'arrêterait pas proprement).
set -m
export PYTHONUNBUFFERED=1

source /opt/ros/humble/setup.bash
source ~/ros2_ws/install/setup.bash

nettoyage() {
    pkill -f turtlesim_node
    pkill -f multi_turtles_node
    pkill -f min_distance_node
    pkill -f loup_node
    pkill -f interface_node
    pkill -9 -f rqt_graph
    pkill -f "ros2 launch"
    pkill -f "ros2 bag"
    pkill -f "ros2 topic echo"
    sleep 2
}
trap nettoyage EXIT INT

# screen "<texte>" <durée avant capture> <nom du fichier>
# Affiche le bandeau, attend un peu que l'écran soit stable, puis prend la capture toute seule.
# (KEEP=1 pour ne pas effacer l'écran, quand les logs doivent rester visibles)
screen() {
    local nom="$1" duree="${2:-3}" fichier="$3"
    [ -z "$KEEP" ] && clear
    printf '\n\e[1;97;44m%s\e[0m\n' "$(printf '=%.0s' {1..70})"
    printf '\e[1;93;44m  CAPTURE : %-57s\e[0m\n' "$nom"
    printf '\e[1;97;44m%s\e[0m\n\n' "$(printf '=%.0s' {1..70})"
    sleep "$duree"
    # PAUSE=1 : on fige le jeu pendant la capture (la capture bloque l'affichage une seconde ou deux,
    # et les tortues continueraient sur leur dernière commande jusque dans le mur)
    if [ -n "$PAUSE" ]; then pkill -STOP -f loup_node; sleep 2; fi
    python3 ~/ros2_ws/capture_ecran.py "$fichier" || echo ">> capture ratée pour $fichier"
    if [ -n "$PAUSE" ]; then pkill -CONT -f loup_node; fi
    sleep 1
}

# Attend que le fichier $1 contienne au moins $2 fois le motif $3 (au plus $4 secondes)
attendre_lignes() {
    local fichier="$1" n="$2" motif="$3" max="$4" t=0
    while [ "$t" -lt "$max" ]; do
        [ "$(grep -c "$motif" "$fichier" 2>/dev/null)" -ge "$n" ] && return 0
        sleep 1; t=$((t + 1))
    done
    echo ">> délai dépassé, on continue quand même"
    return 1
}

# ETAPES="a b c d" (par défaut) permet de refaire seulement certaines figures
ETAPES="${ETAPES:-a b c d e}"

if [[ " $ETAPES " == *" a "* ]]; then
# ---------- a) Figure 6 : collisions, mode du sujet ----------
nettoyage
: > /tmp/fig_a.log
ros2 run turtlesim turtlesim_node </dev/null 2>&1 | tee /tmp/fig_a_turtlesim.log &
sleep 3
ros2 run turtlesim_tools multi_turtles_node --ros-args -p nb_turtles:=8 -p evitement:=false \
    </dev/null 2>&1 | tee /tmp/fig_a.log &
attendre_lignes /tmp/fig_a.log 3 "Collision entre" 90
KEEP=1 screen "Figure 6 : tortues + logs Collision entre ..." 3 fig6_collisions_sans_evitement
fi

if [[ " $ETAPES " == *" b "* ]]; then
# ---------- b) Figure 6 bis : évitement activé ----------
nettoyage
: > /tmp/fig_b.log
ros2 run turtlesim turtlesim_node </dev/null 2>&1 | tee /tmp/fig_b_turtlesim.log &
sleep 3
ros2 run turtlesim_tools multi_turtles_node --ros-args -p nb_turtles:=8 -p evitement:=true \
    </dev/null 2>&1 | tee /tmp/fig_b.log &
ros2 run turtlesim_tools min_distance_node --ros-args -p nb_turtles:=8 \
    </dev/null 2>&1 | tee /tmp/fig_b_mindist.log &
sleep 3
ros2 topic echo /min_distance </dev/null 2>&1 | tee /tmp/fig_b_echo.log &
sleep 20
KEEP=1 screen "Figure 6 bis : évitement, distance minimale" 3 fig6bis_evitement_distance_minimale
fi

if [[ " $ETAPES " == *" c "* ]]; then
# ---------- c) Figure 7 : rqt_graph de la partie C ----------
nettoyage
ros2 launch turtlesim_tools multi_turtles.launch.py </dev/null 2>&1 | tee /tmp/fig_c.log &
sleep 8
rqt_graph </dev/null >/tmp/fig_c_rqt.log 2>&1 &
sleep 6
screen "Figure 7 : rqt_graph" 5 fig7_rqt_graph_partie_C
fi

if [[ " $ETAPES " == *" d "* ]]; then
# ---------- d) Bonus ros2 bag ----------
nettoyage
rm -rf ~/ros2_ws/bag_partie_c
ros2 launch turtlesim_tools multi_turtles.launch.py </dev/null 2>&1 | tee /tmp/fig_d.log &
sleep 8
ros2 bag record -o ~/ros2_ws/bag_partie_c /turtle1/pose /turtle2/pose /min_distance \
    </dev/null >/tmp/fig_d_bag.log 2>&1 &
bag_pid=$!
sleep 20
kill -INT "$bag_pid"
wait "$bag_pid" 2>/dev/null
sleep 1
clear
ros2 bag info ~/ros2_ws/bag_partie_c
KEEP=1 screen "Bonus : ros2 bag info" 3 bonus_ros2_bag_info
fi

if [[ " $ETAPES " == *" e "* ]]; then
# ---------- e) Figures 8 et 8 bis : jeu du loup ----------
# ros2 run (et pas loup.launch.py) car le launch force humain à True.
# vitesse_proie à 1.9 pour que les loups automatiques finissent la partie (au-dessus de 2.2 environ ils n'y arrivent plus).
nettoyage
: > /tmp/fig_e.log
ros2 run turtlesim turtlesim_node </dev/null 2>&1 | tee /tmp/fig_e_turtlesim.log &
sleep 3
ros2 run turtlesim_tools loup_node --ros-args -p humain:=false -p nb_turtles:=10 -p vitesse_proie:=1.9 \
    </dev/null 2>&1 | tee /tmp/fig_e.log &
sleep 2
ros2 run turtlesim_tools interface_node </dev/null 2>&1 | tee /tmp/fig_e_interface.log &
sleep 10
PAUSE=1 KEEP=1 screen "Figure 8 : jeu du loup, proies en fuite" 2 fig8_jeu_du_loup_proies_en_fuite
# La fin de partie est signalée par le log "VICTOIRE en ..." de loup_node
attendre_lignes /tmp/fig_e.log 1 "VICTOIRE en" 180
sleep 2
PAUSE=1 KEEP=1 screen "Figure 8 bis : fin de partie" 2 fig8bis_jeu_du_loup_fin_de_partie
fi

# ---------- fin ----------
nettoyage
printf '\nTerminé, toutes les figures sont faites\n'
touch /tmp/fig_termine
printf 'Appuie sur Entrée pour fermer...'
read -r
