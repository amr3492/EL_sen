"""نموذج مشروع استوديو القصص — السكريبت مشهد بمشهد بكل تفاصيله.

كل مشروع هو مجلد محمول (ينسخ بين الأجهزة):
    project.json   هذا المخطط
    assets/        صور وأصوات المشروع
    output/        المخرجات

كل حقل هنا له تحكم يدوي في الواجهة وتحكم بالسكريبت من الملف نفسه.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path

SHOT_TYPES = ["wide", "medium", "close", "extreme_close", "establishing"]
CAMERA_ANGLES = ["eye_level", "high", "low", "top", "dutch"]
CAMERA_MOVES = ["static", "pan_left", "pan_right", "tilt_up", "tilt_down", "zoom_in", "zoom_out", "tracking"]
LIGHTING = ["day", "night", "golden", "noor", "fog", "dust", "glow", "depth_of_field"]
STYLES = ["cinematic", "cartoon", "documentary", "hakawati", "night_drama", "custom"]
TRANSITIONS = ["cut", "fade", "dissolve", "wipe", "smart"]
ASPECTS = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080)}


@dataclass
class CaptionStyle:
    font: str = "Cairo"
    size: int = 64
    color: str = "#FFFFFF"
    highlight: str = "#FFD666"
    position: str = "bottom"  # bottom | center | top
    x: float | None = None      # مكان دقيق: نسبة من عرض الكادر (فارغ = الموضع المسبق)
    y: float | None = None      # نسبة من ارتفاع الكادر
    karaoke: bool = True
    enabled: bool = True


@dataclass
class VoiceSpec:
    engine: str = "edge"          # edge | piper | azure | recording — الافتراضي صوت مصري عصبي
    voice: str = "ar-EG-SalmaNeural"  # ar-EG-SalmaNeural | ar-EG-ShakirNeural | أي صوت من الكتالوج
    language: str = "ar"
    speed: float = 1.0
    pitch: float = 1.0
    pause_after: float = 0.3


@dataclass
class Actor:
    character: str                # id من مكتبة الشخصيات أو شخصية مولّدة
    motion: str = "idle"          # id من مكتبة الحركات
    x: float = 0.5
    y: float = 1.0                # موضع قدم الشخصية (0..1)
    scale: float = 1.0
    flip: bool = False


@dataclass
class Scene:
    id: int
    narration: str = ""           # كلام الراوي في المشهد
    background: str = "desert_night"
    actors: list[Actor] = field(default_factory=list)
    shot: str = "medium"          # SHOT_TYPES
    angle: str = "eye_level"      # CAMERA_ANGLES
    move: str = "static"          # CAMERA_MOVES
    lighting: list[str] = field(default_factory=lambda: ["night"])
    duration: float | None = None  # None = يتحسب من طول الصوت
    transition: str = "smart"
    title: str = ""               # نص ظاهر على المشهد
    clip: str = ""                # مسار مقطع فيديو خارجي (مولّد أو مستورد) يكون صورة المشهد بدل الرسم
    voice: str = ""               # صوت المشهد (فارغ = صوت المشروع الافتراضي)
    time_of_day: str = "auto"     # auto | dawn | sunrise | morning | noon | afternoon | golden | sunset | dusk | night | midnight | overcast | indoor
    weather: str = "clear"        # clear | sunny | hot | cold | windy | rain | storm | fog | snow | sandstorm | cloudy
    ambient: bool = True          # صوت جو مطابق للطقس (يُولَّد أوفلاين)
    title_x: float | None = None  # مكان العنوان الظاهر (نسبة %، فارغ = الموضع السينمائي)
    title_y: float | None = None


@dataclass
class Project:
    name: str
    style: str = "cinematic"
    aspect: str = "9:16"
    fps: int = 30
    faceless: bool = False        # وضع ديني: شخصيات بلا ملامح
    voice: VoiceSpec = field(default_factory=VoiceSpec)
    caption: CaptionStyle = field(default_factory=CaptionStyle)
    music: str = ""
    scenes: list[Scene] = field(default_factory=list)

    # ---- تسلسل ----
    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)

    @classmethod
    def from_json(cls, text: str) -> "Project":
        raw = json.loads(text)
        scenes = [Scene(**{**s, "actors": [Actor(**a) for a in s.get("actors", [])]}) for s in raw.pop("scenes", [])]
        voice = VoiceSpec(**raw.pop("voice", {}))
        caption = CaptionStyle(**raw.pop("caption", {}))
        return cls(scenes=scenes, voice=voice, caption=caption, **raw)

    # ---- ملفات ----
    def save(self, folder: str | Path) -> Path:
        root = Path(folder)
        (root / "assets").mkdir(parents=True, exist_ok=True)
        (root / "output").mkdir(exist_ok=True)
        path = root / "project.json"
        path.write_text(self.to_json(), encoding="utf-8")
        return path

    @classmethod
    def load(cls, folder: str | Path) -> "Project":
        return cls.from_json((Path(folder) / "project.json").read_text(encoding="utf-8"))

    @property
    def resolution(self) -> tuple[int, int]:
        return ASPECTS[self.aspect]
