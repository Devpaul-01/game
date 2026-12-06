from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ReconstructionEvent:
    time: str
    description: str


@dataclass(frozen=True, slots=True)
class Reconstruction:
    summary: str
    events: tuple[ReconstructionEvent, ...]
    accounts: tuple[str, ...]


RECONSTRUCTION = Reconstruction(
    summary=(
        "Elias Reed took the miniature after noticing a crack. He feared he would "
        "be blamed and wanted to delay the loan’s return."
    ),
    events=(
        ReconstructionEvent(
            "Before 6:10 p.m.",
            "Mara left the gallery area for the lobby desk. Jo began the delivery "
            "inventory at the loading bay. Both stayed there through the photo window.",
        ),
        ReconstructionEvent(
            "6:10 p.m.", "The last visitor photographed the miniature on display."
        ),
        ReconstructionEvent(
            "Around 6:11:30 p.m.",
            "Elias entered through the staff passage, removed the miniature through "
            "the normal handling hatch, and tucked it into the shared transit drawer "
            "in the prep alcove.",
        ),
        ReconstructionEvent(
            "6:12 p.m.", "The visitor opened the public door to leave."
        ),
        ReconstructionEvent(
            "6:14 p.m.",
            "Elias photographed the empty mount during the closing check and filed "
            "the incident photo.",
        ),
    ),
    accounts=(
        "Mara assumed the public door stayed shut after she left the gallery. "
        "From the desk, she had no view of the door.",
        "Elias filed the incident photo. His prepared denial that he handled the "
        "miniature was false.",
        "Jo’s account placed him at the loading bay. The independent loading-bay "
        "records are what established his whereabouts.",
    ),
)
