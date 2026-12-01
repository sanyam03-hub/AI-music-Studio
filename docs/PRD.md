# PRD: AI Music Studio

Product requirements: what we are building, for whom, and which features matter. Technical detail lives in `TRD.md`.

## 1. Purpose

Turn a song or a raw vocal into material the singer can edit in FL Studio (chord timelines, MIDI, harmony guide tracks, mix and mastering checks), with every step explained in plain language.

It is a **production co-pilot**, not a song generator. The singer stays the artist; the app does the analysis, the theory and the tedious checking.

**One line:** a producer friend who knows music theory, listens to everything you record, and hands you files FL Studio opens.

## 2. User

Exactly one user: the owner.

- Singer who writes and records their own songs and covers.
- Records in FL Studio through an audio interface: freely on the mic, over their own beats, and over karaoke tracks.
- FL Studio level: basic. Can record and add reverb; does not yet understand EQ, compression or mastering.
- Publishes on Instagram and YouTube.
- Hardware: Windows 11 laptop, NVIDIA GTX 1650 (4 GB VRAM).

The app is **personal use only**. It will never be sold, shared as a service or used by other people.

## 3. Problems to solve

1. "I don't know what chords this song uses or how it's built."
2. "I want backing harmonies but don't know which notes to sing."
3. "I recorded harmonies but can't tell if they're in tune or in time."
4. "I don't know how to make my vocals sound finished."
5. "My song isn't loud and clean enough for YouTube or Instagram."
6. "I need beats or a simple arrangement to sing over." (later)

## 4. Goals and non-goals

**Goals**
- Real musical output every time: chords, MIDI, audio guides, reports. Never only text advice.
- Every result is a proposal the user can hear, edit, accept or reject.
- Everything exports cleanly into FL Studio.
- Explanations a beginner understands, in the "learning mode" voice of a friendly producer.
- Runs on the user's laptop. The only paid service is the Claude API for the chat agent.

**Non-goals**
- Recording inside the app. FL Studio records.
- Replacing FL Studio's mixer, plugins or playlist.
- Writing `.flp` project files from code.
- Downloading audio from YouTube, Spotify or other platforms in the core app. Upload is the input.
- Fully automatic "press one button, get a professional mix".
- Multi-user accounts, cloud hosting, mobile apps, selling.

## 5. Modules and features

Priority: **P0** = in the first usable version (MVP), **P1** = next, **P2** = later.

### 5.1 Projects (P0)
- A project is one song. It holds every upload, analysis, edit, arrangement and export.
- Create, rename, open, delete (soft delete) projects. Resume work later exactly where it was left.
- Every change to the song model is saved as a new version; any version can be restored.

### 5.2 Song Analyzer (P0)
Input: an uploaded audio file (WAV, MP3, FLAC, M4A, OGG).

Output:
- Key with confidence; alternative key when ambiguous (e.g. relative minor).
- Tempo (BPM) and tempo changes; beat and downbeat positions; time signature estimate.
- Sections: intro, verse, chorus, bridge, outro, with confidence.
- Chord timeline with start/end times, chord name and confidence. Low-confidence chords are visibly marked.
- Stems: vocals, drums, bass, other (used for analysis and for practice).
- Bass line and melody as notes (P1).
- Instrument and arrangement description (P2, best effort).

Interaction:
- Waveform with a chord lane and a section lane, synced to playback.
- Click a chord to hear it and see it on a piano keyboard; choose the playback instrument.
- "Why does this chord fit?" explanation (P1, via the agent).
- Edit any chord, section, tempo or key. Edits win over detection forever.
- Export the chord progression as MIDI.

### 5.3 Producer Chat (P0 thin, grows every phase)
- A chat panel, always visible, talking like a friendly producer.
- Can call the same tools as the buttons (analyse, export, harmonise, check) and explain results.
- Knows the current project and the **singer profile** (vocal range, comfortable keys, past songs).
- Never makes destructive changes without the user confirming in the UI.

