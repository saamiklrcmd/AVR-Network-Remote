"""Tables for the bigger Denon / Marantz models (more channels, height speakers, zones, amp assign).

All numbers come from the receiver's own setup web pages (SpeakersSettings.js, GeneralSettings.js),
which are the same for every model of a generation. A receiver only sends the entries it has,
so the app shows a row only when the receiver reports it.
"""
from __future__ import annotations

# ------------------------------------------------------------------ speakers
# Speakers > Levels: <Speaker index="n">
LEVEL_NAMES = {
    0: "Front L", 1: "Center", 2: "Front R", 3: "Front Wide R", 4: "Surround R",
    5: "Surround Back R", 6: "Surround Back", 7: "Surround Back L", 8: "Surround L",
    9: "Front Wide L", 10: "Front Height R", 11: "Front Dolby R", 12: "Top Front R",
    13: "Top Middle R", 14: "Surround Dolby R", 15: "Top Rear R", 16: "Surround Height R",
    17: "Rear Height R", 18: "Back Dolby R", 19: "Back Dolby L", 20: "Rear Height L",
    21: "Surround Height L", 22: "Top Rear L", 23: "Surround Dolby L", 24: "Top Middle L",
    25: "Top Front L", 26: "Front Dolby L", 27: "Front Height L", 28: "Center Height",
    29: "Top Surround", 30: "Subwoofer 1", 31: "Subwoofer 2", 32: "Subwoofer 1+2",
    33: "Subwoofer 3", 34: "Subwoofer 4", 35: "All Subwoofers",
}
LEVEL_SUBWOOFERS = {30: 1, 31: 2, 33: 3, 34: 4}
LEVEL_RELATIVE = {32, 35}      # +/- buttons that move several subwoofers at once
# Display order of the levels page: around the room, then the subwoofers
LEVEL_ORDER = [0, 1, 2, 3, 9, 8, 4, 7, 5, 6, 27, 10, 28, 26, 11, 25, 12, 24, 13, 23, 14, 22, 15,
               21, 16, 20, 17, 19, 18, 29, 30, 31, 33, 34]

# Speakers > Distances: <Speaker index="n">
DISTANCE_NAMES = {
    0: "Front L", 1: "Front R", 2: "Center", 3: "Subwoofer 1", 4: "Subwoofer 2",
    5: "Subwoofer 3", 6: "Subwoofer 4", 7: "Surround L", 8: "Surround R", 9: "Surround Back L",
    10: "Surround Back R", 11: "Surround Back", 12: "Front Wide L", 13: "Front Wide R",
    14: "Front Height L", 15: "Front Height R", 16: "Front Dolby L", 17: "Front Dolby R",
    18: "Top Front L", 19: "Top Front R", 20: "Top Middle L", 21: "Top Middle R",
    22: "Surround Dolby L", 23: "Surround Dolby R", 24: "Top Rear L", 25: "Top Rear R",
    26: "Surround Height L", 27: "Surround Height R", 28: "Rear Height L", 29: "Rear Height R",
    30: "Back Dolby L", 31: "Back Dolby R", 32: "Center Height", 33: "Top Surround",
}
DISTANCE_SUBWOOFERS = {3: 1, 4: 2, 5: 3, 6: 4}

# Speakers > Crossovers (individual): <Speaker index="n">
CROSSOVER_NAMES = {
    0: "Front", 1: "Center", 2: "Surround", 3: "Surround Back", 4: "Front Wide",
    5: "Front Height", 6: "Front Dolby", 7: "Top Front", 8: "Top Middle", 9: "Surround Dolby",
    10: "Top Rear", 11: "Surround Height", 12: "Rear Height", 13: "Back Dolby",
    14: "Center Height", 15: "Top Surround",
}

# Speakers > Speaker config: <Speaker index="n"><Value/><List/>...
CONFIG_KINDS = {
    0: "Front", 1: "Center", 2: "Subwoofer", 3: "Surround", 4: "Surround Back",
    5: "Surround Back speakers", 6: "Front Wide", 7: "Front Height", 8: "Front Dolby",
    9: "Top Front", 10: "Top Middle", 11: "Surround Dolby", 12: "Top Rear",
    13: "Surround Height", 14: "Rear Height", 15: "Back Dolby", 16: "Center Height",
    17: "Top Surround",
}
CONFIG_VALUES = {"1": "None", "2": "Small", "3": "Large", "4": "Yes", "5": "No",
                 "6": "1", "7": "2", "8": "3", "9": "4"}
CONFIG_ORDER = ["1", "5", "4", "2", "3", "6", "7", "8", "9"]     # None/No first

