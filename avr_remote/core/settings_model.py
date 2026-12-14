"""Every setting the "Receiver setup" window shows: where it is read, how it is changed,
and when the receiver does not allow changing it.

Two ways to the receiver:
  * telnet commands (port 23), e.g. "PSDEH ?" to read and "PSDEH LOW" to set
  * the receiver's setup web interface (port 10443), see core/webapi.py

Value codes of the web interface come from the receiver's own setup pages
(AudioSettings.js, VideoSettings.js, ...).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from . import models as M
from .models import CV_CHANNELS
from .receiver import Receiver, decode_half, encode_half

NOT_AVAILABLE = "Not available in the current input or sound mode"
LOCKED_MODE = "Locked by the receiver in the current input or sound mode"
LOCKED_AUDYSSEY = "Locked by the receiver: it reports the Audyssey setup as not completed"
LOCKED_CALIBRATION = 'Set by the Audyssey calibration: turn on "Allow changes" at the top of Speakers to edit'
TONE_OFF = "Turn Tone control on to use this"

PAGES = [
    ("quick", "Quick settings", "EVERYDAY"),
    ("audio", "Audio", "EVERYDAY"),
    ("video", "Video", "EVERYDAY"),
    ("general", "General", "EVERYDAY"),
    ("speakers", "Speakers", "INSTALLATION"),
    ("inputs", "Inputs", "INSTALLATION"),
]


@dataclass
class Setting:
    id: str
    section: str
    title: str
    desc: str
    kind: str                                  # toggle segment combo slider text info buttons poweron
    read: Callable[[Receiver], str | None]
    write: Callable[[Receiver, str], None] | None = None
    options: list[tuple[str, str]] = field(default_factory=list)   # (label, raw)
    avail: Callable[[Receiver], str | None] | None = None          # -> reason or None
    # slider
    lo: float = 0
    hi: float = 0
    step: float = 1
    unit: str = ""
    decimals: int = 0
    to_num: Callable[[str], float | None] | None = None
    to_raw: Callable[[float], str] | None = None
    section_desc: str = ""
    refresh: list[str] = field(default_factory=list)   # telnet queries after a change
    dynamic_options: Callable[[Receiver], list[tuple[str, str]]] | None = None

    def get_options(self, r: Receiver) -> list[tuple[str, str]]:
        return self.dynamic_options(r) if self.dynamic_options else self.options

    def reason(self, r: Receiver) -> str | None:
        if self.write is None and self.kind not in ("buttons",):
            return None
        return self.avail(r) if self.avail else None


# --------------------------------------------------------------------- helpers
def tel_read(key: str):
    return lambda r: r.state.get(key)


def tel_write(fmt: str, query: str | None = None):
    def w(r: Receiver, raw: str):
        r.send(fmt.format(v=raw))
        if query:
            r.send(query)
    return w


def web_el(r: Receiver, section: str, type_: int, path: str):
    return r.web_value(section, type_, path)


def web_read(section: str, type_: int, path: str):
    def f(r: Receiver):
        el = web_el(r, section, type_, path)
        if el is None:
            return None
        return (el.text or "").strip()
    return f


def web_write(section: str, type_: int, tags: list[str], attrs: dict | None = None):
    return lambda r, raw: r.web_set(section, type_, tags, raw, attrs)


def web_display(section: str, type_: int, path: str, *, missing=NOT_AVAILABLE,
                hidden=NOT_AVAILABLE, gray=LOCKED_MODE):
    """display="3" -> can be changed, "2" -> shown but locked, "1"/none -> not available."""
    def f(r: Receiver):
        el = web_el(r, section, type_, path)
        if el is None:
            return missing
        d = el.get("display")
        if d is None or d == "3":
            return None
        if d == "2":
            return gray
        return hidden
    return f


def answered(key: str, reason=NOT_AVAILABLE):
    return lambda r: None if r.state.get(key) is not None else reason


def all_of(*checks):
    def f(r):
        for c in checks:
            x = c(r)
            if x:
                return x
        return None
    return f


def audyssey_done(r: Receiver):
    setup = web_read("audio", 9, "Setup")(r)
    return LOCKED_AUDYSSEY if setup == "2" else None


def tone_on(r: Receiver):
    return None if r.state.get("PSTONE CTRL ") == "ON" else TONE_OFF


def allow_changes(r: Receiver):
    return None if r.local.get("allow_speaker_changes") == "ON" else LOCKED_CALIBRATION


def num2(raw: str | None) -> float | None:
    if raw is None or not raw.strip().lstrip("-").isdigit():
        return None
    return float(int(raw))


def db_half(center: int = 50):
    """Denon level: '50' = 0 dB, '445' = -5.5 dB."""
    def to_num(raw):
        v = decode_half(raw)
        return None if v is None else v - center
    def to_raw(num):
        return encode_half(num + center)
    return to_num, to_raw


ON_OFF = [("On", "ON"), ("Off", "OFF")]
ON_OFF_WEB = [("On", "1"), ("Off", "2")]

SOUND_MODES = [
    ("Auto", "AUTO"), ("Stereo", "STEREO"), ("Direct", "DIRECT"), ("Pure Direct", "PURE DIRECT"),
    ("Multi Ch Stereo", "MCH STEREO"), ("Dolby Surround", "DOLBY DIGITAL"),
    ("DTS Surround", "DTS SURROUND"), ("DTS Neural:X", "NEURAL:X"), ("Virtual", "VIRTUAL"),
    ("Movie", "MOVIE"), ("Music", "MUSIC"), ("Game", "GAME"),
]


def sound_mode_label(raw: str | None) -> str:
    if not raw:
        return "-"
    nice = {
        "MCH STEREO": "Multi Ch Stereo", "STEREO": "Stereo", "DIRECT": "Direct",
        "PURE DIRECT": "Pure Direct", "AUTO": "Auto", "VIRTUAL": "Virtual",
        "NEURAL:X": "DTS Neural:X", "VIRTUAL:X": "DTS Virtual:X", "DOLBY DIGITAL": "Dolby Digital",
        "DOLBY SURROUND": "Dolby Surround", "DOLBY AUDIO-DSUR": "Dolby Surround",
        "DOLBY AUDIO-DD": "Dolby Digital", "DOLBY AUDIO-DD+": "Dolby Digital+",
        "DOLBY AUDIO-TRUEHD": "Dolby TrueHD", "DOLBY ATMOS": "Dolby Atmos",
        "DTS SURROUND": "DTS Surround", "DTS HD MSTR": "DTS-HD Master", "DTS HD": "DTS-HD Hi Res",
        "DTS96/24": "DTS 96/24", "DTS EXPRESS": "DTS Express", "MULTI CH IN": "MULTI CH IN",
        "DTS:X": "DTS:X", "MOVIE": "Movie", "MUSIC": "Music", "GAME": "Game",
    }
    return nice.get(raw, raw.title())


def ms_read(r: Receiver):
    raw = r.state.get("MS")
    if raw is None:
        return None
    for _label, code in SOUND_MODES:
        if raw == code:
            return code
    if raw.startswith("DOLBY") or raw.startswith("DSUR"):
        return "DOLBY DIGITAL"
    if raw.startswith("DTS") and "NEURAL" not in raw:
        return "DTS SURROUND"
    if "NEURAL" in raw:
        return "NEURAL:X"
    return raw


# ------------------------------------------------------------- static settings
def quick_settings() -> list[Setting]:
    bas_n, bas_r = (lambda raw: None if num2(raw) is None else num2(raw) - 50,
                    lambda n: f"{int(round(n)) + 50:02d}")
    swl_n, swl_r = db_half()
    return [
        Setting("tone", "TONE", "Tone control", "Lets you adjust bass and treble", "toggle",
                tel_read("PSTONE CTRL "), tel_write("PSTONE CTRL {v}", "PSTONE CTRL ?"), ON_OFF,
                avail=answered("PSTONE CTRL ")),
        Setting("bass", "TONE", "Bass", "Bass level", "slider", tel_read("PSBAS "),
                tel_write("PSBAS {v}", "PSBAS ?"), lo=-6, hi=6, step=1, unit="dB",
                to_num=bas_n, to_raw=bas_r, avail=tone_on),
        Setting("treble", "TONE", "Treble", "Treble level", "slider", tel_read("PSTRE "),
                tel_write("PSTRE {v}", "PSTRE ?"), lo=-6, hi=6, step=1, unit="dB",
                to_num=bas_n, to_raw=bas_r, avail=tone_on),
        Setting("drc", "VOLUME AND DYNAMICS", "Dynamic range compression",
                "Evens out loud and quiet passages", "combo", tel_read("PSDRC "),
                tel_write("PSDRC {v}", "PSDRC ?"),
                [("Auto", "AUTO"), ("Low", "LOW"), ("Medium", "MID"), ("High", "HI"), ("Off", "OFF")],
                avail=web_display("audio", 4, "DynamicCompression")),
        Setting("dyneq", "VOLUME AND DYNAMICS", "Dynamic EQ", "Keeps bass full at low volume",
                "segment", tel_read("PSDYNEQ "), tel_write("PSDYNEQ {v}", "PSDYNEQ ?"), ON_OFF,
                avail=all_of(audyssey_done, answered("PSDYNEQ "))),
        Setting("dynvol", "VOLUME AND DYNAMICS", "Dynamic Volume",
                "Evens out sudden volume jumps", "segment", tel_read("PSDYNVOL "),
                tel_write("PSDYNVOL {v}", "PSDYNVOL ?"),
                [("Off", "OFF"), ("Light", "LIT"), ("Medium", "MED"), ("Heavy", "HEV")],
                avail=all_of(audyssey_done, answered("PSDYNVOL "))),
        Setting("delay", "LIP SYNC", "Audio delay (lip sync)",
                "Delays the sound to match the picture (lip sync)", "slider",
                tel_read("PSDELAY "), tel_write("PSDELAY {v}", "PSDELAY ?"), lo=0, hi=200, step=1,
                unit="ms", to_num=num2, to_raw=lambda n: f"{int(round(n)):03d}",
                avail=answered("PSDELAY ")),
        Setting("sleep", "POWER", "Sleep timer", "Turns the receiver off after the time", "combo",
                tel_read("SLP"), tel_write("SLP{v}", "SLP?"),
                [("Off", "OFF"), ("10 min", "010"), ("20 min", "020"), ("30 min", "030"),
                 ("45 min", "045"), ("60 min", "060"), ("90 min", "090"), ("120 min", "120")]),
        Setting("eco", "POWER", "ECO mode", "Lowers power use; Auto follows the volume", "segment",
                tel_read("ECO"), tel_write("ECO{v}", "ECO?"),
                [("On", "ON"), ("Auto", "AUTO"), ("Off", "OFF")], avail=answered("ECO")),
        Setting("swl", "BASS", "Subwoofer level", "Subwoofer loudness next to the speakers",
                "slider", tel_read("PSSWL "), tel_write("PSSWL {v}", "PSSWL ?"), lo=-12, hi=12,
                step=0.5, unit="dB", decimals=1, to_num=swl_n, to_raw=swl_r,
                avail=answered("PSSWL ")),
    ]


def audio_settings(r: Receiver) -> list[Setting]:
    cv_n, cv_r = db_half()
    sp = lambda tag: web_display("audio", 4, tag)       # noqa: E731
    out = [
        Setting("swr", "SUBWOOFER", "Subwoofer output", "Turns the subwoofer on or off", "toggle",
                tel_read("PSSWR "), tel_write("PSSWR {v}", "PSSWR ?"), ON_OFF,
                avail=sp("SubwooferOutput")),
        Setting("lfe", "SUBWOOFER", "LFE level", "Level of the movie bass channel", "slider",
                tel_read("PSLFE "), tel_write("PSLFE {v}", "PSLFE ?"), lo=-10, hi=0, step=1,
                unit="dB", to_num=lambda raw: None if num2(raw) is None else -num2(raw),
                to_raw=lambda n: f"{int(round(-n)):02d}", avail=sp("LowFrequencyEffects")),
        Setting("deh", "DIALOGUE", "Dialogue enhancer", "Makes speech easier to follow", "segment",
                tel_read("PSDEH "), tel_write("PSDEH {v}", "PSDEH ?"),
                [("Off", "OFF"), ("Low", "LOW"), ("Medium", "MED"), ("High", "HIGH")],
                avail=answered("PSDEH ")),
        Setting("lom", "DYNAMICS", "Loudness management", "Dolby loudness processing", "toggle",
                tel_read("PSLOM "), tel_write("PSLOM {v}", "PSLOM ?"), ON_OFF,
                avail=sp("LoudnessManagement")),
        Setting("heq", "EQ", "Headphone EQ", "Equalizer for headphones", "toggle",
                tel_read("PSHEQ "), tel_write("PSHEQ {v}", "PSHEQ ?"), ON_OFF,
                avail=lambda r: None if web_read("audio", 10, "Headphone/Inserted")(r) == "1"
                else "Works only with headphones connected"),
        Setting("msmode", "SOUND MODE", "Sound mode",
                "How the receiver processes the sound (also in the main window)", "combo",
                ms_read, tel_write("MS{v}", "MS?"), SOUND_MODES, avail=answered("MS")),
        Setting("eff", "EFFECT", "Effect level", "Strength of the surround effect", "slider",
                tel_read("PSEFF "), tel_write("PSEFF {v}", "PSEFF ?"), lo=1, hi=15, step=1,
                unit="", to_num=num2, to_raw=lambda n: f"{int(round(n)):02d}", avail=sp("EffectLevel")),
        Setting("roomdelay", "EFFECT", "Room delay", "Simulated room size", "slider",
                tel_read("PSDEL "), tel_write("PSDEL {v}", "PSDEL ?"), lo=0, hi=300, step=10,
                unit="ms", to_num=num2, to_raw=lambda n: f"{int(round(n)):03d}", avail=sp("DelayTime")),
        Setting("pan", "MUSIC MODE", "Panorama", "Widens the front sound to the surrounds",
                "toggle", tel_read("PSPAN "), tel_write("PSPAN {v}", "PSPAN ?"), ON_OFF,
                avail=sp("Panorama")),
        Setting("dim", "MUSIC MODE", "Dimension", "Moves the sound field front or back", "slider",
                tel_read("PSDIM "), tel_write("PSDIM {v}", "PSDIM ?"), lo=0, hi=6, step=1,
                to_num=num2, to_raw=lambda n: f"{int(round(n)):02d}", avail=sp("Dimension")),
        Setting("cen", "MUSIC MODE", "Center width", "Spreads the center voice to the fronts",
                "slider", tel_read("PSCEN "), tel_write("PSCEN {v}", "PSCEN ?"), lo=0, hi=7,
                step=1, to_num=num2, to_raw=lambda n: f"{int(round(n)):02d}", avail=sp("CenterWidth")),
        Setting("cei", "MUSIC MODE", "Center image", "Center image", "slider",
                tel_read("PSCEI "), tel_write("PSCEI {v}", "PSCEI ?"), lo=0, hi=1, step=0.1,
                decimals=1, to_num=lambda raw: None if num2(raw) is None else num2(raw) / 10,
                to_raw=lambda n: f"{int(round(n * 10)):02d}", avail=sp("CenterImage")),
    ]
    for n in (2, 3, 4):           # extra subwoofers of the bigger models
        key = f"PSSWL{n} "
        if r.state.get(key) is None:
            continue
        out.insert(1, Setting(f"swl{n}", "SUBWOOFER", f"Subwoofer {n} level",
                              f"Loudness of subwoofer {n} next to the speakers", "slider",
                              tel_read(key), tel_write(f"PSSWL{n} {{v}}", f"PSSWL{n} ?"),
                              lo=-12, hi=12, step=0.5, unit="dB", decimals=1,
                              to_num=cv_n, to_raw=cv_r, avail=answered(key)))
    for code, name in CV_CHANNELS:
        key = f"CV{code} "
        if r.state.get(key) is None and code not in ("FL", "FR", "C", "SW"):
            continue
        out.append(Setting(f"cv_{code}", "CHANNEL LEVELS (CURRENT)", name, "", "slider",
                           tel_read(key), tel_write(f"CV{code} {{v}}", "CV?"), lo=-12, hi=12,
                           step=0.5, unit="dB", decimals=1, to_num=cv_n, to_raw=cv_r,
                           avail=answered(key),
                           section_desc="Level for the current source and sound mode"))
    out += [
        Setting("cinemaeq", "SURROUND PARAMETER", "Cinema EQ",
                "Softens harsh treble in movie soundtracks", "segment",
                tel_read("PSCINEMA EQ."), tel_write("PSCINEMA EQ.{v}", "PSCINEMA EQ. ?"), ON_OFF,
                avail=sp("CinemaEQ")),
        Setting("restorer", "SOUND", "Restorer", "Restores detail lost in compressed music",
                "segment", tel_read("PSRSTR "), tel_write("PSRSTR {v}", "PSRSTR ?"),
                [("Off", "OFF"), ("Low", "LOW"), ("Medium", "MED"), ("High", "HI")],
                avail=answered("PSRSTR ")),
        Setting("voldisp", "VOLUME", "Volume display", "Volume scale on the display", "segment",
                web_read("audio", 7, "Scale"), web_write("audio", 7, ["Scale"]),
                [("0 - 98", "1"), ("dB", "2")], avail=web_present("audio", 7)),
        Setting("vollimit", "VOLUME", "Volume limit", "Highest volume the receiver can be turned to",
                "combo", web_read("audio", 7, "Limit"), web_write("audio", 7, ["Limit"]),
                [("Off", "99")] + [(str(v), str(v)) for v in range(40, 81)],
                avail=web_present("audio", 7)),
        Setting("poweron", "VOLUME", "Power on volume", "Volume when the receiver is turned on",
                "poweron", web_read("audio", 7, "PowerOnLevel"),
                web_write("audio", 7, ["PowerOnLevel"]),
                [("Last", "99"), ("Mute", "0"), ("Level", "")], lo=1, hi=98, step=1,
                avail=web_present("audio", 7)),
        Setting("mutelevel", "VOLUME", "Mute level", "How much Mute lowers the sound", "segment",
                web_read("audio", 7, "MuteLevel"), web_write("audio", 7, ["MuteLevel"]),
                [("Full", "1"), ("-40 dB", "3"), ("-20 dB", "2")], avail=web_present("audio", 7)),
        Setting("multeq", "AUDYSSEY", "MultEQ", "Room correction from the Audyssey measurement",
                "segment", tel_read("PSMULTEQ:"), tel_write("PSMULTEQ:{v}", "PSMULTEQ: ?"),
                [("Reference", "AUDYSSEY"), ("L/R bypass", "BYP.LR"), ("Flat", "FLAT"), ("Off", "OFF")],
                avail=all_of(audyssey_done, answered("PSMULTEQ:"))),
        Setting("reflev", "AUDYSSEY", "Reference level offset",
                "Dynamic EQ reference for quieter content", "segment", tel_read("PSREFLEV "),
                tel_write("PSREFLEV {v}", "PSREFLEV ?"),
                [("0 dB", "0"), ("5 dB", "5"), ("10 dB", "10"), ("15 dB", "15")],
                avail=all_of(audyssey_done, answered("PSREFLEV "))),
        Setting("audysetup", "AUDYSSEY", "Audyssey setup",
                "Reported by the receiver; the measurement is run from the receiver's own menu",
                "info", lambda r: {"1": "Completed", "2": "Not completed"}.get(
                    web_read("audio", 9, "Setup")(r) or "", None)),
    ]
    return out


def web_present(section: str, type_: int):
    return lambda r: None if (section, type_) in r.web.pages else "Not read from the receiver yet"


def video_settings() -> list[Setting]:
    def hs(tag, title, desc, opts, kind="segment"):
        return Setting(f"v_{tag}", "HDMI SETUP", title, desc, kind,
                       web_read("video", 3, tag), web_write("video", 3, [tag]), opts,
                       avail=web_display("video", 3, tag))

    def pts_options(r: Receiver):
        el = web_el(r, "video", 3, "PassThroughSource/List")
        codes = {"Last": "1", "HDMI1": "2", "HDMI2": "3", "HDMI3": "4", "HDMI4": "5",
                 "HDMI5": "6", "HDMI6": "7", "HDMI7": "8", "Front": "9"}
        if el is None:
            return [("Last", "1")]
        return [("Last" if c.tag == "Last" else (c.text or c.tag), codes.get(c.tag, "1")) for c in el]

    pts = Setting("v_PassThroughSource", "HDMI SETUP", "Pass through source",
                  "Source passed to the TV while the receiver is in standby", "combo",
                  web_read("video", 3, "PassThroughSource/Source"),
                  web_write("video", 3, ["PassThroughSource"]), [],
                  avail=web_display("video", 3, "PassThroughSource"))
    pts.dynamic_options = pts_options  # type: ignore[attr-defined]

    def osd(tag, title, desc, opts):
        return Setting(f"osd_{tag}", "ON-SCREEN DISPLAY", title, desc, "segment",
                       web_read("video", 7, tag), web_write("video", 7, ["OnScreenDisplay", tag]),
                       opts, avail=web_present("video", 7))

    return [
        hs("HDMIAudioOut", "HDMI audio out", "Which device plays the sound from HDMI",
           [("AV receiver", "1"), ("TV", "2")]),
        hs("HDMIPassThrough", "HDMI pass through", "Passes HDMI to the TV while the receiver is in standby",
           ON_OFF_WEB),
        hs("RCSelect", "RC source select", "What the TV remote's source keys do",
           [("Power on + source", "1"), ("Source only", "2")], kind="combo"),
        hs("HDMIControl", "HDMI control", "Lets TV and receiver control each other (CEC)", ON_OFF_WEB),
        hs("ARC", "ARC", "TV sound back to the receiver over HDMI", ON_OFF_WEB),
        hs("TVAudioSwitching", "TV audio switching", "Switches to TV Audio when the TV sends sound",
           ON_OFF_WEB),
        hs("PowerOffControl", "Power off control", "Turns the receiver off with the TV",
           [("All", "1"), ("Video", "2"), ("Off", "3")]),
        hs("PowerSaving", "Power saving", "Less power in standby with HDMI control", ON_OFF_WEB),
        pts,
        osd("Volume", "Volume", "Where the volume bar appears on the TV",
            [("Bottom", "1"), ("Top", "2"), ("Off", "3")]),
        osd("Info", "Info", "Shows source information on the TV", ON_OFF_WEB),
        osd("NowPlaying", "Now playing", "Now-playing screen for network sources",
            [("Always on", "1"), ("Auto off", "2")]),
        Setting("tvformat", "TV FORMAT", "TV format", "TV video standard", "segment",
                web_read("video", 9, "."), web_write("video", 9, ["TVFormat"]),
                [("NTSC", "1"), ("PAL", "2")], avail=web_present("video", 9)),
    ]


def general_settings(r: Receiver) -> list[Setting]:
    def local_read(key, default):
        return lambda r: r.local.get(key, default)

    def local_write(key, fmt_map):
        def w(r: Receiver, raw: str):
            r.local[key] = raw
            r.send(fmt_map[raw])
        return w

    def eco(tag, title, desc, opts):
        return Setting(f"eco_{tag}", "ECO", title, desc, "segment",
                       web_read("general", 3, tag), web_write("general", 3, [tag]), opts,
                       avail=web_display("general", 3, tag))

    out = [
        Setting("setupmenu", "DISPLAY", "Setup menu on TV", "Shows the receiver's own setup menu on the TV",
                "toggle", tel_read("MNMEN "), tel_write("MNMEN {v}", "MNMEN?"), ON_OFF,
                avail=answered("MNMEN ")),
        Setting("setuplock", "LOCKS", "Setup lock", "Protects the receiver's setup menu from changes",
                "toggle", tel_read("SSLOC "), tel_write("SSLOC {v}", "SSLOC ?"), ON_OFF,
                avail=answered("SSLOC ")),
        Setting("rclock", "LOCKS", "Remote control lock", "Receiver ignores its infrared remote",
                "toggle", local_read("rclock", "OFF"),
                local_write("rclock", {"ON": "SYREMOTE LOCK ON", "OFF": "SYREMOTE LOCK OFF"}), ON_OFF),
        Setting("panellock", "LOCKS", "Front panel lock",
                "Receiver ignores its front buttons (and its volume knob, if chosen)", "segment",
                local_read("panellock", "OFF"),
                local_write("panellock", {"OFF": "SYPANEL LOCK OFF", "ON": "SYPANEL LOCK ON",
                                          "V": "SYPANEL+V LOCK ON"}),
                [("Off", "OFF"), ("Buttons", "ON"), ("Buttons+volume", "V")]),
        zone_auto_standby("Z2"),
        eco("PowerOnDefault", "ECO mode at power on", "ECO mode used when the receiver is turned on",
            [("Last", "1"), ("On", "2"), ("Auto", "3"), ("Off", "4")]),
        eco("OnScreenDisplay", "ECO meter on TV", "Shows the ECO meter on the TV",
            [("Always on", "1"), ("Auto", "2"), ("Off", "3")]),
        main_auto_standby(),
        Setting("dimmer", "FRONT DISPLAY", "Dimmer", "Front display brightness", "segment",
                tel_read("DIM "), tel_write("DIM {v}", "DIM ?"),
                [("Bright", "BRI"), ("Dim", "DIM"), ("Dark", "DAR"), ("Off", "OFF")],
                avail=answered("DIM ")),
        Setting("usage", "PRIVACY", "Send usage data", "Sends anonymous usage data to the maker",
                "segment", web_read("general", 14, "Send"), web_write("general", 14, ["Send"]),
                [("Yes", "1"), ("No", "2")], avail=web_display("general", 14, "Send")),
    ]
    if web_el(r, "general", 17, "Zone3") is not None:
        out.insert(out.index(next(s for s in out if s.id == "zstby_Z2")) + 1, zone_auto_standby("Z3"))
    out += zone_settings(r)
    return out


# Main zone auto standby: setup web value <-> telnet STBY value
_STBY_WEB_TO_TEL = {"1": "15M", "2": "30M", "3": "60M", "4": "OFF"}
_STBY_TEL_TO_WEB = {v: k for k, v in _STBY_WEB_TO_TEL.items()}


def main_auto_standby() -> Setting:
    """The receiver ignores telnet "STBY30M" (it answers STBY60M again), so this goes through the
    setup web interface like the receiver's own web page. Telnet only for models without it."""
    web = web_read("general", 17, "MainZone")

    def read(r: Receiver):
        v = web(r)
        if v is not None:
            return v
        tel = r.state.get("STBY")
        return _STBY_TEL_TO_WEB.get(tel) if tel is not None else None

    def write(r: Receiver, raw: str):
        if web(r) is not None:
            r.web.set_value("general", 3, M_xml(["AutoStandby", "MainZone"], raw), reload=False)
            r.web.reload_page("general", 17)
        else:
            r.send(f"STBY{_STBY_WEB_TO_TEL[raw]}")
        r.send("STBY?")

    def avail(r: Receiver):
        if web(r) is not None:
            return web_display("general", 17, "MainZone")(r)
        return answered("STBY")(r)

    return Setting("autostandby", "POWER", "Auto standby", "Turns the receiver off when it is not used",
                   "segment", read, write,
                   [("15 min", "1"), ("30 min", "2"), ("60 min", "3"), ("Off", "4")], avail=avail)


