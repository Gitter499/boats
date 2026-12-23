"""Small-craft naval architecture toolkit used to size both boats.

Everything is SI unless a name says otherwise. Each module states the published
method it implements and its validity range, and warns when used outside it.
"""
G = 9.80665
RHO_FRESH = 998.0      # Nathan Benderson Park is a freshwater lake
RHO_BRACKISH = 1010.0  # Portsmouth City Park, Western Branch Elizabeth River (brackish)
NU = 1.05e-6           # m2/s at ~18 C
P_ATM = 101325.0
P_VAP = 2060.0         # Pa at 18 C
RHO_AIR = 1.225
KG_PER_LB = 0.45359237
M_PER_MILE = 1609.344
MPS_PER_KT = 0.514444