### 5.4 Harmony Studio (P0)
Input: a lead vocal recording, plus the backing track or chords (from the Analyzer, a karaoke track, the user's beat, or chosen by hand).

Three recording situations must all work:
| Situation | Where chords come from |
|---|---|
| Sung over karaoke or a backing track | Analyse the backing track |
| Sung over the user's own beat | Analyse the beat, or read its chord MIDI |
| Sung freely (voice only) | The app suggests 2–3 chord progressions that fit the melody; the user picks one |

Output:
- Lead melody as editable notes (pitch, start, end).
- 3–4 harmony arrangements, each made of parts (third above, third below, sixth, octave, fifth, sustained pads, response fills, doubles). Parts follow the chords and the melody, not fixed intervals.
- Every part stays inside the singer's vocal range.
- Each part shows where it enters and exits.
- Preview each part alone, all parts together, and with the lead, in two voices: a clean MIDI guide tone and the singer's own voice pitch-shifted.
- Export: per-part guide WAV, per-part MIDI, lead, chords; all aligned to start at 0:00.

### 5.5 Take Checker (P1)
- Upload a recorded harmony take. The app compares it with the guide part and the lead.
- Reports timing drift (early/late per phrase) and pitch problems (sharp/flat per note, in cents).
- Suggests fixes: re-record a phrase, nudge timing, pitch-correct a note (with FL's NewTone).
- Labels and organises takes in the project.

### 5.6 Mastering Check (P1)
- Measures integrated loudness (LUFS), true peak, clipping, dynamic range, tonal balance and stereo width.
- Presets for YouTube and Instagram (−14 LUFS target, −1 dBTP ceiling).
- Optional reference-based master: match a reference track's tonal balance and loudness.
- Before/after listening, with the user approving the result.

### 5.7 Mix Assistant (P2)
- Analyses stems: clashing frequencies, harshness and sibilance, level balance, dynamics.
- Proposes a processing chain per channel (EQ, compression, de-essing, reverb, delay, saturation, panning, width) using FL Studio's built-in plugins, with exact settings.
- Renders a preview so the user hears the proposal before applying it in FL.
- Explains what each change does, why, and which frequencies or tracks it affects.
- Reference comparison: "make my vocal presence, balance and width closer to this song".

### 5.8 Beat and Arrangement Studio (P2)
- From a prompt ("slow 4/4 acoustic pop, soft drums, warm bass, minimal verse, bigger chorus") or manual controls (time signature, BPM, swing, drum pieces, instruments, sections).
- Output: drum patterns, bass, keys and pad parts as MIDI, following the project's chord progression and sections; preview WAV.
- Reference-based: copy the feel (tempo, groove, density, energy), never the composition.
- Optional AI-generated audio loops, only from models whose licence allows using the output in published songs.

### 5.9 FL Studio hand-off (P0, part of every module)
- An export pack per project: MIDI (multi-track), WAV stems and guides, a `README.txt` explaining where each file goes, and mix notes.
- All files start at 0:00 and use the project tempo where one exists.
- A one-time FL Studio template made by the user (lead vocal, harmony bus, drum bus, reverb send) whose channel names match the export pack.

## 6. User flows

**Flow A: learn a song.** Upload song → watch the chord timeline while it plays → click chords to hear them → fix any wrong chord → export chords MIDI → play along in FL.

**Flow B: harmonise my vocal.** Upload lead vocal (+ karaoke track) → review melody notes → listen to 3 arrangements → pick one → export guide pack → record harmonies in FL → upload takes to the Take Checker → fix → finish the mix in FL.

**Flow C: get ready to post.** Export the mix from FL → Mastering Check → apply the YouTube/Instagram preset or reference master → compare before/after → export the final WAV.

## 7. Success measures

- Chord timeline needs fewer than 1 fix per 8 bars on the user's typical songs.
- A harmony arrangement the user likes in at least 1 of the 3–4 proposals, most of the time.
- From uploading a vocal to having guide tracks in FL: under 10 minutes.
- Final masters land within ±1 LU of the platform target with no true-peak overs.
- The user understands why each mix or master change was made (learning mode).

## 8. Constraints

- Local only; one laptop with a 4 GB GPU. Heavy jobs run one at a time.
- Windows 11, FL Studio as the DAW.
- Rights: analysis of any audio the user owns or has access to is for personal study; anything that ends up in a published song must come from the user or from tools whose licence allows commercial use of the output (YouTube monetisation counts as commercial).

## 9. Open questions

- Chat-first layout vs studio-screens-first layout. Default until decided: studio screens with the chat always open in a right-hand panel.
- Languages of the user's lyrics (affects later singing-voice features only).
- Which chord model is accurate enough on the user's songs (decided by the Phase 1 evaluation).