def zone_name(r: Receiver, zone: str) -> str:
    """Zone name as renamed on the receiver (Setup > General > Zone rename), else "Zone 2"."""
    idx = {"MAIN": "1", "Z2": "2", "Z3": "3"}[zone]
    el = web_el(r, "general", 6, f"Zone[@index='{idx}']/Rename")
    if el is None:
        el = web_el(r, "general", 6, f"Zone[@index='{idx}']")
    name = (el.text or "").strip() if el is not None else ""
    return name or M.ZONE_NAMES[idx]


def zone_auto_standby(zone: str) -> Setting:
    """Read from Setup > General > Auto standby; the receiver's own page writes it via the ECO page."""
    n = zone[1]
    tag = f"Zone{n}"

    def write(r: Receiver, raw: str):
        r.web.set_value("general", 3, M_xml(["AutoStandby", tag], raw), reload=False)
        r.web.reload_page("general", 17)

    def avail(r: Receiver):
        if web_el(r, "general", 17, tag) is None:
            if ("speakers", 2) in r.web.pages:
                return f"Zone {n} needs Amp assign with ZONE{n} (Speakers > Amp assign)"
            return f"This receiver has no Zone {n}"
        return web_display("general", 17, tag)(r)

    return Setting(f"zstby_{zone}", "ZONES", f"Zone {n} auto standby",
                   f"Turns Zone {n} off when it is not used", "segment",
                   web_read("general", 17, tag), write, M.ZONE_AUTO_STANDBY, avail=avail)


