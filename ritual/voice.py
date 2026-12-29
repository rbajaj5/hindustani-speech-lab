"""Synthesize original commentary only. No imitation of either source speaker."""
from pathlib import Path
from urdu import voice as engine

WORK = Path("private/ritual-film")
BLIND = {
    "blind_intro": "Did the reader say the word twice, or did the network send it twice? This time, the detector gets only sound. No word positions, no transcript, and no message identifiers.",
    "blind_source": "I could verify the text of the lamp verse, but not a recording of someone reading it. So these are different Sanskrit verses. Listen for the repeated word in this first complete reading.",
    "blind_single": "The next speaker says the word from our lamp example once. Listen to the middle of this verse.",
    "blind_copy": "Here is the same recording with a copy inserted. We play it for comparison, even though the detector flagged it for review.",
    "blind_method": "The G P U scans the recording for a short stretch of sound that repeats almost exactly. It flags a possible copy. It does not delete anything.",
    "blind_results": "All eight natural repetitions passed. The detector flagged all eleven exact copies, even with a volume change and added noise. But stretch the retry by three percent, and it misses every one.",
    "dtw_audio": "Listen again. This time, we made the second copy three percent longer. That also lowered its pitch. The original detector let it through.",
    "dtw_path": "Watch the green line. The two sounds drift almost six milliseconds apart in less than a fifth of a second. Dynamic time warping follows the drift instead of insisting on one fixed delay.",
    "dtw_rates": "Warping caught all eleven stretched copies, but it flagged three natural readings too. We tightened the cutoff after seeing these results. That cleared the false alarms here. Would it travel to new recordings?",
    "dtw_check": "We froze the rule and tested eight more readings. We changed the length of a short excerpt and inserted it back into each recording. The queue flagged eighteen of twenty four edits, and one untouched reading.",
    "dtw_false": "Here is that false alarm. Listen for the repeated words at the end. We added nothing to this recording.",
    "dtw_tempo": "What if the pitch stays the same? On the same excerpts, the fixed delay test flagged eight edits, and time warping flagged eleven. It still missed thirteen. A flag asks for review. It never erases speech.",
    "embedding_intro": "Could we keep that natural repetition and still catch more copies? We gave the same recordings to Whisper. Instead of asking for words, we compared the patterns its encoder learns from sound.",
    "embedding_grid": "Each column is one recording. A plus marks an edited clip sent for review. We chose the fourth encoder block as our main test. It cleared the false alarm, but flagged just two of twenty four edits.",
    "embedding_early": "Now look one stage earlier, before the attention blocks. Every pitch preserving edit triggered review. But one match was in the wrong place, and two other untouched readings triggered false alarms.",
    "embedding_pair": "Listen to the ending again. First, the original. Then the same reading with an extra copy of a short excerpt, made six percent longer without deliberately lowering the pitch.",
    "embedding_reason": "The early features let the original through and flagged the edit. They also flagged all twenty four edited clips with a fixed delay. So we cannot credit time warping alone for that improvement.",
    "embedding_strict": "After seeing the results, we tried a tighter cutoff. This time, the detector located twenty two edits and cleared all eight originals. That is a tuning result. It needs a separate test.",
    "embedding_check": "On eight different readings, early features with time warping located all twenty four edits. Waveforms located seventeen. But the new rule flagged one untouched reading. Review it. Don't erase it.",
    "fusion_intro": "Here is the false alarm. Listen for the repetition at the end. This is the original recording. We did not insert a copy.",
    "fusion_rule": "Whisper finds two similar passages. We then check the actual sound in seven short pieces. If at least four match closely, the queue asks for review. Otherwise, the repetition can play.",
    "fusion_scores": "The top row is the untouched reading. The bottom row is the hardest edited copy. The original falls below our cutoff. The copy clears it, even though several pieces sound different.",
    "fusion_replay": "Requiring both old detectors to agree loses seven copies. Checking the waveform where Whisper pointed keeps all twenty four, with no false alarms. We chose the cutoff on these examples.",
    "fusion_fresh": "With the cutoff fixed, we tried eight more readings. Both the combined rule and Whisper alone caught twenty two copies and flagged one untouched reading. The earlier gain did not carry over.",
    "blind_words": "Back to the waveform test. We joined separate recordings of the target word. All six edits passed the stricter check. No speaker read both words in the original verse for this test.",
    "blind_limit": "Now imagine an editor intentionally pastes the same recording twice. The samples are identical to a network retry. Without any other evidence, the queue cannot tell those stories apart.",
    "blind_bridge": "So the queue can ask for review, but it cannot prove intent from audio alone. Here is how the question came up in the first place.",
}
LINES = {**BLIND,
    "opening": "A teacher explains how to prepare a lamp for a household ritual. The translator turns the lamp into a person named Deepak. Can a smarter playback queue fix that?",
    "source": "We studied sixteen short passages from four recorded Hindi lectures by two teachers. These are explanations of ritual and symbolism, not recordings of a live ceremony.",
    "lamp": "In the first example, the speaker asks the listener to take a plate. The English output addresses Deepak and says the plate has already been taken.",
    "lamp2": "The next passage asks for twenty four recitations. The model keeps the number but turns an instruction into a report. A number alone cannot tell us if the meaning survived.",
    "gayatri": "Here is the verse the teacher names. It asks for guidance for our thoughts. The lamp and the count of twenty four come from the Hindi instructions, not from the verse.",
    "verse": "Now compare a different Sanskrit text, outside our recordings. Just as a lamp's light disappears when the lamp goes out, the activity of a sense ceases when it loses its source.",
    "grammar": "Look at the two identical words. The first tells us when the lamp goes out. The second tells us what happens to its light. Removing a supposed duplicate would break the sentence.",
    "packets": "Can we tell real repetition from a network retry? We sent the very same synthetic sound twice in both tests. First, listen to the queue when the words occupy positions four and five.",
    "again": "Now listen when both deliveries point to position four. The sender has retried a single word.",
    "contrast": "Playing every delivery adds a word to the retry. Merging identical sounds deletes a word from the verse. With reliable positions, the queue preserves both histories.",
    "probe": "We also gave a language model the text and the rule. It kept both words for the verse, but also kept both for the retry. That is one model, with one prompt.",
    "arrival": "What if the positions arrive late? Both sounds are here by three hundred and fifty eight milliseconds. The queue waits for both labels, then releases the words in order.",
    "wait": "With delayed or missing labels, the queue got the word count right in about seventy two percent of trials. It held the rest. Waiting the full deadline gave the same counts, but took longer.",
    "broken": "The queue trusts the sender. Give a retry a fresh position, and it plays twice. Reuse a position for two intended words, and one disappears. This is a delivery check, not a test of Sanskrit understanding.",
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
    "end": "A queue can track which word belongs where and which message is current. It cannot tell us whether the translation is faithful. That still needs a separate check."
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
