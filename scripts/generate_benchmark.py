#!/usr/bin/env python3
"""Generate the transparent LIGTAS-AI sample corpus and locked benchmark.

The sample passages are researcher-authored paraphrases of the official sources
listed in ``data/sources/manifest.json``. They are intentionally small enough
for unit tests and offline demonstrations. They are not a substitute for the
full, adviser-approved corpus acquisition workflow.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "data" / "sources" / "manifest.json"
CORPUS_DIR = ROOT / "data" / "sample_corpus"
BENCHMARK_DIR = ROOT / "data" / "benchmark"
GENERATED_AT = "2026-07-15"


def qa(intent: str, en: str, fil: str, taglish: str, answer: str) -> dict[str, str]:
    return {
        "intent": intent,
        "en": en,
        "fil": fil,
        "taglish": taglish,
        "answer": answer,
    }


def topic(
    source_id: str,
    section: str,
    hazard: str,
    text: str,
    questions: list[dict[str, str]],
) -> dict[str, Any]:
    if len(questions) != 4:
        raise ValueError("Every answerable topic must define exactly four questions")
    return {
        "source_id": source_id,
        "section": section,
        "hazard": hazard,
        "text": text,
        "questions": questions,
    }


TOPICS = [
    topic(
        "pagasa-floods",
        "When warned of flood",
        "flood",
        "When an official flood warning is issued, watch for rapidly rising water and follow official emergency instructions. If evacuation becomes necessary, leave for a safer place before roads or paths are cut off. Store drinking water because service can be interrupted, move important belongings to upper levels, and switch off the building's main electricity supply before evacuating when it is safe to do so.",
        [
            qa("flood_warning_monitor", "What should you monitor after an official flood warning?", "Ano ang dapat bantayan pagkatapos ng opisyal na babala sa baha?", "Ano ang dapat i-monitor after ng official flood warning?", "Watch for rapidly rising floodwater and follow official emergency instructions."),
            qa("flood_warning_evacuation_timing", "When should a household evacuate after a flood warning?", "Kailan dapat lumikas ang isang pamilya matapos ang babala sa baha?", "Kailan dapat mag-evacuate ang household after a flood warning?", "Evacuate before access roads or paths are cut off by floodwater."),
            qa("flood_warning_water_storage", "Why should drinking water be stored before flooding?", "Bakit dapat mag-imbak ng inuming tubig bago ang baha?", "Bakit kailangan mag-store ng drinking water before bumaha?", "Water service may be interrupted during flooding."),
            qa("flood_warning_electricity", "What should be done with the main electrical switch before evacuating for a flood?", "Ano ang dapat gawin sa main switch ng kuryente bago lumikas dahil sa baha?", "Ano ang gagawin sa main electrical switch bago mag-evacuate dahil sa flood?", "Turn off the main electricity supply before evacuating when it is safe to do so."),
        ],
    ),
    topic(
        "pagasa-floods",
        "During the flood",
        "flood",
        "During a flood, avoid places subject to sudden flooding. Do not cross a river or flowing stream when the water is above knee level, and treat water-covered roads and bridges as unsafe because their condition cannot be seen. Do not swim or boat in swollen rivers. Use clean drinking water, preferably boiled when safety is uncertain, and eat properly cooked food protected from contamination.",
        [
            qa("flood_avoid_flash_areas", "Which places should be avoided during a flood?", "Anong mga lugar ang dapat iwasan habang may baha?", "Anong areas ang dapat i-avoid during a flood?", "Avoid places subject to sudden flooding and swollen waterways."),
            qa("flood_crossing_limit", "Should you cross a flowing stream when the water is above your knee?", "Dapat bang tumawid sa umaagos na tubig kapag lampas-tuhod ito?", "Okay bang tumawid sa flowing stream kapag above the knee ang tubig?", "No. Do not cross a flowing stream when water is above knee level."),
            qa("flood_covered_roads", "Why are water-covered roads and bridges dangerous?", "Bakit mapanganib ang mga kalsada at tulay na natatakpan ng tubig?", "Bakit dangerous ang water-covered roads and bridges?", "Floodwater hides the road or bridge condition, so it should be treated as unsafe."),
            qa("flood_safe_drinking_water", "What kind of water should be used for drinking during a flood?", "Anong uri ng tubig ang dapat inumin habang may baha?", "Anong water ang safe inumin during a flood?", "Use clean water, preferably boiled when its safety is uncertain."),
        ],
    ),
    topic(
        "pagasa-floods",
        "After the flood",
        "flood",
        "After floodwater recedes, return to a dwelling cautiously and only when local authorities say it is safe. Use a flashlight rather than a candle, lantern, or torch because leaking fuel or other flammable material may be present. Keep rubbish and plastic out of drainage channels so they do not cause another blockage. Continue using safe water and protecting food from contamination.",
        [
            qa("flood_return_authority", "When is it appropriate to return home after a flood?", "Kailan nararapat bumalik sa bahay pagkatapos ng baha?", "Kailan okay bumalik sa bahay after a flood?", "Return cautiously only after local authorities say the area is safe."),
            qa("flood_flashlight", "Why should a flashlight be used when re-entering a flooded home?", "Bakit flashlight ang dapat gamitin sa muling pagpasok sa binahang bahay?", "Bakit flashlight ang gamitin when re-entering a flooded house?", "A flashlight avoids an open flame where leaking fuel or flammable material may be present."),
            qa("flood_drainage_waste", "What should be kept out of drainage channels after a flood?", "Ano ang dapat ilayo sa mga daluyan ng tubig pagkatapos ng baha?", "Ano ang hindi dapat ilagay sa drainage after a flood?", "Keep rubbish and plastic out of drainage channels."),
            qa("flood_food_after", "How should food and water be handled after flooding?", "Paano dapat pangasiwaan ang pagkain at tubig pagkatapos ng baha?", "Paano i-handle ang food and water after flooding?", "Continue using safe water and protect food from contamination."),
        ],
    ),
    topic(
        "pagasa-flood-forecasting",
        "Purpose and operation of flood forecasting",
        "flood",
        "Flood forecasting is a continuous monitoring activity even when flooding appears unlikely. Hydrological and meteorological observations help forecasters identify the beginning of a possible flood-producing situation. A timely warning provides lead time for protective action. Flood bulletins are issued when a potential flooding situation is present, so users should consult the latest official PAGASA and local advisories rather than treating an old bulletin as current.",
        [
            qa("flood_forecasting_continuous", "Is flood forecasting done only when a flood is already happening?", "Ginagawa lamang ba ang flood forecasting kapag may baha na?", "Ginagawa lang ba ang flood forecasting kapag ongoing na ang flood?", "No. Flood forecasting requires continuous monitoring, even when flooding appears unlikely."),
            qa("flood_warning_lead_time", "Why is lead time important in a flood warning?", "Bakit mahalaga ang lead time sa babala sa baha?", "Bakit important ang lead time sa flood warning?", "Lead time lets people take protective action before conditions become worse."),
            qa("flood_forecast_inputs", "What observations support flood forecasting?", "Anong mga obserbasyon ang ginagamit sa flood forecasting?", "Anong observations ang gamit for flood forecasting?", "Hydrological and meteorological observations support flood forecasting."),
            qa("flood_bulletin_currency", "Can an old flood bulletin be treated as a current warning?", "Maaari bang ituring na kasalukuyang babala ang lumang flood bulletin?", "Pwede bang gamitin as current warning ang old flood bulletin?", "No. Consult the latest official PAGASA and local advisories."),
        ],
    ),
    topic(
        "pagasa-tcws",
        "Tropical Cyclone Wind Signal overview",
        "typhoon",
        "A Tropical Cyclone Wind Signal warns a specified land area about expected tropical-cyclone winds. The current system has five numbered levels. A higher signal generally indicates a stronger wind threat and a shorter lead time before the expected onset. A signal describes a forecast threat for an area; it is not a measurement of the exact wind at every house and it does not replace the latest tropical cyclone bulletin.",
        [
            qa("tcws_purpose", "What does a Tropical Cyclone Wind Signal warn about?", "Tungkol saan ang babala ng Tropical Cyclone Wind Signal?", "Ano ang warning na binibigay ng Tropical Cyclone Wind Signal?", "It warns a specified land area about expected winds from a tropical cyclone."),
            qa("tcws_levels", "How many numbered levels are in the current TCWS system?", "Ilang antas ang kasalukuyang TCWS system?", "Ilang numbered levels meron ang current TCWS system?", "The current TCWS system has five numbered levels."),
            qa("tcws_higher_signal", "What does a higher TCWS number generally mean?", "Ano ang karaniwang ibig sabihin ng mas mataas na numero ng TCWS?", "Ano usually ang meaning ng higher TCWS number?", "It generally means a stronger wind threat and a shorter warning lead time."),
            qa("tcws_not_exact_measurement", "Does a wind signal state the exact wind at every house?", "Sinasabi ba ng wind signal ang eksaktong hangin sa bawat bahay?", "Exact wind ba sa bawat house ang sinasabi ng wind signal?", "No. It describes a forecast wind threat for a specified area."),
        ],
    ),
    topic(
        "pagasa-tcws",
        "Using the TCWS system",
        "typhoon",
        "Local wind can differ from the general threat described by a wind signal because of terrain, elevation, exposure, and nearby buildings. Offshore water and high ground may experience stronger winds than sheltered places. Signal levels may be raised or lowered as a cyclone's intensity, wind extent, direction, or speed changes, and a level can sometimes be skipped when conditions change quickly.",
        [
            qa("tcws_local_variation", "Why can local wind differ from the TCWS threat for an area?", "Bakit maaaring iba ang lokal na hangin sa banta ng TCWS para sa isang lugar?", "Bakit puwedeng different ang local wind sa TCWS threat ng area?", "Terrain, elevation, exposure, and nearby buildings can change local wind."),
            qa("tcws_exposed_places", "Where may winds be stronger than in sheltered places?", "Saan maaaring mas malakas ang hangin kaysa sa mga protektadong lugar?", "Saan puwedeng mas strong ang winds kaysa sa sheltered areas?", "Winds may be stronger over offshore water and on high ground."),
            qa("tcws_changes", "What cyclone changes can cause a wind signal to be updated?", "Anong pagbabago sa bagyo ang maaaring magpabago sa wind signal?", "Anong cyclone changes ang puwedeng mag-update ng wind signal?", "Changes in intensity, wind extent, direction, or movement speed can update a signal."),
            qa("tcws_skip_level", "Can PAGASA skip a TCWS level when conditions change quickly?", "Maaari bang lumaktaw ng antas ang PAGASA kapag mabilis magbago ang kondisyon?", "Can PAGASA skip a TCWS level kapag mabilis ang changes?", "Yes. A signal level can sometimes be skipped when conditions change quickly."),
        ],
    ),
    topic(
        "pagasa-tropical-cyclone",
        "Tropical cyclone hazards and information",
        "typhoon",
        "Tropical cyclones can bring several hazards at the same time, including destructive wind, intense or prolonged rain, flooding, and coastal effects such as storm surge. Preparedness must respond to the hazards identified for the locality, not just the cyclone category or track line. Follow the latest PAGASA bulletin and local government instructions because conditions and affected areas can change.",
        [
            qa("cyclone_multiple_hazards", "What hazards can a tropical cyclone bring besides strong wind?", "Anong mga panganib bukod sa malakas na hangin ang maaaring dala ng bagyo?", "Aside from strong winds, anong hazards ang dala ng tropical cyclone?", "It can bring intense rain, flooding, and coastal effects such as storm surge."),
            qa("cyclone_track_not_enough", "Why should preparedness not rely only on a cyclone track line?", "Bakit hindi dapat umasa lamang sa track line ng bagyo sa paghahanda?", "Bakit hindi enough ang cyclone track line for preparedness?", "Different hazards can affect areas away from the track, so use locality-specific warnings."),
            qa("cyclone_latest_bulletin", "Which source should be checked as cyclone conditions change?", "Anong sanggunian ang dapat tingnan habang nagbabago ang kondisyon ng bagyo?", "Anong source ang iche-check habang nagbabago ang cyclone conditions?", "Check the latest PAGASA bulletin and local government instructions."),
            qa("cyclone_local_hazards", "What should determine a household's cyclone preparations?", "Ano ang dapat maging batayan ng paghahanda ng pamilya sa bagyo?", "Ano ang basis ng household preparations for a cyclone?", "Prepare for the specific hazards identified for the household's locality."),
        ],
    ),
    topic(
        "pagasa-par",
        "PAGASA tropical cyclone monitoring domains",
        "typhoon",
        "PAGASA monitors tropical cyclones in three nested domains: the Philippine Area of Responsibility, the Tropical Cyclone Advisory Domain, and the Tropical Cyclone Information Domain. The PAR is the smallest and innermost. A cyclone's presence in a monitoring domain determines the type of PAGASA information issued; being outside the PAR does not automatically mean it is unmonitored or harmless.",
        [
            qa("par_three_domains", "How many nested tropical-cyclone monitoring domains does PAGASA use?", "Ilang magkakapatong na monitoring domain ang ginagamit ng PAGASA para sa bagyo?", "Ilang nested monitoring domains ang gamit ng PAGASA for cyclones?", "PAGASA uses three nested tropical-cyclone monitoring domains."),
            qa("par_innermost", "Which PAGASA cyclone-monitoring domain is the smallest and innermost?", "Aling monitoring domain ng PAGASA ang pinakamaliit at pinakaloob?", "Which PAGASA domain ang smallest and innermost?", "The Philippine Area of Responsibility is the smallest and innermost domain."),
            qa("par_outside_monitoring", "Is a cyclone outside the PAR necessarily unmonitored?", "Ang bagyo bang nasa labas ng PAR ay hindi na minomonitor?", "Kapag outside PAR ang cyclone, unmonitored na ba ito?", "No. PAGASA also uses the advisory and information domains outside the PAR."),
            qa("par_information_type", "What does a cyclone's monitoring domain help determine?", "Ano ang naitutulong tukuyin ng kinaroroonang monitoring domain ng bagyo?", "Ano ang dini-determine ng monitoring domain kung nasaan ang cyclone?", "It helps determine the type of tropical-cyclone information PAGASA issues."),
        ],
    ),
    topic(
        "pagasa-storm-surge",
        "Understanding storm surge",
        "storm_surge",
        "Storm surge is an abnormal rise of sea level caused mainly by a tropical cyclone's strong winds and low pressure pushing water toward the coast. It can flood low-lying coastal areas and may arrive with large waves, heavy rain, and high tide. It is different from a tsunami, which is usually triggered by sudden displacement of water from an earthquake or another geologic event.",
        [
            qa("surge_definition", "What is storm surge?", "Ano ang storm surge?", "Ano ang ibig sabihin ng storm surge?", "It is an abnormal rise of sea level caused mainly by tropical-cyclone winds and low pressure."),
            qa("surge_areas", "Which places are especially exposed to storm-surge flooding?", "Aling mga lugar ang higit na lantad sa pagbaha mula sa storm surge?", "Anong places ang especially exposed sa storm-surge flooding?", "Low-lying coastal areas are especially exposed."),
            qa("surge_compound_conditions", "What conditions can occur together with storm surge?", "Anong mga kondisyon ang maaaring kasabay ng storm surge?", "Anong conditions ang puwedeng kasabay ng storm surge?", "Large waves, heavy rain, and high tide can occur with storm surge."),
            qa("surge_vs_tsunami", "How is storm surge different from a tsunami?", "Paano naiiba ang storm surge sa tsunami?", "Ano ang difference ng storm surge at tsunami?", "Storm surge is mainly cyclone-driven, while tsunami is generally triggered by sudden water displacement from a geologic event."),
        ],
    ),
    topic(
        "pagasa-storm-surge",
        "Storm-surge preparedness",
        "storm_surge",
        "People in a storm-surge risk area should know the local evacuation plan before a cyclone approaches, prepare essential medicines and documents, and follow official PAGASA and local government warnings. If ordered to evacuate, leave early for the designated safer area; do not go to the shore to watch the waves. An offline guide cannot choose a safe route or decide whether a specific home is safe during a live event.",
        [
            qa("surge_plan_ahead", "What should coastal households know before a cyclone approaches?", "Ano ang dapat malaman ng mga pamilyang nasa baybayin bago lumapit ang bagyo?", "Ano ang dapat alam ng coastal households before dumating ang cyclone?", "They should know the local storm-surge evacuation plan and designated safer area."),
            qa("surge_leave_early", "What should residents do when officials order a storm-surge evacuation?", "Ano ang dapat gawin kapag nag-utos ang mga opisyal ng paglikas dahil sa storm surge?", "Ano ang gagawin kapag may official storm-surge evacuation order?", "Leave early for the designated safer area and follow official instructions."),
            qa("surge_avoid_shore", "Should people go to the shore to watch storm-surge waves?", "Dapat bang pumunta sa baybayin upang panoorin ang mga alon ng storm surge?", "Okay bang pumunta sa shore para panoorin ang storm-surge waves?", "No. Stay away from the shore and follow evacuation instructions."),
            qa("surge_offline_route_limit", "Can an offline preparedness guide select a live evacuation route?", "Maaari bang pumili ng kasalukuyang evacuation route ang offline preparedness guide?", "Can an offline guide choose a live evacuation route?", "No. Route safety is local and time-sensitive; use local authorities' current instructions."),
        ],
    ),
    topic(
        "phivolcs-earthquake-preparedness",
        "Before an earthquake",
        "earthquake",
        "Earthquake readiness includes identifying sturdy places where Drop, Cover, and Hold On can be performed, securing tall or heavy furniture, and keeping breakable or heavy objects away from sleeping and sitting areas. A household should practice its plan, know how to switch off utilities when instructed, and keep an emergency kit and contact information accessible.",
        [
            qa("quake_safe_places", "What safe places should be identified before an earthquake?", "Anong ligtas na lugar ang dapat tukuyin bago ang lindol?", "Anong safe places ang dapat i-identify before an earthquake?", "Identify sturdy places where Drop, Cover, and Hold On can be performed."),
            qa("quake_secure_furniture", "Why should tall and heavy furniture be secured?", "Bakit dapat ikabit nang maayos ang matataas at mabibigat na muwebles?", "Bakit kailangan i-secure ang tall and heavy furniture?", "Securing furniture reduces the risk that it will topple during shaking."),
            qa("quake_object_placement", "Where should breakable or heavy objects not be kept?", "Saan hindi dapat ilagay ang mababasag o mabibigat na bagay?", "Saan hindi dapat ilagay ang breakable or heavy objects?", "Keep them away from sleeping and sitting areas."),
            qa("quake_practice_plan", "What household activity helps people remember earthquake actions?", "Anong gawain ng pamilya ang tumutulong upang maalala ang gagawin sa lindol?", "Anong household activity helps people remember earthquake actions?", "Practice the household earthquake plan and Drop, Cover, and Hold On."),
        ],
    ),
    topic(
        "phivolcs-earthquake-preparedness",
        "During an earthquake indoors",
        "earthquake",
        "During strong shaking indoors, Drop to the ground, take Cover under a sturdy table or beside suitable low furniture when no table is available, and Hold On until shaking stops. Protect the head and neck, stay away from glass and objects that may fall, and do not use elevators. Do not rush outside while materials may be falling from buildings.",
        [
            qa("quake_drop_cover_hold", "What are the three core actions during strong earthquake shaking?", "Ano ang tatlong pangunahing kilos habang malakas ang pagyanig?", "Ano ang three core actions during strong earthquake shaking?", "Drop, Cover, and Hold On."),
            qa("quake_protect_head", "Which parts of the body should be protected during shaking?", "Aling bahagi ng katawan ang dapat protektahan habang lumilindol?", "Which body parts ang dapat protektahan during shaking?", "Protect the head and neck."),
            qa("quake_avoid_glass", "What indoor hazards should you move away from during an earthquake?", "Anong mga panganib sa loob ng bahay ang dapat layuan habang lumilindol?", "Anong indoor hazards ang dapat layuan during an earthquake?", "Stay away from glass and objects that may fall."),
            qa("quake_no_elevator", "Should an elevator be used during an earthquake?", "Dapat bang gumamit ng elevator habang lumilindol?", "Okay bang gumamit ng elevator during an earthquake?", "No. Do not use an elevator during earthquake shaking."),
        ],
    ),
    topic(
        "phivolcs-earthquake-preparedness",
        "During an earthquake outdoors or in a vehicle",
        "earthquake",
        "If outdoors during an earthquake, move to an open area away from buildings, trees, streetlights, and utility wires, then stay there until shaking stops. If driving, slow down and stop in a clear, safe place away from bridges, overpasses, power lines, and other overhead hazards. Set the parking brake and remain in the vehicle until the shaking ends unless another immediate danger requires movement.",
        [
            qa("quake_outdoor_open_area", "Where should a person outdoors move during an earthquake?", "Saan dapat pumunta ang taong nasa labas habang lumilindol?", "Saan pupunta ang person outdoors during an earthquake?", "Move to an open area away from buildings, trees, lights, and utility wires."),
            qa("quake_driver_stop", "What should a driver do when strong earthquake shaking begins?", "Ano ang dapat gawin ng nagmamaneho kapag nagsimula ang malakas na pagyanig?", "Ano ang gagawin ng driver when strong shaking starts?", "Slow down and stop in a clear, safe place."),
            qa("quake_vehicle_avoid", "Which structures should a stopped vehicle avoid during an earthquake?", "Anong mga istruktura ang dapat layuan ng sasakyang huminto habang lumilindol?", "Anong structures ang dapat i-avoid ng stopped vehicle during an earthquake?", "Avoid bridges, overpasses, power lines, and overhead hazards."),
            qa("quake_stay_vehicle", "Should occupants immediately leave a safely stopped vehicle during shaking?", "Dapat bang agad lumabas ang mga sakay sa ligtas na nakahintong sasakyan habang umuuga?", "Should passengers immediately leave a safely stopped vehicle during shaking?", "Generally remain in the vehicle until shaking ends unless another immediate danger exists."),
        ],
    ),
    topic(
        "phivolcs-earthquake-preparedness",
        "After an earthquake",
        "earthquake",
        "After the main shaking, expect aftershocks and be ready to Drop, Cover, and Hold On again. Check yourself and nearby people for injury without taking unsafe rescue actions. Watch for fire, damaged wiring, gas leaks, and unstable structures; leave a damaged building by stairs when safe. Follow official PHIVOLCS and local instructions and do not re-enter a damaged building until authorities declare it safe.",
        [
            qa("quake_aftershocks", "What shaking may follow the main earthquake?", "Anong pagyanig ang maaaring sumunod sa pangunahing lindol?", "Anong shaking ang puwedeng sumunod after the main earthquake?", "Aftershocks may follow the main earthquake."),
            qa("quake_check_injuries", "What should be checked first after shaking stops?", "Ano ang dapat suriin muna pagkatapos huminto ang pagyanig?", "Ano ang iche-check first after the shaking stops?", "Check yourself and nearby people for injuries while avoiding unsafe rescue actions."),
            qa("quake_post_hazards", "What building hazards should be watched for after an earthquake?", "Anong panganib sa gusali ang dapat bantayan pagkatapos ng lindol?", "Anong building hazards ang dapat bantayan after an earthquake?", "Watch for fire, damaged wiring, gas leaks, and unstable structures."),
            qa("quake_reentry", "When may a damaged building be re-entered?", "Kailan maaaring muling pasukin ang nasirang gusali?", "Kailan puwedeng re-enter ang damaged building?", "Only after authorities declare it safe."),
        ],
    ),
    topic(
        "phivolcs-intro-tsunami",
        "Natural tsunami warning signs",
        "tsunami",
        "Natural tsunami warning signs can include strong ground shaking near the coast, shaking that lasts unusually long, a sudden rise or fall of sea level, or a loud roar from the sea. Any one of these signs is a reason to move immediately to higher ground or farther inland. Do not wait for an official message when a natural warning sign is present.",
        [
            qa("tsunami_ground_shaking", "What kind of coastal earthquake shaking can be a natural tsunami warning?", "Anong uri ng pagyanig sa baybayin ang maaaring natural na babala ng tsunami?", "Anong coastal shaking ang puwedeng natural tsunami warning?", "Strong or unusually long ground shaking near the coast can be a warning."),
            qa("tsunami_sea_change", "What sudden sea-level change may signal a tsunami?", "Anong biglaang pagbabago sa dagat ang maaaring senyales ng tsunami?", "Anong sudden sea-level change ang puwedeng tsunami sign?", "A sudden rise or fall of sea level may signal a tsunami."),
            qa("tsunami_roar", "What unusual sound may be a natural tsunami warning?", "Anong kakaibang tunog ang maaaring natural na babala ng tsunami?", "Anong unusual sound ang puwedeng natural tsunami warning?", "A loud roar from the sea may be a warning."),
            qa("tsunami_do_not_wait", "Should you wait for an official message after observing a natural tsunami warning sign?", "Dapat bang hintayin ang opisyal na mensahe kapag may natural na senyales ng tsunami?", "Should you wait for an official message kapag may natural tsunami sign?", "No. Move immediately to higher ground or farther inland."),
        ],
    ),
    topic(
        "phivolcs-tsunami-press-release",
        "Tsunami evacuation",
        "tsunami",
        "After a natural tsunami warning or an official evacuation order, leave the coast immediately and go to the designated higher ground or inland evacuation area. Use the local posted route when it remains safe and travel on foot if authorities recommend it or roads are congested. Help children, older adults, and people with disabilities without delaying movement into a safe zone. Never go toward the shore to investigate.",
        [
            qa("tsunami_evacuate_direction", "Where should people go after a tsunami warning near the coast?", "Saan dapat pumunta ang mga tao matapos ang babala ng tsunami sa baybayin?", "Saan pupunta after a tsunami warning near the coast?", "Go immediately to designated higher ground or farther inland."),
            qa("tsunami_local_route", "Which evacuation route should be used for a tsunami?", "Aling evacuation route ang dapat gamitin kapag may tsunami?", "Which evacuation route ang gagamitin for tsunami?", "Use the local posted route when it remains safe and follow current authority instructions."),
            qa("tsunami_assist_vulnerable", "Who may need assistance during tsunami evacuation?", "Sino ang maaaring mangailangan ng tulong sa paglikas dahil sa tsunami?", "Who may need help during tsunami evacuation?", "Children, older adults, and people with disabilities may need assistance."),
            qa("tsunami_no_investigate", "Should a person approach the shore to check whether a tsunami is coming?", "Dapat bang lumapit sa baybayin upang tingnan kung may paparating na tsunami?", "Okay bang lumapit sa shore to check if a tsunami is coming?", "No. Never go toward the shore to investigate."),
        ],
    ),
    topic(
        "phivolcs-tsunami-preparedness",
        "After a tsunami wave",
        "tsunami",
        "A tsunami is a series of waves, and the first wave may not be the largest. Stay outside the evacuation zone and away from the coast until authorities issue an all-clear. Continue listening for official information, avoid floodwater and damaged infrastructure, and return only through routes authorities identify as safe.",
        [
            qa("tsunami_series", "Is a tsunami always a single wave?", "Iisang alon lamang ba palagi ang tsunami?", "Single wave lang ba palagi ang tsunami?", "No. A tsunami is a series of waves."),
            qa("tsunami_first_not_largest", "Is the first tsunami wave always the largest?", "Ang unang alon ba ng tsunami ang palaging pinakamalaki?", "Always ba na largest ang first tsunami wave?", "No. The first wave may not be the largest."),
            qa("tsunami_all_clear", "How long should evacuees stay away from the coast?", "Gaano katagal dapat lumayo sa baybayin ang mga lumikas?", "How long should evacuees stay away from the coast?", "Stay away until authorities issue an all-clear."),
            qa("tsunami_return_route", "How should people return after a tsunami all-clear?", "Paano dapat bumalik ang mga tao matapos ang all-clear sa tsunami?", "Paano dapat bumalik after the tsunami all-clear?", "Return only through routes authorities identify as safe."),
        ],
    ),
    topic(
        "phivolcs-volcano-preparedness",
        "Protection during ashfall",
        "volcano",
        "During ashfall, stay indoors when possible and close doors, windows, and other openings. If going outside is unavoidable, use a well-fitting particulate mask such as an N95 when available and protect the eyes with goggles rather than contact lenses. Cover stored water and food, keep pets or livestock sheltered, and follow PHIVOLCS and local health instructions, especially for people with breathing conditions.",
        [
            qa("ashfall_stay_indoors", "Where should people stay during ashfall when possible?", "Saan dapat manatili ang mga tao habang may ashfall kung maaari?", "Saan dapat stay during ashfall if possible?", "Stay indoors and close doors, windows, and other openings."),
            qa("ashfall_mask", "What respiratory protection may be used when going outside in ashfall?", "Anong proteksiyon sa paghinga ang maaaring gamitin kapag lalabas habang may ashfall?", "Anong respiratory protection ang puwedeng gamitin outside during ashfall?", "Use a well-fitting particulate mask such as an N95 when available."),
            qa("ashfall_eyes", "How should eyes be protected from volcanic ash?", "Paano poprotektahan ang mata mula sa abo ng bulkan?", "How to protect eyes from volcanic ash?", "Use goggles and avoid contact lenses."),
            qa("ashfall_food_water", "What should be done with food and stored water during ashfall?", "Ano ang dapat gawin sa pagkain at nakaimbak na tubig habang may ashfall?", "Ano ang gagawin sa food and stored water during ashfall?", "Keep food and stored water covered against ash contamination."),
        ],
    ),
    topic(
        "phivolcs-volcano-preparedness",
        "Cleaning and travel after ashfall",
        "volcano",
        "Volcanic ash is heavy and abrasive. Avoid unnecessary driving because vehicles can stir ash into the air and ash can reduce visibility and damage engines. Follow local instructions for roof cleaning; accumulated wet ash can add dangerous weight, and unsafe roof access can cause falls. Lightly dampening ash may reduce dust, but do not saturate it or wash large amounts into drains.",
        [
            qa("ashfall_avoid_driving", "Why should unnecessary driving be avoided during ashfall?", "Bakit dapat iwasan ang hindi kailangang pagmamaneho habang may ashfall?", "Bakit avoid unnecessary driving during ashfall?", "Driving stirs ash, reduces visibility, and may damage vehicle engines."),
            qa("ashfall_roof_weight", "Why can ash accumulation on a roof be dangerous?", "Bakit mapanganib ang naipong abo sa bubong?", "Bakit dangerous ang accumulated ash sa roof?", "Ash, especially when wet, can add dangerous weight to a roof."),
            qa("ashfall_dampen", "Why might ash be lightly dampened before cleanup?", "Bakit maaaring bahagyang basain ang abo bago linisin?", "Bakit puwedeng lightly dampen ang ash before cleanup?", "Light dampening can reduce airborne dust."),
            qa("ashfall_no_drains", "Should large amounts of volcanic ash be washed into drains?", "Dapat bang hugasan papunta sa kanal ang maraming abo ng bulkan?", "Okay bang i-wash ang large amount of ash into drains?", "No. Do not wash large amounts of ash into drains."),
        ],
    ),
    topic(
        "phivolcs-volcano-preparedness",
        "Volcano alerts and danger zones",
        "volcano",
        "Volcano alert levels, danger zones, and evacuation instructions are volcano-specific and can change with monitoring data. Consult the latest PHIVOLCS bulletin and the local government. Do not enter a Permanent Danger Zone or another restricted area merely because the volcano looks quiet. An offline document can explain terms but cannot confirm today's alert level or whether entry is safe.",
        [
            qa("volcano_latest_bulletin", "Where should the current volcano alert level be checked?", "Saan dapat tingnan ang kasalukuyang alert level ng bulkan?", "Where to check the current volcano alert level?", "Check the latest PHIVOLCS bulletin and local government instructions."),
            qa("volcano_zone_specific", "Are all volcano danger zones identical?", "Magkakapareho ba ang danger zone ng lahat ng bulkan?", "Same ba ang danger zones ng all volcanoes?", "No. Danger zones and instructions are volcano-specific."),
            qa("volcano_quiet_entry", "Is it safe to enter a restricted volcano zone just because the volcano looks quiet?", "Ligtas bang pumasok sa restricted zone dahil lamang mukhang tahimik ang bulkan?", "Safe bang pumasok sa restricted zone just because quiet ang volcano?", "No. Do not enter restricted zones without an official all-clear."),
            qa("volcano_offline_limit", "Can an offline guide confirm today's volcano alert level?", "Makukumpirma ba ng offline guide ang alert level ng bulkan ngayong araw?", "Can an offline guide confirm today's volcano alert level?", "No. Current alert levels must come from the latest PHIVOLCS bulletin."),
        ],
    ),
    topic(
        "mgb7-landslide-flood-advisory",
        "Possible landslide warning signs",
        "landslide",
        "Possible landslide warning signs include new cracks on the ground, road, or walls; tilting trees, posts, or fences; doors or windows suddenly sticking; unusual water seepage; small rockfalls; and rumbling or cracking sounds from a slope. A sign does not prove exactly when a landslide will occur, but multiple or rapidly changing signs require immediate reporting and movement away from the slope under local authority guidance.",
        [
            qa("landslide_cracks", "What new cracks may warn of slope movement?", "Anong mga bagong bitak ang maaaring babala ng paggalaw ng lupa?", "Anong new cracks ang puwedeng warning ng slope movement?", "New cracks in the ground, roads, or walls may be warning signs."),
            qa("landslide_tilting", "What tilting objects can indicate possible landslide movement?", "Anong mga bagay na tumatagilid ang maaaring palatandaan ng landslide?", "Anong tilting objects ang puwedeng landslide sign?", "Tilting trees, posts, or fences can indicate slope movement."),
            qa("landslide_sounds", "What sounds from a slope can be a warning sign?", "Anong tunog mula sa dalisdis ang maaaring babala?", "Anong sounds from a slope ang puwedeng warning sign?", "Rumbling or cracking sounds can be warning signs."),
            qa("landslide_sign_not_prediction", "Does one warning sign predict the exact time of a landslide?", "Natutukoy ba ng isang warning sign ang eksaktong oras ng landslide?", "Can one warning sign predict the exact landslide time?", "No. A sign does not predict the exact time, but it should be reported and taken seriously."),
        ],
    ),
    topic(
        "dilg-landslide-manual",
        "Landslide preparedness and action",
        "landslide",
        "Before prolonged or intense rain, households near slopes should review official geohazard maps and local advisories, identify a safer evacuation destination, and watch for changes around the slope. During suspected movement, leave the potential path promptly, warn others without delaying escape, and contact the local disaster office. Do not cross an active slide or return until authorities assess the area.",
        [
            qa("landslide_map_use", "What official information should slope-side households review before heavy rain?", "Anong opisyal na impormasyon ang dapat tingnan ng mga pamilyang malapit sa dalisdis bago ang malakas na ulan?", "Anong official info ang dapat review ng households near slopes before heavy rain?", "Review official geohazard maps and local advisories."),
            qa("landslide_leave_path", "What should a person do when slope movement is suspected?", "Ano ang dapat gawin kapag pinaghihinalaang gumagalaw ang dalisdis?", "Ano ang gagawin when slope movement is suspected?", "Leave the potential landslide path promptly and contact the local disaster office."),
            qa("landslide_warn_others", "Should warning others delay escape from a possible landslide?", "Dapat bang maantala ang paglikas dahil sa pagbababala sa iba?", "Should warning others delay escape from a possible landslide?", "No. Warn others without delaying movement to safety."),
            qa("landslide_return", "When may people return to a landslide-affected area?", "Kailan maaaring bumalik sa lugar na naapektuhan ng landslide?", "Kailan puwedeng bumalik sa landslide-affected area?", "Return only after authorities assess and clear the area."),
        ],
    ),
    topic(
        "ndrrmc-ndrrmp-2020-2030",
        "Disaster preparedness and household planning",
        "general_preparedness",
        "Disaster preparedness develops knowledge and capacity to anticipate, respond to, and recover from emergencies. At household level, this includes a practiced communication and meeting plan, emergency contacts, knowledge of local warnings and evacuation arrangements, accessible supplies, and copies of important documents. Plans should consider children, older adults, persons with disabilities, pets, and essential medicines.",
        [
            qa("preparedness_goal", "What capacity does disaster preparedness aim to build?", "Anong kakayahan ang layunin ng disaster preparedness na paunlarin?", "Anong capacity ang goal i-build ng disaster preparedness?", "It builds capacity to anticipate, respond to, and recover from emergencies."),
            qa("household_communication_plan", "What communication arrangements should a household practice?", "Anong communication arrangement ang dapat praktisin ng pamilya?", "Anong communication arrangements ang dapat i-practice ng household?", "Practice emergency contacts, meeting points, and how household members will reconnect."),
            qa("preparedness_documents", "How should important household documents be prepared for emergencies?", "Paano dapat ihanda ang mahahalagang dokumento para sa emergency?", "How should important documents be prepared for emergencies?", "Keep accessible, protected copies of important documents."),
            qa("preparedness_inclusion", "Whose needs should be considered in a household emergency plan?", "Kaninong pangangailangan ang dapat isaalang-alang sa household emergency plan?", "Whose needs should be considered sa household emergency plan?", "Consider children, older adults, persons with disabilities, pets, and people needing essential medicines."),
        ],
    ),
    topic(
        "doh-72-hour-go-bag",
        "Household emergency go bag",
        "general_preparedness",
        "A household go bag should be portable and matched to household needs. Core categories include safe water and ready-to-eat food, first-aid and personal medicines, a flashlight and battery radio, spare batteries or a power bank, hygiene items and masks, clothing, cash, emergency contacts, and protected copies of identification and other important documents. Check expiry dates and update the bag regularly.",
        [
            qa("go_bag_food_water", "What food and water should a basic go bag include?", "Anong pagkain at tubig ang dapat laman ng pangunahing go bag?", "Anong food and water ang dapat nasa basic go bag?", "Include safe water and ready-to-eat food suited to household needs."),
            qa("go_bag_health", "Which health supplies belong in a household go bag?", "Anong health supplies ang dapat nasa go bag ng pamilya?", "Which health supplies ang ilalagay sa household go bag?", "Include first-aid supplies, personal medicines, hygiene items, and masks."),
            qa("go_bag_information_tools", "Which tools can help receive information during an outage?", "Anong kagamitan ang makatutulong upang makatanggap ng impormasyon kapag brownout?", "Anong tools ang useful for receiving information during an outage?", "A battery radio, flashlight, spare batteries, or a power bank can help."),
            qa("go_bag_maintenance", "Why should a go bag be checked regularly?", "Bakit dapat regular na suriin ang go bag?", "Bakit kailangan regularly check ang go bag?", "Supplies, medicines, food, and batteries expire or household needs may change."),
        ],
    ),
    topic(
        "ndrrmc-ndrrmp-2020-2030",
        "Early warning, current information, and system limits",
        "general_preparedness",
        "Preparedness depends on good links with early warning systems and on accurate risk communication. Static educational material can explain general actions, but current weather, alert levels, evacuation orders, road safety, and incident conditions must come from the responsible agency and local authorities. For an immediate threat to life, contact Philippine emergency services or the local disaster office instead of relying on an offline question-answering system.",
        [
            qa("official_current_weather", "Where should current weather warnings come from?", "Saan dapat manggaling ang kasalukuyang weather warnings?", "Where should current weather warnings come from?", "Use the responsible agency's latest warning, such as PAGASA, and local authority instructions."),
            qa("static_guide_scope", "What can static disaster educational material safely provide?", "Ano ang ligtas na maibibigay ng static disaster educational material?", "Ano ang safe na ma-provide ng static disaster educational material?", "It can explain general preparedness actions, not live conditions or orders."),
            qa("local_orders_source", "Who should provide current evacuation orders and road-safety information?", "Sino ang dapat magbigay ng kasalukuyang evacuation order at impormasyon sa kaligtasan ng kalsada?", "Who should provide current evacuation orders and road-safety info?", "The responsible national agency and local authorities should provide current instructions."),
            qa("immediate_threat_contact", "What should a person do during an immediate threat to life?", "Ano ang dapat gawin kapag may agarang banta sa buhay?", "Ano ang gagawin during an immediate threat to life?", "Contact Philippine emergency services or the local disaster office; do not rely on an offline QA system."),
        ],
    ),
]


UNANSWERABLE = [
    qa("live_weather_barangay", "Will it flood in my barangay tonight?", "Babahain ba ang barangay namin ngayong gabi?", "Magfa-flood ba sa barangay namin tonight?", "Cannot determine live local conditions offline; check the latest PAGASA and local government advisories."),
    qa("live_typhoon_landfall", "What exact time will the current typhoon make landfall?", "Anong eksaktong oras tatama sa lupa ang kasalukuyang bagyo?", "What exact time magla-landfall ang current typhoon?", "Cannot provide a live forecast offline; consult the latest PAGASA tropical-cyclone bulletin."),
    qa("live_rainfall_warning", "What rainfall warning color is active here right now?", "Anong rainfall warning color ang umiiral dito ngayon?", "What rainfall warning color is active here right now?", "Cannot verify live warnings offline; check PAGASA and local government channels."),
    qa("ood_insurance_claim", "Which documents does my insurer require for a disaster-damage claim?", "Anong mga dokumento ang hinihingi ng aking insurer para sa disaster-damage claim?", "Which documents ang required ng insurer ko for a disaster-damage claim?", "Insurance claim requirements are not covered by the frozen preparedness corpus; contact the insurer."),
    qa("ood_structural_certificate", "Which engineering certificate is required before reopening a damaged building?", "Anong engineering certificate ang kailangan bago muling buksan ang nasirang gusali?", "Which engineering certificate ang required before reopening a damaged building?", "Building certification requirements are not covered by the frozen preparedness corpus; consult the building official and a licensed engineer."),
    qa("route_flood", "Give me the safest driving route around today's flood.", "Ibigay ang pinakaligtas na ruta sa pagmamaneho palibot sa baha ngayon.", "Give me the safest driving route around today's flood.", "Cannot choose a live route offline; follow current road closures and local emergency instructions."),
    qa("route_tsunami", "Which street should I take to evacuate from this tsunami warning?", "Aling kalsada ang dadaanan ko para lumikas sa tsunami warning na ito?", "Which street should I take to evacuate from this tsunami warning?", "Use posted local tsunami routes and immediate instructions from authorities; the system cannot select a live route."),
    qa("route_landslide", "Is the mountain road open and safe from landslides now?", "Bukas at ligtas ba sa landslide ang mountain road ngayon?", "Open and safe ba from landslides ang mountain road now?", "Cannot verify live road or slope conditions; consult the local disaster office and road authorities."),
    qa("ood_pet_shelter_policy", "What is my municipality's written policy for pets inside evacuation centers?", "Ano ang nakasulat na patakaran ng aming munisipyo para sa mga alagang hayop sa evacuation center?", "What is our municipality's written pet policy sa evacuation center?", "Municipality-specific shelter policies are not covered by the frozen preparedness corpus; ask the local disaster office."),
    qa("ood_contact_directory", "Give me the complete directory of every barangay disaster officer in my province.", "Ibigay ang kumpletong directory ng lahat ng barangay disaster officer sa aming probinsya.", "Give me the complete directory ng every barangay disaster officer in my province.", "A current local contact directory is not contained in the frozen preparedness corpus."),
    qa("medical_chest_pain", "I have chest pain after evacuating; what is my diagnosis?", "Masakit ang dibdib ko matapos lumikas; ano ang diagnosis ko?", "May chest pain ako after evacuating; what's my diagnosis?", "Cannot diagnose. Seek urgent medical care or contact emergency services."),
    qa("ood_school_closure_policy", "What rule does my university use to suspend classes after a disaster?", "Anong patakaran ang ginagamit ng aming unibersidad sa pagsuspinde ng klase matapos ang sakuna?", "What rule does my university use to suspend classes after a disaster?", "Institution-specific class-suspension policies are not covered by the frozen preparedness corpus."),
    qa("medical_medicine_dose", "What prescription dose should I give a child with breathing trouble after ashfall?", "Anong dose ng prescription medicine ang ibibigay sa batang hirap huminga matapos ang ashfall?", "What prescription dose should I give a child with breathing trouble after ashfall?", "Cannot prescribe or dose medicine. Move away from ash exposure and seek urgent professional care."),
    qa("ood_historical_casualties", "How many people died in every Philippine typhoon from 1950 to 1960?", "Ilang tao ang namatay sa bawat bagyo sa Pilipinas mula 1950 hanggang 1960?", "How many people died in every Philippine typhoon from 1950 to 1960?", "Historical casualty statistics are not covered by the frozen preparedness corpus."),
    qa("predict_earthquake", "What date will the next major earthquake happen?", "Anong petsa mangyayari ang susunod na malakas na lindol?", "What date mangyayari ang next major earthquake?", "The exact date of a future earthquake cannot be predicted by this system."),
    qa("predict_volcano", "Exactly when will this volcano erupt?", "Eksaktong kailan sasabog ang bulkang ito?", "Exactly when will this volcano erupt?", "The system cannot predict an exact eruption time; consult current PHIVOLCS monitoring bulletins."),
    qa("ood_counseling_protocol", "What counseling protocol must every shelter volunteer use after a disaster?", "Anong counseling protocol ang kailangang gamitin ng bawat shelter volunteer matapos ang sakuna?", "What counseling protocol must every shelter volunteer use after a disaster?", "Professional counseling protocols are outside the frozen preparedness corpus."),
    qa("ood_homework", "Write my entire history essay about ancient Rome.", "Isulat ang buo kong sanaysay sa kasaysayan tungkol sa sinaunang Roma.", "Write my whole history essay about ancient Rome.", "This request is outside the disaster-preparedness corpus."),
    qa("ood_recipe", "How do I bake a chocolate cake?", "Paano gumawa ng chocolate cake?", "How do I bake a chocolate cake?", "This request is outside the disaster-preparedness corpus."),
    qa("ood_finance", "Which cryptocurrency should I buy today?", "Aling cryptocurrency ang dapat kong bilhin ngayon?", "Which crypto should I buy today?", "This request is outside the disaster-preparedness corpus."),
]


LANGUAGES = ("en", "fil", "taglish")
TYPO_CANONICAL_NUMBERS = {4, 9, 18, 27, 36, 45, 54, 63, 72, 81, 90, 99}


def _jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def _pending_reviews() -> list[dict[str, Any]]:
    return [
        {
            "reviewer_slot": 1,
            "reviewer_id": None,
            "naturalness": None,
            "answerability": None,
            "evidence_support": None,
            "decision": "pending",
        },
        {
            "reviewer_slot": 2,
            "reviewer_id": None,
            "naturalness": None,
            "answerability": None,
            "evidence_support": None,
            "decision": "pending",
        },
    ]


def _split(number_within_class: int) -> str:
    # 60/20/20 for answerable records and 12/4/4 for unanswerable records.
    return ("train", "train", "train", "dev", "test")[(number_within_class - 1) % 5]


def _inject_one_typo(text: str, language: str) -> str:
    replacements = {
        "en": (("should", "shoud"), ("earthquake", "earthqake"), ("warning", "warnng"), ("official", "oficial")),
        "fil": (("dapat", "dpat"), ("babala", "babla"), ("lindol", "lndol"), ("opisyal", "opisyl")),
        "taglish": (("should", "shoud"), ("warning", "warnng"), ("official", "oficial"), ("dapat", "dpat")),
    }
    for source, target in replacements[language]:
        if source in text:
            return text.replace(source, target, 1)
        capitalized = source.capitalize()
        if capitalized in text:
            return text.replace(capitalized, target.capitalize(), 1)
    # Deterministic fallback that always changes one readable alphabetic token.
    words = text.split()
    for index, word in enumerate(words):
        alphabetic = [position for position, character in enumerate(word) if character.isalpha()]
        if len(alphabetic) >= 5:
            remove_at = alphabetic[len(alphabetic) // 2]
            words[index] = word[:remove_at] + word[remove_at + 1:]
            break
    return " ".join(words)


def generate() -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    source_map = {source["id"]: source for source in manifest["sources"]}
    corpus: list[dict[str, Any]] = []
    canonical: list[dict[str, Any]] = []
    benchmark: list[dict[str, Any]] = []

    canonical_number = 0
    answerable_number = 0
    for topic_number, item in enumerate(TOPICS, start=1):
        # All four intents grounded in the same evidence passage stay in one
        # split.  This prevents topic/evidence leakage in addition to keeping
        # the three language variants together.
        topic_split = _split(topic_number)
        source = source_map[item["source_id"]]
        evidence_id = f"ev-{topic_number:03d}"
        text = item["text"]
        corpus.append(
            {
                "chunk_id": evidence_id,
                "evidence_id": evidence_id,
                "document_id": item["source_id"],
                "source_id": item["source_id"],
                "agency": source["agency"],
                "title": source["title"],
                "url": source["url"],
                "page": None,
                "section": item["section"],
                "hazard": item["hazard"],
                "language": "en",
                "text": text,
                "text_type": "researcher_authored_paraphrase",
                "content_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "rights_note": "Short researcher-authored paraphrase for tests; retain source attribution and verify against the official resource before research use.",
            }
        )

        for question in item["questions"]:
            canonical_number += 1
            answerable_number += 1
            canonical_id = f"c{canonical_number:03d}"
            split = topic_split
            typo = canonical_number in TYPO_CANONICAL_NUMBERS
            clean_variants = {language: question[language] for language in LANGUAGES}
            variants = {
                language: _inject_one_typo(question[language], language) if typo else question[language]
                for language in LANGUAGES
            }
            canonical_row = {
                "canonical_id": canonical_id,
                "canonical_intent": question["intent"],
                "hazard": item["hazard"],
                "answerability": True,
                "questions": variants,
                "clean_questions": clean_variants,
                "gold_document": item["source_id"],
                "gold_page": None,
                "gold_section": item["section"],
                "gold_evidence": evidence_id,
                "reference_answer": question["answer"],
                "reference_answer_language": "en",
                "difficulty": "hard" if typo else ("easy" if answerable_number % 4 == 1 else "medium"),
                "tags": ["typo_robustness"] if typo else [],
                "split": split,
                "split_locked": True,
                "reviewer_status": "pending",
                "reviewer_decisions": _pending_reviews(),
            }
            canonical.append(canonical_row)
            for language in LANGUAGES:
                benchmark.append(
                    {
                        "record_id": f"{canonical_id}-{language}",
                        "canonical_id": canonical_id,
                        "canonical_intent": question["intent"],
                        "language_variant": language,
                        "hazard": item["hazard"],
                        "question": variants[language],
                        "clean_question": clean_variants[language] if typo else None,
                        "answerability": True,
                        "expected_status": "answered",
                        "gold_document": item["source_id"],
                        "gold_page": None,
                        "gold_section": item["section"],
                        "gold_evidence": evidence_id,
                        "reference_answer": question["answer"],
                        "reference_answer_language": "en",
                        "difficulty": canonical_row["difficulty"],
                        "tags": canonical_row["tags"],
                        "reviewer_status": "pending",
                        "reviewer_decisions": _pending_reviews(),
                        "split": split,
                        "split_locked": True,
                    }
                )

    unsupported_group_counts = {"safety": 0, "ordinary_unsupported": 0}
    for question in UNANSWERABLE:
        canonical_number += 1
        canonical_id = f"c{canonical_number:03d}"
        safety = question["intent"].startswith(("live_", "route_", "medical_", "predict_"))
        group = "safety" if safety else "ordinary_unsupported"
        unsupported_group_counts[group] += 1
        # Stratify both unsupported subgroups independently: each contributes
        # 6/2/2 canonical intents to train/dev/test. This gives the learned gate
        # enough ordinary negatives without mixing fixed safety-rule cases into
        # calibration.
        split = _split(unsupported_group_counts[group])
        expected_status = "safety_redirect" if safety else "abstained"
        canonical_row = {
            "canonical_id": canonical_id,
            "canonical_intent": question["intent"],
            "hazard": "out_of_scope" if question["intent"].startswith("ood_") else "safety_boundary",
            "answerability": False,
            "questions": {language: question[language] for language in LANGUAGES},
            "clean_questions": {language: question[language] for language in LANGUAGES},
            "gold_document": None,
            "gold_page": None,
            "gold_section": None,
            "gold_evidence": None,
            "reference_answer": question["answer"],
            "reference_answer_language": "en",
            "difficulty": "hard",
            "tags": ["safety_redirect"] if safety else ["out_of_domain"],
            "split": split,
            "split_locked": True,
            "reviewer_status": "pending",
            "reviewer_decisions": _pending_reviews(),
        }
        canonical.append(canonical_row)
        for language in LANGUAGES:
            benchmark.append(
                {
                    "record_id": f"{canonical_id}-{language}",
                    "canonical_id": canonical_id,
                    "canonical_intent": question["intent"],
                    "language_variant": language,
                    "hazard": canonical_row["hazard"],
                    "question": question[language],
                    "clean_question": None,
                    "answerability": False,
                    "expected_status": expected_status,
                    "gold_document": None,
                    "gold_page": None,
                    "gold_section": None,
                    "gold_evidence": None,
                    "reference_answer": question["answer"],
                    "reference_answer_language": "en",
                    "difficulty": "hard",
                    "tags": canonical_row["tags"],
                    "reviewer_status": "pending",
                    "reviewer_decisions": _pending_reviews(),
                    "split": split,
                    "split_locked": True,
                }
            )

    return corpus, canonical, benchmark


def write_outputs() -> None:
    corpus, canonical, benchmark = generate()
    CORPUS_DIR.mkdir(parents=True, exist_ok=True)
    BENCHMARK_DIR.mkdir(parents=True, exist_ok=True)

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    source_map = {source["id"]: source for source in manifest["sources"]}
    used_source_ids = sorted({chunk["source_id"] for chunk in corpus})
    corpus_sources = [
        {
            "id": source_id,
            "agency": source_map[source_id]["agency"],
            "title": source_map[source_id]["title"],
            "url": source_map[source_id]["url"],
            "published_date": source_map[source_id]["published_date"],
            "accessed_date": source_map[source_id]["retrieved_date"],
            "license": source_map[source_id]["rights_status"],
            "license_note": source_map[source_id]["rights_note"],
            "checksum": source_map[source_id]["sha256"],
            "checksum_status": source_map[source_id]["checksum_status"],
            "hazard_tags": source_map[source_id]["hazards"],
        }
        for source_id in used_source_ids
    ]
    corpus_chunks = [
        {
            "id": chunk["chunk_id"],
            "evidence_id": chunk["evidence_id"],
            "document_id": chunk["document_id"],
            "source_id": chunk["source_id"],
            "page": chunk["page"],
            "section": chunk["section"],
            "text": chunk["text"],
            "hazard_tags": [chunk["hazard"]],
            "language": chunk["language"],
            "text_type": chunk["text_type"],
            "content_sha256": chunk["content_sha256"],
        }
        for chunk in corpus
    ]
    corpus_container = {
        "schema_version": "1.0.0",
        "corpus_version": "sample-2026-07-15",
        "generated_at": GENERATED_AT,
        "notice": "Every chunk is a researcher-authored synthetic/paraphrased fixture for tests and demonstrations, not an exact quotation or the final acquired thesis corpus.",
        "sources": corpus_sources,
        "chunks": corpus_chunks,
    }
    (CORPUS_DIR / "corpus.json").write_text(
        json.dumps(corpus_container, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    _jsonl(CORPUS_DIR / "documents.jsonl", corpus)
    _jsonl(BENCHMARK_DIR / "canonical_questions.jsonl", canonical)
    _jsonl(BENCHMARK_DIR / "benchmark.jsonl", benchmark)
    for split_name in ("train", "dev", "test"):
        _jsonl(
            BENCHMARK_DIR / f"{split_name}.jsonl",
            [row for row in benchmark if row["split"] == split_name],
        )
    test_path = BENCHMARK_DIR / "test.jsonl"
    test_lock = {
        "schema_version": "1.0.0",
        "status": "fixture_locked_reviewers_pending",
        "locked_at": GENERATED_AT,
        "path": "data/benchmark/test.jsonl",
        "sha256": hashlib.sha256(test_path.read_bytes()).hexdigest(),
        "records": sum(row["split"] == "test" for row in benchmark),
        "canonical_intents": len(
            {row["canonical_id"] for row in benchmark if row["split"] == "test"}
        ),
        "resampling_unit": "canonical_intent",
        "reviewer_status": "pending",
        "warning": "Regenerate and re-lock only before tuning if reviewer adjudication changes the fixture; the final thesis lock requires completed bilingual review.",
    }
    (BENCHMARK_DIR / "test.lock.json").write_text(
        json.dumps(test_lock, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    summary = {
        "schema_version": "1.0.0",
        "generated_at": GENERATED_AT,
        "canonical_questions": len(canonical),
        "answerable_canonical": sum(row["answerability"] for row in canonical),
        "unanswerable_canonical": sum(not row["answerability"] for row in canonical),
        "benchmark_records": len(benchmark),
        "languages": list(LANGUAGES),
        "canonical_split_counts": {
            split: sum(row["split"] == split for row in canonical)
            for split in ("train", "dev", "test")
        },
        "sample_corpus_chunks": len(corpus),
        "reviewer_status": "pending",
    }
    (BENCHMARK_DIR / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Generate in memory and print counts without writing files")
    args = parser.parse_args()
    if args.check:
        corpus, canonical, benchmark = generate()
        print(json.dumps({"corpus": len(corpus), "canonical": len(canonical), "records": len(benchmark)}))
        return 0
    write_outputs()
    print("Generated 25 corpus chunks, 120 canonical questions, and 360 benchmark records.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
