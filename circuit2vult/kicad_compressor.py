"""KiCad XML bridge for the authored feed-forward behavioral compressor."""

from .compressor_upload import compressor_artifacts
from .kicad_leveler import kicad_dynamics_artifacts


COMPRESSOR_SHAPE = {"components": 9, "nets": 6, "pin_contacts": 15}


def kicad_compressor_artifacts(data, *, topology=None, manual_ports=False):
    # The distinct embedded primitive library prevents ambiguous promotion
    # of generic XML or of another behavioral family with a similar graph.
    return kicad_dynamics_artifacts(data, label="compressor", library="C2DSP_Compressor",
                                    shape=COMPRESSOR_SHAPE, render=compressor_artifacts,
                                    topology=topology, manual_ports=manual_ports)