def M_xml(tags: list[str], value: str) -> str:
    from .webapi import xml_wrap
    return xml_wrap(tags, value)


def _signed(n: float) -> str:
    v = int(round(n))
    return f"+{v}" if v > 0 else str(v)


def zone_settings(r: Receiver) -> list[Setting]:
    """Setup > General > Zone 2 / Zone 3 setup and Zone rename, only when the receiver has them."""
    out: list[Setting] = []
    for zone, t in M.ZONE_SETUP_TYPES.items():
        if ("general", t) not in r.web.pages:
            continue
        sec = zone_name(r, zone).upper() + " SETUP"

        def row(tag, title, desc, kind, opts=None, zone=zone, t=t, sec=sec, **kw):
            s = Setting(f"zs_{zone}_{tag}", sec, title, desc, kind, web_read("general", t, tag),
                        web_write("general", t, [tag]), opts or [],
                        avail=web_display("general", t, tag), **kw)
            return s

        def level_opts(r, t=t, top=98, last_mute=False):
            rel = web_read("general", t, "Scale")(r) != "2"
            lim = {"1": 98, "2": 60, "3": 70, "4": 80}.get(web_read("general", t, "VolumeLimit")(r) or "1", 98)
            hi = min(top, lim) if last_mute else top
            return [(str(v) if rel else f"{v - 80} dB", str(v)) for v in range(1, hi + 1)]

        poweron = row("PowerOnVolume", "Power on volume", "Volume when the zone is turned on", "combo")
        poweron.dynamic_options = lambda r, f=level_opts: (  # type: ignore[attr-defined]
            [("Last", "99"), ("Mute", "0")] + f(r, last_mute=True))
        vlevel = row("VolumeLevel", "Volume level", "Variable, or a fixed level for an external amplifier",
                     "combo")
        vlevel.dynamic_options = lambda r, f=level_opts: [("Variable", "99")] + f(r)  # type: ignore
        tone = dict(lo=-10, hi=10, step=1, unit="dB", to_num=num2_signed, to_raw=_signed)
        lr = dict(lo=-12, hi=12, step=1, unit="dB", to_num=num2_signed, to_raw=_signed)
        out += [
            row("VolumeLimit", "Volume limit", "Highest volume of this zone", "combo", M.ZONE_VOLUME_LIMIT),
            poweron, vlevel,
            row("MuteLevel", "Mute level", "How much Mute lowers the sound", "segment", M.ZONE_MUTE_LEVEL),
            row("Bass", "Bass", "Bass level of this zone", "slider", **tone),
            row("Treble", "Treble", "Treble level of this zone", "slider", **tone),
            row("HighPassFilter", "High pass filter", "Cuts deep bass for small speakers", "segment",
                M.ZONE_HPF),
            row("Channel", "Channel", "Stereo or mono output", "segment", M.ZONE_CHANNEL),
            row("LchLevel", "Left level", "Level of the left channel", "slider", **lr),
            row("RchLevel", "Right level", "Level of the right channel", "slider", **lr),
        ]
        if zone == "Z2":
            out.append(row("HDMIAudio", "HDMI audio", "Through: as the source sends it; PCM: converted",
                           "segment", M.ZONE_HDMI_AUDIO))
        # rows the receiver does not list for this zone are left out
        root = r.web.pages[("general", t)]
        out = [s for s in out if not s.id.startswith(f"zs_{zone}_") or
               root.find(s.id.split("_", 2)[2]) is not None]

    zr = r.web.pages.get(("general", 6))
    for z in (zr.iter("Zone") if zr is not None else []):
        idx = z.get("index", "")
        if z.get("display") == "1":
            continue
        path = f"Zone[@index='{idx}']/Rename" if z.find("Rename") is not None else f"Zone[@index='{idx}']"
        out.append(Setting(
            f"zrename_{idx}", "ZONE NAMES", M.ZONE_NAMES.get(idx, f"Zone {idx}"), "", "text",
            lambda r, p=path: (web_el(r, "general", 6, p).text or "").strip()
            if web_el(r, "general", 6, p) is not None else None,
            web_write("general", 6, ["List", "Zone"], {"index": idx}),
            avail=web_display("general", 6, f"Zone[@index='{idx}']"),
            section_desc="Name shown for the zone (up to 10 characters)"))
    return out


