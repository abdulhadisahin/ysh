"""Central semantic tokens for the D243 naval engineering interface.

The values here deliberately describe roles rather than pages.  Calculation
screens can retain a small module accent, while the shell, typography and
primary actions all speak the same restrained navy / white / gold language.
"""

NAVY = "#102B46"
DEEP_NAVY = "#091B2D"
NAVY_TEXT = "#152B3F"
WHITE = "#FFFFFF"
# Gold is an accent and action cue, never a severity signal.
GOLD = "#F2B705"
GOLD_DARK = "#7B5A17"
GOLD_SOFT = "#FFF8DC"
GOLD_BORDER = "#F0D77A"
# The results the user looks for first (the yellow cells of the workbook); red when the value is not acceptable.
KEY_RESULT_SURFACE = "#FFE45C"
KEY_RESULT_BORDER = "#D9A900"
KEY_ERROR_SURFACE = "#FFD9D9"
KEY_ERROR = "#B71C1C"

# Identity accents taken from the D243 patch: sea blue for flow/selection, sunset orange for
# decorative rules only (never a state colour; WARNING stays amber and always carries a word).
SEA = "#1E7FE0"
SEA_DARK = "#1766C4"
SUNSET = "#F26B1D"

# Pipe is the first D243 master screen, so its visual accent intentionally
# aligns to the product accent rather than creating a competing neon identity.
PIPE = GOLD
PIPE_DARK = GOLD_DARK
PIPE_DEEP = "#5D4311"
PIPE_SOFT = GOLD_SOFT
PIPE_HOVER_SOFT = "#FCEFB8"
PIPE_PRESSED_SOFT = "#F6E08A"
PIPE_BORDER = GOLD_BORDER
PIPE_DISABLED = "#E2D7BB"
PIPE_ACTION_HOVER = "#163957"
PIPE_ACTION_PRESSED = "#091B2D"
# Transfer now follows the shared D243 product accent rather than retaining a
# competing module-orange visual system.
TRANSFER = GOLD
TRANSFER_SOFT = GOLD_SOFT
# Discharge adopts the shared D243 navy-led presentation; gold remains the
# restrained engineering-result accent rather than a competing bright blue.
DISCHARGE = NAVY
DISCHARGE_SOFT = GOLD_SOFT
SUCTION = "#35698F"
SUCTION_SOFT = "#EEF4F8"

APP_BACKGROUND = "#EEF2F5"
# Shell branding is independent of module gold and engineering warning amber.
SHELL_CYAN = "#27C4D4"
SHELL_CYAN_DARK = "#087F8C"
SHELL_CYAN_LIGHT = "#A8EEF3"
FIRE_SELECTOR_INACTIVE = "#C94454"
FIRE_SELECTOR_TEXT = WHITE
FIRE_SELECTOR_ACTIVE = "#B51F32"
FIRE_SELECTOR_HOVER = "#991B2B"
FIRE_SELECTOR_PRESSED = "#7C1523"
HEADER_SURFACE = SHELL_CYAN
RIBBON_SURFACE = SHELL_CYAN
SECONDARY_SURFACE = "#F4F6F8"
SIDEBAR_SURFACE = NAVY
WORKSPACE_SURFACE = APP_BACKGROUND
CARD_SURFACE = WHITE
RESULT_SURFACE = "#F9FBFC"
FORMULA_SURFACE = "#F8F7F3"
INFO_SURFACE = "#EDF5FF"
TEXT_PRIMARY = NAVY_TEXT
TEXT_SECONDARY = "#5B6B82"
TEXT_MUTED = "#7C8BA1"
BORDER = "#D3DAE1"
STRONG_BORDER = "#A9B7C4"
DIVIDER = "#E3E8EC"
ON_ACCENT = WHITE

# The shell uses a restrained tonal step inside the fixed two-row navy header.
HEADER_GROUP_SURFACE = "#0A2B54"
HEADER_GROUP_BORDER = "#3A5F8C"
HEADER_GROUP_TEXT = "#EAF3FF"
HEADER_MUTED_TEXT = "#C8D7EE"

INFO = "#1677E8"
SUCCESS = "#159A55"
SUCCESS_SURFACE = "#EDF9F2"
WARNING = "#E98600"
WARNING_SURFACE = "#FFF6E8"
ERROR = "#E52B32"
ERROR_SURFACE = "#FFF0F1"
CRITICAL_ENGINEERING = "#8E1028"
CRITICAL_ENGINEERING_SURFACE = "#FCECEF"

# Compatibility aliases used by the current shared presentation components.
BACKGROUND = APP_BACKGROUND
SURFACE = CARD_SURFACE
SURFACE_ALT = WORKSPACE_SURFACE
# Generic application-primary compatibility values remain aligned with the
# navy-led D243 product identity rather than a module-specific accent.
PRIMARY = NAVY
PRIMARY_HOVER = DEEP_NAVY
PRIMARY_SOFT = "#E9EFF4"
SECONDARY = NAVY
SECONDARY_SOFT = INFO_SURFACE
FORMULA = GOLD_DARK
FORMULA_SOFT = GOLD_SOFT
SUCCESS_SOFT = SUCCESS_SURFACE
WARNING_SOFT = WARNING_SURFACE
DANGER = ERROR
DANGER_SOFT = ERROR_SURFACE

# Selected-tab fills, one per calculation page. Same saturation family, white text, used on tabs only.
TAB_COLORS = {
    "pipe_design": "#1766C4",
    "transfer_pump": "#0E8A8F",
    "discharge_head_loss": "#4B5FBF",
    "suction_npsh": "#7A5BB5",
}