# ------------------------------------------------------------------ amp assign
# Speakers > Amp assign > Assign mode, by <AmpType> (raw value -> label)
ASSIGN_MODES: dict[str, list[tuple[str, str]]] = {
    "4": [("1", "Surround Back"), ("2", "ZONE2"), ("5", "Front Height"), ("8", "Top Front"),
          ("9", "Top Middle"), ("10", "Front Dolby"), ("11", "Surround Dolby")],
    "5": [("12", "11.1ch"), ("1", "9.1ch"), ("2", "7.1ch + ZONE2"), ("7", "7.1ch (Bi-Amp)"),
          ("14", "5.1ch (Bi-Amp) + ZONE2"), ("6", "7.1ch + Front B"), ("17", "Pre Amplifier")],
    "6": [("12", "11.1ch"), ("1", "9.1ch"), ("2", "7.1ch + ZONE2"), ("3", "7.1ch + ZONE3"),
          ("13", "5.1ch + ZONE2/3"), ("4", "7.1ch + ZONE2/3-MONO"), ("7", "7.1ch (Bi-Amp)"),
          ("14", "5.1ch (Bi-Amp) + ZONE2"), ("6", "7.1ch + Front B"), ("17", "Pre Amplifier")],
    "7": [("12", "11.1ch"), ("2", "9.1ch + ZONE2"), ("3", "9.1ch + ZONE3"),
          ("13", "7.1ch + ZONE2/3"), ("4", "9.1ch + ZONE2/3-MONO"), ("7", "9.1ch (Bi-Amp)"),
          ("14", "7.1ch (Bi-Amp) + ZONE2"), ("6", "9.1ch + Front B"), ("15", "5.1ch Full Bi-Amp")],
    "8": [("12", "11.1ch"), ("7", "9.1ch (Bi-Amp)"), ("6", "9.1ch + Front B")],
    "9": [("12", "13.1ch"), ("2", "11.1ch + ZONE2"), ("3", "11.1ch + ZONE3"),
          ("13", "9.1ch + ZONE2/3"), ("4", "11.1ch + ZONE2/3-MONO"), ("7", "11.1ch (Bi-Amp)"),
          ("14", "9.1ch (Bi-Amp) + ZONE2"), ("6", "11.1ch + Front B"),
          ("15", "5.1ch Full Bi-Amp"), ("17", "Pre Amplifier"), ("16", "Custom")],
    "10": [("12", "13.1ch"), ("7", "11.1ch (Bi-Amp)"), ("6", "11.1ch + Front B")],
    "11": [("18", "13.1ch"), ("1", "11.1ch"), ("2", "9.1ch + ZONE2"), ("3", "9.1ch + ZONE3"),
           ("13", "7.1ch + ZONE2/3"), ("4", "9.1ch + ZONE2/3-MONO"), ("7", "9.1ch (Bi-Amp)"),
           ("14", "7.1ch (Bi-Amp) + ZONE2"), ("6", "9.1ch + Front B"),
           ("15", "5.1ch Full Bi-Amp"), ("17", "Pre Amplifier")],
    "12": [("18", "15.1ch"), ("2", "13.1ch + ZONE2"), ("3", "13.1ch + ZONE3"),
           ("13", "11.1ch + ZONE2/3"), ("4", "13.1ch + ZONE2/3-MONO"), ("7", "13.1ch (Bi-Amp)"),
           ("14", "11.1ch (Bi-Amp) + ZONE2"), ("6", "13.1ch + Front B"),
           ("15", "7.1ch Full Bi-Amp"), ("16", "Custom"), ("17", "Pre Amplifier")],
    "13": [("18", "15.1ch"), ("7", "13.1ch (Bi-Amp)"), ("6", "13.1ch + Front B"), ("16", "Custom")],
    "14": [("18", "11.1ch"), ("1", "9.1ch"), ("2", "7.1ch + ZONE2"), ("7", "7.1ch (Bi-Amp)"),
           ("14", "5.1ch (Bi-Amp) + ZONE2"), ("6", "7.1ch + Front B"), ("17", "Pre Amplifier")],
    "15": [("18", "11.1ch"), ("1", "9.1ch"), ("2", "7.1ch + ZONE2"), ("3", "7.1ch + ZONE3"),
           ("13", "5.1ch + ZONE2/3"), ("4", "7.1ch + ZONE2/3-MONO"), ("7", "7.1ch (Bi-Amp)"),
           ("14", "5.1ch (Bi-Amp) + ZONE2"), ("6", "7.1ch + Front B"), ("17", "Pre Amplifier")],
}
# Amp types 5, 6 and 8 use "18" instead of "12" for 11.1ch when <AssignMode mode="1">
ASSIGN_MAXAUDIO_TYPES = {"5", "6", "8"}
ASSIGN_DEFAULT = [("1", "Surround Back"), ("2", "ZONE2"), ("7", "Bi-Amp"), ("6", "Front B"),
                  ("5", "Front Height"), ("8", "Top Front"), ("9", "Top Middle"),
                  ("10", "Front Dolby"), ("11", "Surround Dolby")]
