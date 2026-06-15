"""Bake the model + the voices we use into the image so cold starts never fetch
from Hugging Face at runtime."""
from kokoro import KPipeline

fr = KPipeline(lang_code="f")
fr.load_voice("ff_siwis")  # the only French voice

en = KPipeline(lang_code="a")
en.load_voice("af_heart")  # for "ff_siwis,af_heart" mixes

# One real synth pulls the model weights and warms the graph.
for _ in fr("Bonjour, ceci est un préchauffage.", voice="ff_siwis"):
    break
