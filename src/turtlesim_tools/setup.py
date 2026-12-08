from glob import glob
from setuptools import find_packages, setup

package_name = 'turtlesim_tools'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # Installe les fichiers launch pour que "ros2 launch" les trouve
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='dbal',
    maintainer_email='266094334+danielsb67@users.noreply.github.com',
    description='TP Turtlesim (ROS2 Humble) : noeuds Python, fichiers launch et jeu du loup',
    license='MIT',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'quadrant_node = turtlesim_tools.quadrant_node:main',
            'two_turtles_node = turtlesim_tools.two_turtles_node:main',
            'multi_turtles_node = turtlesim_tools.multi_turtles_node:main',
            'min_distance_node = turtlesim_tools.min_distance_node:main',
            'loup_node = turtlesim_tools.loup_node:main',
            'interface_node = turtlesim_tools.interface_node:main',
        ],
    },
)
