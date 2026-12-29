"""Synthesize original commentary only. No imitation of either source speaker."""
from pathlib import Path
from urdu import voice as engine

WORK = Path("private/ritual-film")
LINES = {
    "opening": "A teacher explains how to prepare a lamp for a household ritual. The translator turns the lamp into a person named Deepak. Can a smarter playback queue fix that?",
    "source": "We studied sixteen short passages from four recorded Hindi lectures by two teachers. These are explanations of ritual and symbolism, not recordings of a live ceremony.",
    "lamp": "In the first example, the speaker asks the listener to take a plate. The English output addresses Deepak and says the plate has already been taken.",
    "lamp2": "The next passage asks for twenty four recitations. The model keeps the number but turns an instruction into a report. A number alone cannot tell us if the meaning survived.",
    "gayatri": "Here is the verse the teacher names. It asks for guidance for our thoughts. The lamp and the count of twenty four come from the Hindi instructions, not from the verse.",
    "verse": "Now compare a different Sanskrit text, outside our recordings. Just as a lamp's light disappears when the lamp goes out, the activity of a sense ceases when it loses its source.",
    "grammar": "Look at the two identical words. The first tells us when the lamp goes out. The second tells us what happens to its light. Removing a supposed duplicate would break the sentence.",
    "fire": "The second teacher moves between physical and figurative fire. Here the teacher contrasts the stomach with the outside world. The translator puts the fire inside a house.",
    "check": "We gave the system two English choices for each passage. Our original rule checked meaning in both directions. It withheld every choice. No stale messages, but no service either.",
    "transfer": "We trained a small scoring rule on twelve earlier Bengali speech examples, then froze its weights. Only the English comparison scores and word overlap go into the rule.",
    "port": "The training step uses a matrix gradient translated from Haskell into PyTorch. Both gradients matched PyTorch's built in calculation on our test.",
    "error": "Three Hindi passages now passed, including the one about the stomach. The rule picked the intended option despite a real translation error. Those are different tests.",
    "clock": "Now suppose an editor changes the requested passage. Watch the two players. The clips are real, but this change and the clock are simulated.",
    "notice": "A notice has arrived. The timer starts the old selection anyway. The queue checks for a pending update and blocks that start.",
    "later": "After the replacement arrives, the queue waits the same one point two seconds. It starts the requested option, but over two and a half seconds later than the timer.",
    "counts": "We replayed twenty four thousand five hundred and seventy six matched schedules per player. The queue prevented nine hundred and thirty five stale starts.",
    "price": "Only a hundred and seventy five became final option matches. The other seven hundred and sixty became silence. All the extra matches came from a single pair.",
    "veto": "So we ran a follow up. What happens if we withhold the clip where stomach became house? The entire gain in final matches disappears.",
    "end": "The queue still prevented late delivery of old selections. That matters. But choosing the latest message and translating it faithfully are separate jobs. This pilot only measures the first one directly."
}


def file(key):
    import hashlib
    tag = hashlib.sha256((engine.VOICE+engine.RATE+LINES[key]).encode()).hexdigest()[:10]
    return WORK/f"{key}-{tag}.wav"


if __name__ == "__main__":
    assets = engine.ASSETS
    engine.LINES = LINES
    engine.WORK = WORK
    engine.ASSETS = assets
    engine.main()