def num2_signed(raw: str | None) -> float | None:
    if raw is None:
        return None
    try:
        return float(int(raw.strip().replace("+", "")))
    except ValueError:
        return None


def _sub_count(r: Receiver) -> int:
    """How many subwoofers the receiver lists (levels page)."""
    lv = web_el(r, "speakers", 5, "List")
    return sum(1 for el in (lv if lv is not None else [])
               if int(el.get("index", "-1")) in M.LEVEL_SUBWOOFERS)


def _sub_name(name: str, subs: int) -> str:
    """With one subwoofer, "Subwoofer 1" reads just "Subwoofer"."""
    return "Subwoofer" if subs <= 1 and name == "Subwoofer 1" else name


def _listed(el) -> bool:
    """display="1" means the receiver has the entry but does not use it now."""
    return el.get("display") in (None, "2", "3")


def amp_assign_settings(r: Receiver) -> list[Setting]:
    """Speakers > Amp assign (bigger models only: the S660H reports none of it)."""
    out: list[Setting] = []
    root = web_el(r, "speakers", 2, ".")
    if root is None:
        return out
    sec = "AMP ASSIGN"
    sdesc = "How the receiver's power amplifiers are used"
    amp_type = (root.findtext("AmpType") or "").strip()
    mode_el = root.find("AssignMode")
    if amp_type in M.ASSIGN_MODES and mode_el is not None and _listed(mode_el):
        opts = list(M.ASSIGN_MODES[amp_type])
        if amp_type in M.ASSIGN_MAXAUDIO_TYPES and mode_el.get("mode") == "1":
            opts = [("18" if v == "12" else v, lab) for v, lab in opts]

        def write_mode(r: Receiver, raw: str) -> None:
            r.web_set("speakers", 2, ["AmpAssign", "AssignMode"], raw)
            # the receiver changes the speaker list with the assign mode: read everything again
            from PySide6.QtCore import QTimer
            QTimer.singleShot(2000, r.web.load_all)

        out.append(Setting(
            "amp_mode", sec, "Assign mode",
            f"Use of the amplifier channels ({M.AMP_TYPE_NAMES.get(amp_type, 'receiver')} amp). "
            "Changing it changes which speakers the receiver drives",
            "combo", web_read("speakers", 2, "AssignMode"), write_mode,
            [(lab, v) for v, lab in opts],
            avail=web_display("speakers", 2, "AssignMode"), section_desc=sdesc))
    for tag, title, desc, labels in M.AMP_ASSIGN_ITEMS:
        el = root.find(tag)
        if el is None or el.get("display") not in ("2", "3"):
            continue
        out.append(Setting(
            f"amp_{tag}", sec, title, desc, "combo",
            web_read("speakers", 2, f"{tag}/Value"),
            web_write("speakers", 2, ["AmpAssign", tag]),
            dynamic_options=lambda r, tag=tag, labels=labels: M.option_list(
                web_el(r, "speakers", 2, tag), labels),
            avail=web_display("speakers", 2, tag), section_desc=sdesc))
    return out


