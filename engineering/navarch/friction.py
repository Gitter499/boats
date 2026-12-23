import numpy as np
from . import NU

def cf_ittc57(speed, length, nu=NU):
    """ITTC-1957 model-ship correlation line. Clamped below Re=1e5."""
    re = np.maximum(np.asarray(speed, float) * length / nu, 1e5)
    return 0.075 / (np.log10(re) - 2.0) ** 2