AMP_TYPE_NAMES = {"1": "2 ch", "2": "5 ch", "3": "7 ch", "4": "7 ch", "5": "9 ch", "6": "9 ch",
                  "7": "11 ch", "8": "11 ch pre", "9": "13 ch", "10": "13 ch pre", "11": "11 ch",
                  "12": "15 ch", "13": "15 ch pre", "14": "9 ch", "15": "9 ch"}

FLOOR_LAYOUT = {"1": "5ch", "2": "5ch + Surround Back", "3": "5ch + Front Wide",
                "4": "5ch + Surround Back + Front Wide"}
SPEAKER_FOR = {"1": "Height 1", "2": "Height 2", "3": "Height 3", "4": "Surround Back"}
HEIGHT_LAYOUT = {
    "1": "None", "2": "Front Height", "3": "Top Front", "4": "Top Middle", "5": "Top Rear",
    "6": "Rear Height", "7": "Front Height + Top Middle", "8": "Front Height + Top Rear",
    "9": "Front Height + Rear Height", "10": "Front Height + Surround Height",
    "11": "Top Front + Top Rear", "12": "Top Front + Rear Height", "13": "Top Middle + Rear Height",
    "14": "Front Height + Surround Height + Top Surround",
    "15": "Front Height + Rear Height + Top Surround", "16": "Front Dolby", "17": "Surround Dolby",
    "18": "Back Dolby", "19": "Front Dolby + Top Rear", "20": "Front Dolby + Rear Height",
    "21": "Front Height + Surround Dolby", "22": "Top Front + Surround Dolby",
    "23": "Front Height + Back Dolby", "24": "Top Front + Back Dolby",
    "25": "Front Dolby + Surround Dolby", "26": "Front Dolby + Back Dolby",
}
HEIGHT_SPEAKER = {
    "1": "Height: none / Dolby: none", "2": "Height: none / Dolby: 2ch",
    "3": "Height: none / Dolby: 4ch", "4": "Height: none / Dolby: 6ch",
    "5": "Height: 2ch / Dolby: none", "6": "Height: 2ch / Dolby: 2ch",
    "7": "Height: 2ch / Dolby: 4ch", "8": "Height: 4ch / Dolby: none",
    "9": "Height: 4ch / Dolby: 2ch", "10": "Height: 5ch / Dolby: none",
    "11": "Height: 5ch / Dolby: 2ch", "12": "Height: 6ch / Dolby: none",
    "13": "Height: 6ch / Dolby: 2ch", "14": "Height: 7ch / Dolby: none",
    "15": "Height: 8ch / Dolby: none",
}
THREE_TIER_LAYOUT = {
    "1": "None", "2": "Front Dolby", "3": "Surround Dolby", "4": "Back Dolby",
    "5": "Front Dolby | Surround Dolby", "6": "Front Dolby | Back Dolby",
    "7": "Front Dolby | Surround Dolby | Back Dolby", "8": "Front Height", "9": "Top Front",
    "10": "Top Middle", "11": "Top Rear", "12": "Rear Height",
    "13": "Front Height | Surround Dolby", "14": "Front Height | Back Dolby",
    "15": "Top Front | Surround Dolby", "16": "Top Front | Back Dolby",
    "17": "Front Dolby | Top Rear", "18": "Front Dolby | Rear Height",
    "19": "Front Height | Surround Dolby | Back Dolby", "20": "Front Dolby | Top Middle | Back Dolby",
    "21": "Front Dolby | Surround Dolby | Rear Height", "22": "Front Height | Top Middle",
    "23": "Front Height | Top Rear", "24": "Front Height | Rear Height",
    "25": "Front Height | Surround Height", "26": "Top Front | Top Rear",
    "27": "Top Front | Rear Height", "28": "Top Middle | Rear Height",
    "29": "Front Height | Surround Dolby | Rear Height", "30": "Top Front | Surround Dolby | Top Rear",
    "31": "Front Height | Top Surround | Rear Height",
    "32": "Front Height | Surround Height + Top Surround",
    "33": "Front Height + Center Height | Rear Height",
    "34": "Front Height + Center Height | Surround Height",
    "35": "Front Height | Surround Dolby + Top Surround | Rear Height",
    "36": "Front Height + Center Height | Surround Dolby | Rear Height",
    "37": "Front Height | Top Middle | Rear Height", "38": "Front Height | Surround Height | Rear Height",
    "39": "Top Front | Top Middle | Top Rear",
    "40": "Front Height + Center Height | Top Surround | Rear Height",
    "41": "Front Height + Center Height | Surround Height + Top Surround",
    "42": "Front Height + Center Height | Surround Dolby + Top Surround | Rear Height",
    "43": "Front Height | Top Middle + Top Surround | Rear Height",
    "44": "Front Height + Center Height | Top Middle | Rear Height",
    "45": "Front Height + Center Height | Top Middle + Top Surround | Rear Height",
}
PREOUT = {"1": "Front", "2": "Height 2", "3": "Height 3", "4": "Surround Back L"}
TOP_SURR_OUT = {"1": "Subwoofer 2", "2": "Surround Back L"}

