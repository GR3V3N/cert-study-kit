"""First names for the voices this kit knows. Any full edge-tts voice name works too."""
VOICES = {
    "andrew": "en-US-AndrewMultilingualNeural", "jenny": "en-US-JennyNeural", "ava": "en-US-AvaMultilingualNeural",
    "brian": "en-US-BrianMultilingualNeural", "emma": "en-US-EmmaMultilingualNeural", "ryan": "en-GB-RyanNeural", "sonia": "en-GB-SoniaNeural",
    "william": "en-AU-WilliamMultilingualNeural", "natasha": "en-AU-NatashaNeural", "neerja": "en-IN-NeerjaNeural",
}


def full_name(v):
    """jenny -> en-US-JennyNeural; full names pass through; anything else stops with the list."""
    if v.lower() in VOICES:
        return VOICES[v.lower()]
    if v.count("-") >= 2 and v.endswith("Neural"):
        return v
    raise SystemExit(f"Unknown voice '{v}'. Known first names: {', '.join(VOICES)}. Or give a full name from: edge-tts --list-voices")


def short_name(v):
    """en-US-JennyNeural -> Jenny, for file names."""
    return full_name(v).split("-", 2)[2].replace("Multilingual", "").replace("Neural", "")
