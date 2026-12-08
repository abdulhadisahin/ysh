"""Calculation modules of each project family (the report context filters snapshots with it)."""


FAMILY_MODULES = {
    'fuel': ('pipe_design', 'transfer_pump', 'discharge_head_loss', 'suction_npsh'),
    'fire': ('foam', 'hw'),
    'seawater': ('pipe_design', 'discharge_head_loss', 'suction_npsh'),
}
