"""Perception: camera model, detector, landmark tracker. Submodules import OpenCV lazily where possible."""
from helm.perception.tracker import Tracker

__all__ = ['Tracker', 'CameraDetector']


def __getattr__(name):                       # keeps `from helm.perception import Tracker` free of OpenCV
    if name == 'CameraDetector':
        from helm.perception.detector import CameraDetector
        return CameraDetector
    raise AttributeError(name)
