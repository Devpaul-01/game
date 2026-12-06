from dataclasses import dataclass

from .release import Evidence


@dataclass(frozen=True, slots=True)
class Hint:
    level: int
    text: str


PHOTOS = frozenset({Evidence.VISITOR_PHOTO, Evidence.INCIDENT_PHOTO})
HINTS = (
    (
        Hint(
            1,
            "Look at the event type in the public door log. Which part of the entry describes what the sensor actually recorded?",
        ),
        frozenset({Evidence.PUBLIC_DOOR_LOG}),
    ),
    (
        Hint(
            2,
            "Put the visitor photo and the staff incident photo in time order. Compare what each image shows on the mount.",
        ),
        PHOTOS,
    ),
    (
        Hint(
            3,
            "The miniature was still on display in the visitor photo at 6:10 p.m. and the mount was empty in the staff incident photo at 6:14 p.m. Those observations bound the removal to after 6:10 and by 6:14 p.m.",
        ),
        PHOTOS,
    ),
)


def next_hint(discovered: frozenset[Evidence], received: int) -> Hint | None:
    if received >= len(HINTS):
        return None
    hint, prerequisites = HINTS[received]
    return hint if prerequisites <= discovered else None
