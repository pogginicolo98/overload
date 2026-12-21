# Domain model

**Status: designed. Of what follows, the user and the exercise catalog exist in
code**; the rest is a shape that has been agreed and not yet built. This
describes the data the product is about, and the invariants that shape has to
keep. It is derived from the weekly Markdown log its author has been keeping,
read in August 2026, and from the decisions in `docs/decisions.md`.

Field lists here are the ones that carry meaning. Keys, timestamps and the usual
bookkeeping are left out; so is anything that only exists to make a query faster.

## What is being replaced

One Markdown file per week, Monday to Sunday, with a section per day. A day holds
either a strength session taken from a program, a different activity (a run, beach
volley, climbing), or rest. Under a strength exercise there is a target
(`3x10`), a default rest, a line carrying the previous session's loads, and a
table of sets with load, reps and RIR.

Two things that file does are the reason the product exists, and the model has to
keep both:

- **Last week's numbers sit where this week's numbers get typed.** The author
  copies the previous file and overwrites values as each exercise is performed.
  Load, reps and RIR together are what tells him how hard it was last time, and
  therefore what to load today. This is not a history screen: it is the default
  value of the input.
- **Moving a session to another day is editing one heading.** Sessions get moved
  around the week constantly, so the date is an ordinary mutable field and nothing
  is keyed by it.

## Identity and sharing

- **User** — with a profile: display name, avatar, language, units, body weight,
  default rest, and whether body weight should follow future weigh-ins
  automatically.
- **Invitation** — token, who issued it, expiry, who consumed it. There is no
  public registration.
- **Visibility** — every shareable object (program, session, timer, later body
  measurements) is `private` by default and can be made shared.

**Importing someone else's program or timer copies it.** It does not reference it.
A reference would mean that the day the other person edits their program, yours
changes too, and your own history would end up attached to a plan you never
followed. A copy is taken as it is on the day, and from then on it is yours.

## Exercise catalog

Shared across users, because the same exercise under the same name should mean the
same thing in everyone's charts.

- **Exercise** — free-text name, load mode, who created it. Anybody adds one;
  only its author or staff change it afterwards (D64).
- **ExerciseMuscle** — the link between an exercise and a muscle group it works,
  carrying the role (primary or secondary) and the weight of its contribution.

Names stay free text with autocomplete over what already exists: an exercise has
endless variants, people qualify them with laterality, grip or a machine's name,
and a closed catalog would be unusable within a week. Autocomplete keeps
duplicates down without forbidding anything.

**Machines are not modelled, and an exercise has no increment** (D64). Two
machines for one exercise differ in starting resistance and leverage, but a
person mostly uses the same ones, and the error of switching is accepted. A
machine loaded differently — plates on each side against a stack — is a
variant with a qualified name. The step between two sessions is chosen each
time, and is already the difference between two logged loads.

**Muscle groups are a closed list of twelve**, an enum rather than a lookup table:
chest, back, shoulders, biceps, triceps, quadriceps, hamstrings, glutes, calves,
core, forearms, neck. This is the smallest amount of taxonomy that makes volume per
muscle group computable at all, and it is chosen once per exercise and never again.
The API sends the identifier; the words come from the client's translation catalog.

**The link carries a weight, not just a role**, which is why it is a model of its
own rather than a list of values on the exercise. If a bench press counted fully
for the triceps as well as the chest, triceps volume would add up bench press,
chest press, flyes, shoulder press and dips as though each were a triceps
exercise, and the one chart worth reading would be the one that misleads. The
default follows the role — 1.0 for a primary muscle, 0.5 for a secondary one — and
is editable per exercise where that convention does not describe reality. How the
weight is used is in `docs/decisions.md`.

### Load modes

The same number means different things on different exercises, and in the
Markdown file that distinction lives in a prose note. It has to become a field, or
no volume total is trustworthy.

| Mode                  | The number logged is | Effective load     |
| --------------------- | -------------------- | ------------------ |
| `total`               | the whole load       | load               |
| `per_side`            | the load on one side | load x 2           |
| `bodyweight`          | nothing              | body weight        |
| `bodyweight_plus`     | the added weight     | body weight + load |
| `bodyweight_assisted` | the assistance       | body weight - load |

`per_side` covers both a machine loaded per arm and a unilateral exercise
performed one limb at a time: 25 kg per side for 12 reps gives 600 either way,
whether the limbs move together or one after the other. Loading the two sides
differently is the one case it does not cover, and it is recorded as two sets.

**Bands** are recorded as an optional label on the set, next to an optional
estimated assistance in kg. A band's assistance is not a reliable number — it
varies through the range of motion — so volume computed from banded sets is
approximate and is marked as such, while the real progression is qualitative: a
thick band, then a thin one, then none.

**Body weight is frozen on the session, at the moment the first set that depends
on it is written** — not read from the profile when a chart is drawn, and not
captured when the session is created. Reading it dynamically would rewrite the
volume of every past session the day the author steps on a scale. Capturing it at
creation would be almost as wrong in the other direction: a week's sessions are
created when the week is planned, so a Friday session would carry Monday's weight.
The value comes from the profile, or from a weigh-in once those exist; if neither
is set, the app asks once, at that same moment.