def speaker_settings(r: Receiver) -> list[Setting]:
    out: list[Setting] = [
        Setting("allow", "AUDYSSEY CALIBRATION VALUES", "Allow changes",
                "Levels, distances, crossovers and speaker sizes below come from the Audyssey calibration",
                "toggle", lambda r: r.local.get("allow_speaker_changes", "OFF"),
                lambda r, v: r.local.__setitem__("allow_speaker_changes", v), ON_OFF),
        Setting("saved", "AUDYSSEY CALIBRATION VALUES", "Saved speaker setup",
                "Save keeps the current values on this computer", "buttons",
                lambda r: r.local.get("speaker_backup_info", "Nothing saved yet")),
    ]
    out += amp_assign_settings(r)
    out += [
        Setting("submode", "BASS", "Subwoofer mode",
                "LFE: movie bass only; LFE + Main: also bass of the main speakers", "segment",
                web_read("speakers", 7, "SubwooferMode"), web_write("speakers", 7, ["SubwooferMode"]),
                [("LFE", "1"), ("LFE + Main", "2")], avail=web_display("speakers", 7, "SubwooferMode")),
    ]
    lpf = Setting("lpf", "BASS", "LPF for LFE", "Highest frequency of the LFE (movie bass) channel",
                  "combo", web_read("speakers", 7, "LPFforLFE"), web_write("speakers", 7, ["LPFforLFE"]),
                  [], avail=web_display("speakers", 7, "LPFforLFE"))
    lpf.dynamic_options = lambda r: [(f"{i.text} Hz", i.text) for i in (  # type: ignore[attr-defined]
        web_el(r, "speakers", 7, "SelectableValue/LPFforLFE/List") or [])]
    out.append(lpf)

    subs = _sub_count(r)

    hz = lambda r: [(f"{i.text} Hz", i.text) for i in (  # noqa: E731
        web_el(r, "speakers", 6, "SelectableValue/List") or [])]
    sel = Setting("xo_sel", "CROSSOVERS", "Speaker selection",
                  "All: one value for every speaker; Individual: each speaker its own", "segment",
                  web_read("speakers", 6, "Selection"), web_write("speakers", 6, ["Selection"]),
                  [("All", "1"), ("Individual", "2")],
                  avail=all_of(allow_changes, web_display("speakers", 6, "Selection")))
    out.append(sel)
    xo_all = Setting("xo_all", "CROSSOVERS", "All Small speakers",
                     "Crossover for all Small speakers", "combo", web_read("speakers", 6, "All"),
                     web_write("speakers", 6, ["All"]), [],
                     avail=all_of(allow_changes, lambda r: "Not used now: Speaker selection is Individual, "
                                  "each speaker uses its own value below"
                                  if web_read("speakers", 6, "Selection")(r) == "2" else None))
    xo_all.dynamic_options = hz  # type: ignore[attr-defined]
    out.append(xo_all)
    xo_list = web_el(r, "speakers", 6, "List")
    for sp_el in (xo_list if xo_list is not None else []):
        if not _listed(sp_el):
            continue
        idx = sp_el.get("index", "0")
        path = f"List/Speaker[@index='{idx}']"
        s = Setting(f"xo_{idx}", "CROSSOVERS", M.CROSSOVER_NAMES.get(int(idx), f"Speaker {idx}"),
                    "Crossover frequency", "combo",
                    web_read("speakers", 6, path),
                    web_write("speakers", 6, ["Speaker"], {"index": idx}), [],
                    avail=all_of(allow_changes, lambda r: "Not used now: Speaker selection is All"
                                 if web_read("speakers", 6, "Selection")(r) == "1" else None,
                                 web_display("speakers", 6, path)))
        s.dynamic_options = hz  # type: ignore[attr-defined]
        out.append(s)

    lv = web_el(r, "speakers", 5, "List")
    lv_items = [el for el in (lv if lv is not None else [])
                if _listed(el) and int(el.get("index", "-1")) not in M.LEVEL_RELATIVE]
    order = {idx: n for n, idx in enumerate(M.LEVEL_ORDER)}
    lv_items.sort(key=lambda el: order.get(int(el.get("index", "0")), 999))
    for sp_el in lv_items:
        idx = int(sp_el.get("index", "0"))
        path = f"List/Speaker[@index='{idx}']"
        out.append(Setting(
            f"lev_{idx}", "LEVELS", _sub_name(M.LEVEL_NAMES.get(idx, f"Speaker {idx}"), subs), "",
            "slider", web_read("speakers", 5, path),
            lambda r, raw, idx=idx: r.web_set("speakers", 5, ["List", "Speaker"], raw, {"index": idx}),
            lo=-12, hi=12, step=0.5, unit="dB", decimals=1,
            to_num=lambda raw: None if num2(raw) is None else num2(raw) / 10,
            to_raw=lambda n: str(int(round(n * 10))),
            avail=all_of(allow_changes, web_display("speakers", 5, path)),
            section_desc="Speaker level set with the test tone"))

    ds = web_el(r, "speakers", 4, "List")
    unit_m = web_read("speakers", 4, "Unit")(r) != "2"
    for sp_el in (ds if ds is not None else []):
        if not _listed(sp_el):
            continue
        idx = sp_el.get("index", "0")
        path = f"List/Speaker[@index='{idx}']"
        out.append(Setting(
            f"dist_{idx}", "DISTANCES",
            _sub_name(M.DISTANCE_NAMES.get(int(idx), f"Speaker {idx}"), subs), "", "slider",
            web_read("speakers", 4, path),
            lambda r, raw, idx=idx: r.web_set("speakers", 4, ["List", "Speaker"], raw, {"index": idx}),
            lo=0, hi=18, step=0.01 if unit_m else 0.1, unit="m" if unit_m else "ft", decimals=2,
            to_num=lambda raw: None if num2(raw) is None else num2(raw) / 100,
            to_raw=lambda n: str(int(round(n * 100))),
            avail=all_of(allow_changes, web_display("speakers", 4, path)),
            section_desc="Distance from the speaker to the listening position"))

    rank = {v: n for n, v in enumerate(M.CONFIG_ORDER)}
    cl = web_el(r, "speakers", 3, ".")
    for sp_el in (cl.findall("Speaker") if cl is not None else []):
        if not _listed(sp_el):
            continue
        idx = sp_el.get("index", "0")
        name = M.CONFIG_KINDS.get(int(idx), f"Speaker {idx}")
        allowed = [(c.text or "").strip() for c in sp_el.findall("List")]
        if not allowed:
            allowed = [(sp_el.findtext("Value") or "").strip()]
        allowed = sorted({v for v in allowed if v}, key=lambda v: rank.get(v, 99))
        opts = [(M.CONFIG_VALUES.get(v, f"Option {v}"), v) for v in allowed]
        kind = "segment" if len(opts) <= 4 else "combo"
        out.append(Setting(
            f"cfg_{idx}", "SPEAKER CONFIGURATION", name, "", kind,
            web_read("speakers", 3, f"Speaker[@index='{idx}']/Value"),
            web_write("speakers", 3, ["Speaker"], {"index": idx}), opts,
            avail=all_of(allow_changes, web_display("speakers", 3, f"Speaker[@index='{idx}']")),
            section_desc="Large: plays deep bass itself; Small: its deep bass goes to the Large "
                         "speakers or subwoofer; None: not connected"))
    return out


