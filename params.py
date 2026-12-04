"""params.py: every shared number in the project lives here (proposal D-010).  Owner: whole team.

Each number keeps its original owner and source; this file only gives them one home,
so a change here reaches every module at once. Change a value only through a reviewed PR,
and say in the PR which results it changes.

Units: power W, frequency GHz, temperature degC, thermal resistance K/W,
heat capacity J/K, time s.
"""

# ---- Power model (Role 1, Sharbel) ----
P_IDLE = 10.0     # Idle power [W]
K = 50.0          # Dynamic power coefficient [W]
F_REF = 1.0       # Reference frequency [GHz]

# ---- Actuator limits (D-001, proposed by Wasem; illustrative, not a real GPU spec) ----
F_MIN = 0.5       # Minimum clock frequency [GHz]
F_MAX = 1.3       # Maximum clock frequency [GHz]

# ---- Thermal model (Role 1, Sharbel) ----
CD = 20.0         # Die thermal capacitance [J/K]
CH = 100.0        # Heatsink thermal capacitance [J/K]
RDH = 0.3         # Die-to-heatsink resistance [K/W]
RHA = 0.5         # Heatsink-to-air resistance, normal cooling [K/W]
RHA_WEAK = 0.7    # Heatsink-to-air resistance, weak cooling (fault) [K/W]
TA = 25.0         # Ambient temperature [degC]

# ---- Control target and timing (team assumptions, from Sharbel) ----
T_REF = 75.0      # Target die temperature [degC]
DT = 0.1          # Simulation and controller time step [s]