# (tag in <AmpAssign>, title, description, value labels)
AMP_ASSIGN_ITEMS = [
    ("SpeakerFor", "Assignable amps used for", "What the extra amplifier channels drive", SPEAKER_FOR),
    ("FloorLayout", "Floor layout", "Speakers at ear height", FLOOR_LAYOUT),
    ("HeightSpeaker", "Height speakers", "Number of height and Dolby (up-firing) speakers",
     HEIGHT_SPEAKER),
    ("HeightLayout", "Height layout", "Where the height speakers are mounted", HEIGHT_LAYOUT),
    ("ThreeTiersHeightLayout", "Height layout (3 rows)",
     "Height speakers in front | middle | rear", THREE_TIER_LAYOUT),
    ("Preout", "Pre-out", "What the extra pre-outs carry", PREOUT),
    ("TopSurrOut", "Top surround output", "Output used for the top surround channel", TOP_SURR_OUT),
]

# ------------------------------------------------------------------ channel levels (telnet CV)
# telnet code -> name, for "CV?" answers (current input / sound mode)
CV_CHANNELS = [
    ("FL", "Front left"), ("FR", "Front right"), ("C", "Center"), ("SW", "Subwoofer"),
    ("SW2", "Subwoofer 2"), ("SW3", "Subwoofer 3"), ("SW4", "Subwoofer 4"),
    ("SL", "Surround left"), ("SR", "Surround right"), ("SBL", "Surround back left"),
    ("SBR", "Surround back right"), ("SB", "Surround back"), ("FHL", "Front height left"),
    ("FHR", "Front height right"), ("FWL", "Front wide left"), ("FWR", "Front wide right"),
    ("TFL", "Top front left"), ("TFR", "Top front right"), ("TML", "Top middle left"),
    ("TMR", "Top middle right"), ("TRL", "Top rear left"), ("TRR", "Top rear right"),
    ("RHL", "Rear height left"), ("RHR", "Rear height right"), ("FDL", "Front Dolby left"),
    ("FDR", "Front Dolby right"), ("SDL", "Surround Dolby left"), ("SDR", "Surround Dolby right"),
    ("BDL", "Back Dolby left"), ("BDR", "Back Dolby right"), ("SHL", "Surround height left"),
    ("SHR", "Surround height right"), ("TS", "Top surround"), ("CH", "Center height"),
]

# ------------------------------------------------------------------ zones (Setup > General)
ZONE_SETUP_TYPES = {"Z2": 4, "Z3": 5}              # general get_config type
ZONE_AUTO_STANDBY = [("2 h", "1"), ("4 h", "2"), ("8 h", "3"), ("Off", "4")]
ZONE_VOLUME_LIMIT = [("Off", "1"), ("60 (-20 dB)", "2"), ("70 (-10 dB)", "3"), ("80 (0 dB)", "4")]
ZONE_MUTE_LEVEL = [("Full", "1"), ("-40 dB", "3"), ("-20 dB", "2")]
ZONE_CHANNEL = [("Stereo", "1"), ("Mono", "2")]
ZONE_HPF = [("On", "1"), ("Off", "2")]
ZONE_HDMI_AUDIO = [("Through", "1"), ("PCM", "2")]
ZONE_NAMES = {"1": "Main Zone", "2": "Zone 2", "3": "Zone 3"}


def option_list(element, labels: dict[str, str]) -> list[tuple[str, str]]:
    """Options of an <AmpAssign> item: <List><Value>n</Value>...</List> or all known labels."""
    lst = element.find("List") if element is not None else None
    values = [(v.text or "").strip() for v in lst.findall("Value")] if lst is not None else []
    if not values:
        values = list(labels)
    return [(labels.get(v, f"Option {v}"), v) for v in values if v]
