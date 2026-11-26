"""Match catalog instruments to local product photos under /instruments/."""

from __future__ import annotations

from typing import Any

# Keyword → asset path. First match wins; keep specific terms above generic ones.
_RULES: tuple[tuple[str, str], ...] = (
    # Orchestral / traditional (before generic "bass")
    ("silent electric violin", "/instruments/violin.jpg"),
    ("violin", "/instruments/violin.jpg"),
    ("viola", "/instruments/violin.jpg"),
    ("cello", "/instruments/cello.jpg"),
    ("double bass", "/instruments/cello.jpg"),
    ("flute", "/instruments/brass.jpg"),
    ("clarinet", "/instruments/brass.jpg"),
    ("saxophone", "/instruments/sax.jpg"),
    ("trumpet", "/instruments/brass.jpg"),
    ("trombone", "/instruments/brass.jpg"),
    ("french horn", "/instruments/brass.jpg"),
    ("euphonium", "/instruments/brass.jpg"),
    ("harmonica", "/instruments/classic-guitar.jpg"),
    ("kalimba", "/instruments/percussion.jpg"),
    ("thumb piano", "/instruments/percussion.jpg"),
    ("bandurria", "/instruments/acoustic-guitar.jpg"),
    ("tongue drum", "/instruments/percussion.jpg"),
    ("harp", "/instruments/harp.jpg"),
    # Pro audio before amp (so "Amp Mic" → mic)
    ("headphone", "/instruments/headphones.jpg"),
    ("iem", "/instruments/headphones.jpg"),
    ("microphone", "/instruments/mic.jpg"),
    (" mic", "/instruments/mic.jpg"),
    ("audio interface", "/instruments/studio.jpg"),
    ("studio monitor", "/instruments/studio.jpg"),
    ("studio reference", "/instruments/studio.jpg"),
    ("mixer", "/instruments/synth.jpg"),
    ("pa speaker", "/instruments/live-pa.jpg"),
    ("pa subwoofer", "/instruments/live-pa.jpg"),
    ("column array", "/instruments/live-pa.jpg"),
    ("di box", "/instruments/studio.jpg"),
    ("distribution amplifier", "/instruments/studio.jpg"),
    # Amps & pedals
    ("vocal amp", "/instruments/amp.jpg"),
    ("pedal", "/instruments/pedal.jpg"),
    ("stompbox", "/instruments/pedal.jpg"),
    ("multi-effects", "/instruments/pedal.jpg"),
    ("fuzz", "/instruments/pedal.jpg"),
    ("overdrive", "/instruments/pedal.jpg"),
    ("distortion", "/instruments/pedal.jpg"),
    ("delay", "/instruments/pedal.jpg"),
    ("reverb", "/instruments/pedal.jpg"),
    ("chorus", "/instruments/pedal.jpg"),
    ("wah", "/instruments/pedal.jpg"),
    ("looper", "/instruments/pedal.jpg"),
    ("compressor", "/instruments/pedal.jpg"),
    ("amplifier", "/instruments/amp.jpg"),
    ("combo amp", "/instruments/amp.jpg"),
    ("tube head", "/instruments/amp.jpg"),
    ("cabinet", "/instruments/amp.jpg"),
    (" amp", "/instruments/amp.jpg"),
    # Drums / percussion
    ("cajon", "/instruments/percussion.jpg"),
    ("conga", "/instruments/percussion.jpg"),
    ("bongo", "/instruments/percussion.jpg"),
    ("djembe", "/instruments/percussion.jpg"),
    ("tambourine", "/instruments/percussion.jpg"),
    ("wind chime", "/instruments/percussion.jpg"),
    ("glockenspiel", "/instruments/percussion.jpg"),
    ("cymbal", "/instruments/drums.jpg"),
    ("snare", "/instruments/drums.jpg"),
    ("drum pedal", "/instruments/drums.jpg"),
    ("practice pad", "/instruments/drums.jpg"),
    ("electronic drum", "/instruments/percussion.jpg"),
    ("multipad", "/instruments/percussion.jpg"),
    ("drum", "/instruments/drums.jpg"),
    # Keys
    ("upright acoustic piano", "/instruments/piano.jpg"),
    ("digital piano", "/instruments/piano.jpg"),
    ("stage piano", "/instruments/piano.jpg"),
    ("synthesizer", "/instruments/synth.jpg"),
    ("synth", "/instruments/synth.jpg"),
    ("groovebox", "/instruments/synth.jpg"),
    ("midi controller", "/instruments/keys-alt.jpg"),
    ("organ", "/instruments/keys-alt.jpg"),
    ("accordion", "/instruments/keys-alt.jpg"),
    ("melodica", "/instruments/keys-alt.jpg"),
    ("keyboard", "/instruments/keys-alt.jpg"),
    ("piano", "/instruments/piano.jpg"),
    # Fretted
    ("ukulele", "/instruments/classic-guitar.jpg"),
    ("fretless bass", "/instruments/bass.jpg"),
    ("electric bass", "/instruments/bass.jpg"),
    ("j-style bass", "/instruments/bass.jpg"),
    ("p-style electric bass", "/instruments/bass.jpg"),
    ("bass guitar", "/instruments/bass.jpg"),
    ("5-string", "/instruments/bass.jpg"),
    ("4-string classic p-style", "/instruments/bass.jpg"),
    ("4-string active", "/instruments/bass.jpg"),
    ("classical nylon", "/instruments/classic-guitar.jpg"),
    ("nylon", "/instruments/classic-guitar.jpg"),
    ("acoustic-electric guitar", "/instruments/acoustic-guitar.jpg"),
    ("acoustic guitar", "/instruments/acoustic-guitar.jpg"),
    ("dreadnought", "/instruments/acoustic-guitar.jpg"),
    ("folk om", "/instruments/acoustic-guitar.jpg"),
    ("12-string", "/instruments/acoustic-guitar.jpg"),
    ("travel acoustic", "/instruments/acoustic-guitar.jpg"),
    ("semi-hollow", "/instruments/electric-guitar.jpg"),
    ("superstrat", "/instruments/electric-guitar.jpg"),
    ("electric guitar", "/instruments/electric-guitar.jpg"),
    ("s-style", "/instruments/electric-guitar.jpg"),
    ("strat-style", "/instruments/electric-guitar.jpg"),
    ("t-style", "/instruments/les-paul.jpg"),
    ("single-cut", "/instruments/les-paul.jpg"),
    ("rock guitar", "/instruments/les-paul.jpg"),
    ("7-string", "/instruments/electric-guitar.jpg"),
    ("guitar", "/instruments/classic-guitar.jpg"),
    # Accessories
    ("tuner", "/instruments/classic-guitar.jpg"),
    ("strings", "/instruments/classic-guitar.jpg"),
    ("picks", "/instruments/classic-guitar.jpg"),
    ("capo", "/instruments/classic-guitar.jpg"),
    ("strap", "/instruments/classic-guitar.jpg"),
    ("guitar stand", "/instruments/acoustic-guitar.jpg"),
    ("hanger", "/instruments/acoustic-guitar.jpg"),
    ("cable", "/instruments/studio.jpg"),
    ("power supply", "/instruments/pedal.jpg"),
    ("gig bag", "/instruments/acoustic-guitar.jpg"),
    ("flight case", "/instruments/electric-guitar.jpg"),
    ("keyboard stand", "/instruments/keys-alt.jpg"),
    ("sustain foot pedal", "/instruments/piano.jpg"),
    ("microphone stand", "/instruments/mic.jpg"),
    ("sheet music stand", "/instruments/concert.jpg"),
    ("care & string", "/instruments/classic-guitar.jpg"),
)

