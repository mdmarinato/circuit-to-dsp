"""Closed registry of exact fixed native models; no arbitrary backend selection."""
from dataclasses import dataclass
import json

from scripts.check_daw_session_evidence import no_duplicate_keys, require
from scripts import scoped_capture_attenuverter as attenuverter
from scripts import scoped_capture_adder as adder
from scripts import scoped_capture_bus_driver as bus_driver


@dataclass(frozen=True)
class CaptureModel:
    slug: str
    schema: str
    module: object

    @property
    def input_channels(self):
        return tuple(self.module.INPUT_HEADER)

    @property
    def output_channels(self):
        return tuple(self.module.OUTPUT_HEADER)

    @property
    def plan_kind(self):
        return "scoped_" + self.slug + "_capture_window_plan"

    @property
    def calibration_kind(self):
        return "scoped_" + self.slug + "_calibration_declaration"

    @property
    def latency(self):
        return self.module.LATENCY

    def identity_bytes(self):
        return self.module.identity_bytes()

    def predict(self, inputs, model):
        return self.module.predict(inputs, model)


ATTENUVERTER = CaptureModel("attenuverter", "scoped-capture-attenuverter-model-v1", attenuverter)
ADDER = CaptureModel("adder", "scoped-capture-adder-model-v1", adder)
BUS_DRIVER = CaptureModel("bus_driver", "scoped-capture-bus-driver-model-v1", bus_driver)
MODELS = (ATTENUVERTER, ADDER, BUS_DRIVER)


def resolve_model(raw):
    require(isinstance(raw, bytes) and 0 < len(raw) <= 262144, "Require bounded model descriptor.")
    data = json.loads(raw, object_pairs_hook=no_duplicate_keys)
    require(isinstance(data, dict), "Require exact model descriptor object.")
    choices = [m for m in MODELS if data.get("schema") == m.schema]
    require(len(choices) == 1, "Unsupported scoped model descriptor.")
    model = choices[0]
    require(raw == model.identity_bytes(), "Exact declared model descriptor differs.")
    return model