def input_settings(r: Receiver) -> list[Setting]:
    out = [
        Setting("inputmode", "CURRENT SOURCE", "Audio input mode",
                "Which audio connection of the current source is used", "combo",
                tel_read("SD"), tel_write("SD{v}", "SD?"),
                [("Auto", "AUTO"), ("HDMI", "HDMI"), ("Digital", "DIGITAL"), ("Analog", "ANALOG"),
                 ("ARC", "ARC"), ("eARC", "EARC"), ("No input", "NO")], avail=answered("SD")),
        Setting("decode", "CURRENT SOURCE", "Decode mode", "Forces PCM or DTS decoding on the digital input",
                "segment", tel_read("DC"), tel_write("DC{v}", "DC?"),
                [("Auto", "AUTO"), ("PCM", "PCM"), ("DTS", "DTS")], avail=answered("DC")),
        Setting("srclevel", "CURRENT SOURCE", "Source level", "Input level of the current source",
                "slider", web_read("inputs", 5, "SourceLevel"), web_write("inputs", 5, ["SourceLevel"]),
                lo=-12, hi=12, step=1, unit="dB", to_num=num2, to_raw=lambda n: str(int(round(n))),
                avail=web_display("inputs", 5, "SourceLevel")),
    ]
    rn = web_el(r, "inputs", 3, ".")
    for s in (rn.findall("Source") if rn is not None else []):
        idx = s.get("index")
        out.append(Setting(
            f"rename_{idx}", "SOURCE NAMES", (s.findtext("Default") or "").strip(), "", "text",
            web_read("inputs", 3, f"Source[@index='{idx}']/Rename"),
            web_write("inputs", 3, ["Source"], {"index": idx}),
            section_desc="Name shown for this source"))

    ia = web_el(r, "inputs", 2, ".")
    if ia is not None:
        def sel_list(kind):
            items = ia.find(f"SelectionList/{kind}/List")
            res = []
            for it in (items if items is not None else []):
                label = (it.text or "").strip()
                if label == "-":
                    label = "None"
                elif kind == "HDMI":
                    label = f"HDMI {label}"
                elif kind == "Analog":
                    label = f"Analog {label}"
                res.append((label, it.get("index")))
            return res
        groups = [("HDMI", "HDMI INPUT ASSIGN", "HDMI socket used by this source", "combo"),
                  ("Digital", "DIGITAL INPUT ASSIGN", "Digital socket used by this source", "segment"),
                  ("Analog", "ANALOG INPUT ASSIGN", "Analog socket used by this source", "segment"),
                  ("Video", "VIDEO INPUT ASSIGN", "Video socket used by this source", "segment")]
        for kind, section, sdesc, wkind in groups:
            opts = sel_list(kind)
            for s in ia.findall("Source"):
                idx = s.get("index")
                name = (s.findtext("Name") or "").strip()
                gray = ("Locked by the receiver (with HDMI Control on, TV Audio uses the TV's HDMI ARC)"
                        if name == "TV Audio" and kind == "HDMI" else LOCKED_MODE)
                out.append(Setting(
                    f"ia_{kind}_{idx}", section, name, "", wkind,
                    web_read("inputs", 2, f"Source[@index='{idx}']/{kind}"),
                    web_write("inputs", 2, [kind], {"index": idx}), opts,
                    avail=web_display("inputs", 2, f"Source[@index='{idx}']/{kind}", gray=gray),
                    section_desc=sdesc))

    hs = web_el(r, "inputs", 4, ".")
    for s in (hs.findall("Source") if hs is not None else []):
        idx = s.get("index")
        out.append(Setting(
            f"hide_{idx}", "HIDE SOURCES", (s.findtext("Name") or "").strip(), "", "segment",
            web_read("inputs", 4, f"Source[@index='{idx}']/Hide"),
            web_write("inputs", 4, ["Hide"], {"index": idx}), [("Show", "1"), ("Hide", "2")],
            avail=lambda r, idx=idx: web_display("inputs", 4, f"Source[@index='{idx}']")(r),
            section_desc="Hidden sources are skipped by the source buttons"))

    if ia is not None:
        for s in ia.findall("Source"):
            idx = s.get("index")
            name = (s.findtext("Name") or "").strip()
            out.append(Setting(
                f"im_{idx}", "OTHER RECEIVER SETTINGS", f"Input Assign: Input Mode ({name})",
                "Shown for information; change it in the receiver's own menu", "info",
                web_read("inputs", 2, f"Source[@index='{idx}']/InputMode"),
                section_desc="Shown as the receiver reports it (this app does not know this item yet)"))
    return out