It lives on the session rather than on each exercise that needs it, for two
reasons. Reopening an old session months later to add a forgotten exercise finds
the right weight already there, instead of having to invent one from today's
profile. And one value cannot disagree with itself: three bodyweight exercises in
one session would otherwise hold three copies of the same number, which drift apart
the day one of them is corrected. Within a session, body weight does not change
measurably, so the two placements give the same numbers — the difference is only in
what happens later.

## Program

What the author calls a *scheda*: the single template a week is generated from. He
does not have this document today — it lives implicitly in the last week's file —
so it is the first thing the product gives him that the Markdown does not.

```
Program            name, owner, visibility, active or archived
└── ProgramDay     order, name ("DAY 1"), focus ("chest, shoulders, biceps")
    └── ProgramBlock    order, target sets, default rest, single or superset
        └── ProgramExercise   order in block, exercise, target reps
```

**The set count belongs to the block, the rep count to the exercise.** This is the
correct reading of `3x(12+12)`: three rounds of the superset, twelve reps of each
of the two exercises. A plain exercise is a block containing one exercise, so
there is one structure rather than two cases.

Target reps are a minimum and an optional maximum: a single number when the
maximum is empty, a range like 8-12 when it is set. Which of the two a person uses
is a preference in their profile, not a second way of storing the same thing.

## Session

```
Session          owner, date (mutable), kind, note, body weight, visibility
├── strength     from a ProgramDay
│   └── SessionExercise   snapshot: exercise, order, block, target sets,
│       │                 target reps, planned rest
│       └── PerformedSet  set number, load, reps, RIR, actual rest, note, band
└── activity     free title ("run", "beach volley"), note
```

`kind` is `strength`, `activity` or `rest`.

**A session snapshots the plan instead of pointing at it.** The program will
change — that is what "scheda 2" means — and a log that referenced it would start
lying about what was planned on a given day. So opening a session copies the
targets and rests into it. This is also what makes moving a session to another day
a single field change.

**A set row exists once it is written.** The snapshot says how many sets were
planned, so the screen can show three rows with two still empty; nothing needs to
represent "planned but not performed" explicitly, and an exercise skipped entirely
is simply one with no sets.

## Timer

```
TimerTemplate    owner, name, visibility
└── TimerStep    order, optional parent, repeat count when it is a group
                 kind: work_time | work_reps | rest | prepare
                 label, duration or reps
```

One level of nesting: a group of steps repeated N times, and a sequence of groups
and standalone steps above it. This holds every timer the author uses today — an
abs circuit is one group of seven steps repeated three times; a leg session is a
sequence of groups separated by single rests.

A `work_reps` step waits for a confirmation tap instead of counting down.
`prepare` is a short named step before a timed exercise, so that setting up does
not eat into the exercise itself, and so that the name of what is coming is
visible in advance.

**A timer run fills in the actual rest of the sets it accompanies.** That column
is empty in every week of the Markdown log, because nobody writes down a rest
while training — but the timer knows it exactly. It is the first concrete gain
from having the timer and the log in one product, and the model leaves room for it
even though the feature comes later.

## Suggestions

The author has a progression rule and it is already precise enough to implement:
if the target reps were reached on at least two sets out of three, or three out of
four, the load goes up next time; otherwise it stays. What the app adds is the
arithmetic he does in his head, with two constraints:

- **The step has to fit the equipment.** Real loads in the log are 31.3, 52.3,
  68.3, 6.25 — machine stacks and dumbbell racks, not round numbers. Suggesting
  "+2.5 kg" on a machine that moves in steps of 3.5 is noise. The step is not a
  field of the exercise (D64): it is chosen each time, on equipment that differs
  from one gym to the next, so a suggestion has to take it from the person's own
  loads on that exercise, or say only which way to go. Which of the two is
  decided with the suggestions.
- **A suggestion is shown, never written.** It fills a placeholder; the person
  decides. The rule above is his heuristic, and the feeling of the day beats it.

## Deliberately not modeled yet

Machines and their leverage, body measurements and weigh-ins, structured
running data (heart rate zones, pace per kilometer, cadence, stride — they come
from a watch, and typing them by hand is a habit nobody keeps), progress photos,
per-profile feature flags. Each is recorded in `docs/decisions.md` with the
reason.

## Open questions

- **How the log is navigated** — a calendar, weekly pages, or something else. It
  depends on what the logging screen looks like, and that does not exist yet.
- **Whether a set ever needs different loads on the two sides.** Two rows cover it
  today; if it turns out to be common, it becomes a field.
- **Whether an exercise's load mode can still change once other people's sets
  use it.** Its author may change it (D64), and that rewrites the load of every
  set logged against it — D27 accepts the same for a muscle's weight, as the
  correction of an attribution. Decided with sessions, when sets exist.
