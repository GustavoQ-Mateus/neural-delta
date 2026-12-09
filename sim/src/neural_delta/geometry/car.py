from dataclasses import dataclass

from build123d import Solid

from neural_delta.aero.mode import AeroMode
from neural_delta.geometry.bodywork import bodywork_parts
from neural_delta.geometry.floor import floor_parts
from neural_delta.geometry.solids import fuse_into_one
from neural_delta.geometry.wheels import WheelName, wheel
from neural_delta.geometry.wings import Wing, front_wing, rear_wing

BODY_REGION = "body"


@dataclass(frozen=True, slots=True)
class Car:
    mode: AeroMode
    body: Solid
    wheels: dict[WheelName, Solid]
    floor: tuple[Solid, ...]
    front_wing: Wing
    rear_wing: Wing

    def regions(self) -> dict[str, Solid]:
        return {BODY_REGION: self.body, **{name.value: solid for name, solid in self.wheels.items()}}


def build_car(mode: AeroMode) -> Car:
    floor = floor_parts()
    front = front_wing(mode)
    rear = rear_wing(mode)
    body = fuse_into_one(
        [*bodywork_parts(), *floor, *front.elements, *front.structure, *rear.elements, *rear.structure]
    )
    return Car(
        mode=mode,
        body=body,
        wheels={name: wheel(name) for name in WheelName},
        floor=floor,
        front_wing=front,
        rear_wing=rear,
    )