_FALLBACK = "/instruments/concert.jpg"

_CATEGORY_FALLBACK: dict[str, str] = {
    "Guitars, Basses & Fretted Instruments": "/instruments/classic-guitar.jpg",
    "Keyboards, Pianos & Synthesizers": "/instruments/piano.jpg",
    "Drums & Percussion": "/instruments/drums.jpg",
    "Amplifiers & Effects Pedals": "/instruments/amp.jpg",
    "Pro Audio, Studio & Live Sound": "/instruments/mic.jpg",
    "Band, Orchestral & Traditional Instruments": "/instruments/violin.jpg",
    "Essential Accessories, Cases & Maintenance": "/instruments/stage.jpg",
}


_ASSET_VERSION = "v3"  # bump when replacing photos so browsers reload


def image_url_for(name: str, category: str = "", description: str = "") -> str:
    """Return a local photo path that matches the instrument name/category.

    Matching uses the product name only so description text does not steal
    the wrong category photo (e.g. “delay” inside a non-pedal blurb).
    """
    hay = name.lower()
    for keyword, url in _RULES:
        if keyword in hay:
            return f"{url}?{_ASSET_VERSION}"
    fallback = _CATEGORY_FALLBACK.get(category, _FALLBACK)
    return f"{fallback}?{_ASSET_VERSION}"


def with_image(item: dict[str, Any]) -> dict[str, Any]:
    """Attach image_url for storefront cards."""
    out = dict(item)
    out["image_url"] = image_url_for(
        str(out.get("name") or ""),
        str(out.get("category") or ""),
        str(out.get("description") or ""),
    )
    return out
