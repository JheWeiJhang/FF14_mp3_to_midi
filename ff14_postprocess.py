"""FF14 performance mode MIDI post-processing."""

import copy
import pretty_midi

FF14_MIN_NOTE = 48   # C3
FF14_MAX_NOTE = 84   # C6
MIN_NOTE_DURATION_SEC = 0.05
DEFAULT_TEMPO_BPM = 120.0


def clamp_notes_to_ff14_range(midi: pretty_midi.PrettyMIDI, strategy: str = "octave_shift") -> pretty_midi.PrettyMIDI:
    result = copy.deepcopy(midi)
    for instrument in result.instruments:
        new_notes = []
        for note in instrument.notes:
            pitch = note.pitch
            if strategy == "octave_shift":
                pitch = _shift_to_range(pitch)
            elif strategy == "clamp":
                pitch = max(FF14_MIN_NOTE, min(FF14_MAX_NOTE, pitch))
            elif strategy == "drop":
                if pitch < FF14_MIN_NOTE or pitch > FF14_MAX_NOTE:
                    continue
            note.pitch = pitch
            new_notes.append(note)
        instrument.notes = new_notes
    return result


def _shift_to_range(pitch: int) -> int:
    while pitch < FF14_MIN_NOTE:
        pitch += 12
    while pitch > FF14_MAX_NOTE:
        pitch -= 12
    return max(FF14_MIN_NOTE, min(FF14_MAX_NOTE, pitch))


def normalize_velocity(midi: pretty_midi.PrettyMIDI, target_min: int = 40, target_max: int = 100) -> pretty_midi.PrettyMIDI:
    result = copy.deepcopy(midi)
    for instrument in result.instruments:
        if not instrument.notes:
            continue
        velocities = [n.velocity for n in instrument.notes]
        v_min, v_max = min(velocities), max(velocities)
        for note in instrument.notes:
            if v_max == v_min:
                note.velocity = (target_min + target_max) // 2
            else:
                ratio = (note.velocity - v_min) / (v_max - v_min)
                note.velocity = int(target_min + ratio * (target_max - target_min))
    return result


def remove_short_notes(midi: pretty_midi.PrettyMIDI, min_duration_sec: float = MIN_NOTE_DURATION_SEC) -> pretty_midi.PrettyMIDI:
    result = copy.deepcopy(midi)
    for instrument in result.instruments:
        instrument.notes = [n for n in instrument.notes if (n.end - n.start) >= min_duration_sec]
    return result


def remove_overlapping_notes(midi: pretty_midi.PrettyMIDI) -> pretty_midi.PrettyMIDI:
    result = copy.deepcopy(midi)
    for instrument in result.instruments:
        by_pitch: dict[int, list] = {}
        for note in instrument.notes:
            by_pitch.setdefault(note.pitch, []).append(note)

        for notes in by_pitch.values():
            notes.sort(key=lambda n: n.start)
            for i in range(len(notes) - 1):
                if notes[i].end > notes[i + 1].start:
                    notes[i].end = max(notes[i].start + 0.001, notes[i + 1].start - 0.001)
    return result


def set_tempo(midi: pretty_midi.PrettyMIDI, bpm: float = DEFAULT_TEMPO_BPM) -> pretty_midi.PrettyMIDI:
    result = pretty_midi.PrettyMIDI(initial_tempo=bpm)
    for inst in midi.instruments:
        result.instruments.append(copy.deepcopy(inst))
    return result


def consolidate_to_single_track(midi: pretty_midi.PrettyMIDI) -> pretty_midi.PrettyMIDI:
    result = copy.deepcopy(midi)
    if not result.instruments:
        return result

    all_notes = []
    for inst in result.instruments:
        all_notes.extend(inst.notes)

    all_notes.sort(key=lambda n: n.start)

    single = pretty_midi.Instrument(program=0, is_drum=False, name="FF14")
    single.notes = all_notes

    result.instruments = [single]
    return result


def apply_ff14_postprocessing(
    midi: pretty_midi.PrettyMIDI,
    clamp_strategy: str = "octave_shift",
    velocity_min: int = 40,
    velocity_max: int = 100,
    min_note_ms: float = 50.0,
    single_track: bool = True,
    tempo_bpm: float = DEFAULT_TEMPO_BPM,
) -> pretty_midi.PrettyMIDI:
    midi = remove_short_notes(midi, min_duration_sec=min_note_ms / 1000.0)
    midi = clamp_notes_to_ff14_range(midi, strategy=clamp_strategy)
    midi = remove_overlapping_notes(midi)
    midi = normalize_velocity(midi, target_min=velocity_min, target_max=velocity_max)
    midi = set_tempo(midi, bpm=tempo_bpm)
    if single_track:
        midi = consolidate_to_single_track(midi)
    return midi


def verify_ff14_midi(midi_path: str) -> dict:
    """Inspect a .mid file and report FF14 compliance."""
    midi = pretty_midi.PrettyMIDI(midi_path)
    notes = [n for inst in midi.instruments for n in inst.notes]

    out_of_range = [n for n in notes if n.pitch < FF14_MIN_NOTE or n.pitch > FF14_MAX_NOTE]
    too_short = [n for n in notes if (n.end - n.start) < MIN_NOTE_DURATION_SEC]

    overlapping = []
    for inst in midi.instruments:
        by_pitch: dict[int, pretty_midi.Note] = {}
        for n in sorted(inst.notes, key=lambda x: x.start):
            if n.pitch in by_pitch and by_pitch[n.pitch].end > n.start:
                overlapping.append((by_pitch[n.pitch], n))
            by_pitch[n.pitch] = n

    tempos = midi.get_tempo_changes()
    return {
        "total_notes": len(notes),
        "out_of_range_notes": len(out_of_range),
        "too_short_notes": len(too_short),
        "overlapping_same_pitch": len(overlapping),
        "track_count": len(midi.instruments),
        "tempo_changes": len(tempos[0]),
        "duration_sec": round(midi.get_end_time(), 2),
        "passed": len(out_of_range) == 0 and len(too_short) == 0 and len(overlapping) == 0,
    }
