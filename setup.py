from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'emergency_stop_nav'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # launch, config, worlds 폴더 설치
        (os.path.join('share', package_name, 'launch'),
            glob('launch/*.py')),
        (os.path.join('share', package_name, 'config'),
            glob('config/*.yaml') + glob('config/*.pt')),
        (os.path.join('share', package_name, 'worlds'),
            glob('worlds/*.world')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='steezer',
    maintainer_email='steeze1213@gmail.com',
    description='YOLOv8 기반 객체 검출 시 비상정지 주행 노드',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'goal_driver = emergency_stop_nav.goal_driver:main',
            'webcam_bridge = emergency_stop_nav.webcam_bridge:main',
            'yolo_detector = emergency_stop_nav.yolo_detector:main',
            'emergency_stop = emergency_stop_nav.emergency_stop:main',
        ],
    },
)