def build(page: str, r: Receiver) -> list[Setting]:
    if page == "quick":
        return quick_settings()
    if page == "audio":
        return audio_settings(r)
    if page == "video":
        return video_settings()
    if page == "general":
        return general_settings(r)
    if page == "speakers":
        return speaker_settings(r)
    if page == "inputs":
        return input_settings(r)
    return []


# telnet queries that fill the setup pages
SETUP_QUERIES = [
    "PSTONE CTRL ?", "PSBAS ?", "PSTRE ?", "PSDRC ?", "PSDYNEQ ?", "PSDYNVOL ?", "PSDELAY ?",
    "SLP?", "ECO?", "PSSWL ?", "PSSWR ?", "PSLFE ?", "PSDEH ?", "PSLOM ?", "PSHEQ ?", "MS?",
    "PSEFF ?", "PSDEL ?", "PSPAN ?", "PSDIM ?", "PSCEN ?", "PSCEI ?", "CV?", "PSCINEMA EQ. ?",
    "PSRSTR ?", "PSMULTEQ: ?", "PSREFLEV ?", "MNMEN?", "SSLOC ?", "STBY?", "DIM ?", "SD?", "DC?",
    "PSSWL2 ?", "PSSWL3 ?", "PSSWL4 ?",      # extra subwoofers (bigger models only)
]
SETUP_PREFIXES = [
    "PSTONE CTRL ", "PSBAS ", "PSTRE ", "PSDRC ", "PSDYNEQ ", "PSDYNVOL ", "PSDELAY ", "PSSWL ",
    "PSSWR ", "PSLFE ", "PSDEH ", "PSLOM ", "PSHEQ ", "PSEFF ", "PSDEL ", "PSPAN ", "PSDIM ",
    "PSCEN ", "PSCEI ", "PSCINEMA EQ.", "PSRSTR ", "PSMULTEQ:", "PSREFLEV ", "SSLOC ", "MSQUICK",
    "CVSBL ", "CVSBR ", "CVSB ", "CVFHL ", "CVFHR ", "SSLEV", "SSSPC", "SSCFR", "SSHOS", "SSOSD",
    "SSVCTZMA", "SSINFFRM", "SSECOSTS ", "SSAUDSTS ", "VSAUDIO ", "SSSMG ", "PSLFE ",
]
