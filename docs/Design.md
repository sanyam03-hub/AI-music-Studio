# Design

The visual system: theme, colours, type, layout and components. Tokens here become CSS variables in `frontend/src/styles/tokens.css`; Tailwind reads those variables. Components use tokens, never raw colour values.

## 1. Feel

A dark, calm studio at night: low glare for long sessions, colour used only where it carries meaning (chord quality, confidence, recording, the selected thing). It should feel like a friendly instrument, not a dashboard.

Principles:
- **Music first.** The waveform and lanes take most of the screen.
- **Colour means something.** Every colour maps to one idea (below).
- **Show uncertainty.** Low-confidence results look visibly tentative.
- **Explain inline.** A short "why" sits next to every suggestion.

## 2. Colour tokens (dark theme only for v1)

| Token | Value | Use |
|---|---|---|
| `--bg` | `#0E0F13` | App background |
| `--surface` | `#16181F` | Panels, cards |
| `--surface-2` | `#1E212A` | Raised elements, inputs, lanes |
| `--border` | `#2A2E3A` | Dividers, outlines |
| `--text` | `#E8E9ED` | Primary text |
| `--text-muted` | `#9AA0AE` | Secondary text, labels |
| `--accent` | `#F5A524` | Primary actions, playhead, selection (warm amber) |
| `--accent-ink` | `#1A1204` | Text on accent |
| `--harmony` | `#8B7CF6` | Harmony parts, vocals |
| `--success` | `#34D399` | In tune / on time / passed checks |
| `--warning` | `#FBBF24` | Needs attention, low confidence |
| `--danger` | `#F87171` | Errors, clipping, off-pitch |
| `--record` | `#EF4444` | Anything about recording takes |

Chord quality colours (lane blocks and piano highlights):
| Quality | Token | Value |
|---|---|---|
| Major | `--chord-maj` | `#2DD4BF` |
| Minor | `--chord-min` | `#A78BFA` |
| Dominant / 7ths | `--chord-dom` | `#F59E0B` |
| Diminished / half-dim | `--chord-dim` | `#FB7185` |
| Suspended / power | `--chord-sus` | `#38BDF8` |
| No chord | `--chord-none` | `#3A3F4D` |

Confidence: ≥ 0.75 solid block; 0.5–0.75 block at 70% opacity; < 0.5 dashed `--warning` outline and a "?" badge. Edited values get a small pencil mark.

All text/background pairs must meet WCAG AA contrast (4.5:1 body, 3:1 large text and UI parts). Never rely on colour alone: chord blocks also show the chord name; status also shows an icon and text.

## 3. Typography

| Role | Font | Size / weight |
|---|---|---|
| UI text | Inter (variable) | 14 px / 400; labels 12 px / 500 |
| Headings | Inter | H1 24 / 600, H2 18 / 600, H3 15 / 600 |
| Chord names on lanes | Inter | 13 px / 600 |
| Big chord display | Inter | 40 px / 700 |
| Numbers, timecodes, BPM, cents | JetBrains Mono | 13 px / 500, tabular figures |

Line height 1.5 for text, 1.2 for headings. Sentence case everywhere. Load fonts locally (bundled), no external font CDN.

## 4. Spacing, shape, motion

- 4 px grid: spacing tokens 4, 8, 12, 16, 24, 32, 48.
- Radius: 6 px controls, 10 px cards, 999 px pills.
- Shadows: almost none; separation by surface colour and 1 px borders.
- Motion: 120–180 ms ease-out for hovers and panels; the playhead moves continuously. Respect `prefers-reduced-motion`.

## 5. Layout

```
┌─────────────────────────────────────────────────────────────────────────┐
│ Top bar: project name · key · BPM · meter · job status · settings        │
├──────────┬──────────────────────────────────────────────┬───────────────┤
│ Sidebar  │ Workspace                                    │ Producer Chat │
│ Projects │  Big current chord + next chord              │ (collapsible, │
│ ──────   │  Waveform                                    │  320–400 px)  │
│ Analyzer │  Section lane                                │               │
│ Harmony  │  Chord lane                                  │  messages     │
│ Takes    │  Melody / parts lanes (Harmony)              │  tool cards   │
│ Master   │  Piano keyboard (2–3 octaves)                │  input + mic  │
│ (Mix)    │                                              │               │
│ (Beats)  │                                              │               │
├──────────┴──────────────────────────────────────────────┴───────────────┤
│ Transport: play/pause · position (mono) · loop · speed · volume · export │
└─────────────────────────────────────────────────────────────────────────┘
```

Minimum supported window: 1280 × 720. The chat panel collapses to an icon below 1440 px wide.

## 6. Core components

| Component | Notes |
|---|---|
| Waveform | wavesurfer.js; amber playhead; click to seek; zoom with Ctrl+wheel |
| SectionLane | Labelled blocks (Intro, Verse...), editable boundaries by drag |
| ChordLane | Blocks coloured by quality, confidence styling, click = play + show on piano, double-click = edit |
| ChordEditor | Popover: root, quality, bass note, extensions; preview button |
| Piano | Pressed keys in chord colour; root key marked; note names optional |
| NotesLane | Piano-roll strip for melody and harmony parts; drag to fix notes |
| PartsMixer | Per part: solo, mute, volume, voice (guide tone / my voice) |
| JobProgress | Inline bar with step name ("Separating vocals… 40%") and cancel |
| ConfidenceBadge | "?" chip with tooltip "Not sure; check by ear" |
| ExplainCard | Short why-text with "Tell me more" (opens chat with context) |
| ToolCard (chat) | Shows what the agent did, with Undo / Open buttons |

## 7. Keyboard

| Key | Action |
|---|---|
| Space | Play / pause |
| ← / → | Previous / next chord |
| Shift + ← / → | Previous / next section |
| L | Loop current section |
| E | Edit selected chord |
| Ctrl+Z / Ctrl+Shift+Z | Undo / redo (song versions) |
| / | Focus chat |

All controls reachable by keyboard; visible focus ring in `--accent`.

## 8. Voice and copy

Friendly producer, never condescending. Short sentences. Name the musical idea, then the plain meaning: "Am, the vi chord: it gives the chorus a bittersweet lift." Uncertainty is stated plainly: "I'm not sure about this one. Have a listen."
