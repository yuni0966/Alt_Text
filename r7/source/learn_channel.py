"""Archive-compatible key format for the fixed transcription rules."""

def key(*items):
    return "|".join(items)
