from dataclasses import dataclass
from types import MappingProxyType

from .empty_case import Evidence


@dataclass(frozen=True, slots=True)
class EvidenceCard:
    source_id: Evidence
    title: str
    provenance: str
    establishes: str
    limits: str
    text_equivalent: str


EVIDENCE_CARDS = MappingProxyType(
    {
        Evidence.PUBLIC_DOOR_LOG: EvidenceCard(
            Evidence.PUBLIC_DOOR_LOG,
            "Public door log",
            "Gallery entrance sensor",
            "The public gallery door opened at 6:12 p.m.",
            "The sensor records no identity, direction of travel, or removal time.",
            "Public gallery door. Door opened at 6:12 p.m.",
        ),
        Evidence.ROUTE_DIAGRAM: EvidenceCard(
            Evidence.ROUTE_DIAGRAM,
            "Gallery route diagram",
            "Gallery entrance inspection",
            "The lobby door and the staff passage both lead into the gallery. "
            "Only the public door is monitored by the sensor.",
            "The diagram records no crossings or occupants.",
            "One route goes from the lobby through the public door to the gallery. "
            "A separate passage connects the prep alcove with the gallery. "
            "The diagram marks the sensor at the public door only.",
        ),
        Evidence.VISITOR_PHOTO: EvidenceCard(
            Evidence.VISITOR_PHOTO,
            "Visitor photo",
            "Timestamped image in the gallery incident packet",
            "The miniature is on the display mount at 6:10 p.m.",
            "The image supplies no alibi for any suspect.",
            "The painted miniature is visible on the display mount. Timestamp 6:10 p.m.",
        ),
        Evidence.INCIDENT_PHOTO: EvidenceCard(
            Evidence.INCIDENT_PHOTO,
            "Staff incident photo",
            "Gallery incident packet filed by Elias Reed",
            "The same display mount is empty by 6:14 p.m.",
            "The photograph records no removal and does not show when or how Elias first entered.",
            "The mount is empty. Timestamp 6:14 p.m. Filed by Elias Reed.",
        ),
        Evidence.DISPLAY_INSPECTION: EvidenceCard(
            Evidence.DISPLAY_INSPECTION,
            "Display inspection",
            "Gallery exhibit condition check",
            "The glass and seals around access other than the normal handling hatch are intact. "
            "Using one of those openings would have disturbed a seal.",
            "The inspection records no person using the handling hatch.",
            "The fixed front glass and the seals around access other than the hatch show no damage.",
        ),
        Evidence.ACCESS_SHEET: EvidenceCard(
            Evidence.ACCESS_SHEET,
            "Handling access sheet",
            "Handling instructions kept in the prep alcove",
            "The hatch checks the person in the single-person recess. "
            "The roster lists Mara Vale, Elias Reed, and Jo Bell.",
            "The system keeps no person or time log for an actual opening.",
            "The instructions say the hatch checks the one person in the recess against the roster. "
            "The registered names are Mara Vale, Elias Reed, and Jo Bell.",
        ),
        Evidence.DESK_CAMERA: EvidenceCard(
            Evidence.DESK_CAMERA,
            "Desk camera record",
            "Lobby desk camera",
            "Mara Vale is visibly at the desk continuously from 6:09 to 6:15 p.m.",
            "The recording does not show the gallery door.",
            "Mara remains visible at the desk throughout the continuous 6:09–6:15 p.m. recording.",
        ),
        Evidence.BAY_CAMERA: EvidenceCard(
            Evidence.BAY_CAMERA,
            "Loading-bay camera record",
            "Fixed camera at the loading bay",
            "Jo Bell is visible checking the delivery inventory continuously from 6:09 to 6:15 p.m.",
            "The recording does not show the display.",
            "Jo stays in view at the loading bay throughout the continuous 6:09–6:15 p.m. recording.",
        ),
        Evidence.COURIER_RECORDING: EvidenceCard(
            Evidence.COURIER_RECORDING,
            "Courier inventory recording",
            "Courier recording filed with delivery paperwork",
            "Jo Bell is visible at the loading bay continuously from 6:09 to 6:15 p.m. "
            "The courier's timestamp was independently checked.",
            "The recording does not show who reached the display.",
            "The courier's camera shows Jo in the loading bay throughout the continuous "
            "6:09–6:15 p.m. recording. The timestamp was checked independently.",
        ),
    }
)
