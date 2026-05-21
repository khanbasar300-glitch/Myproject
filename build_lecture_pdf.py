"""Generate ``pediatric_seizures_lecture.pdf`` from the English translation
of a Persian pediatric-neurology lecture on seizures and epilepsy in
children.

Layout requirements (per the user spec):

* A4 page size with 2 cm margins on every side.
* Tables use ``Paragraph`` objects in every cell so that ``<br/>`` line
  breaks render correctly.
* Every table cell uses 8 pt of padding on all four sides and a leading
  of 14 pt for its paragraph style.
* Each table's column widths sum *exactly* to the usable width
  (A4 width - 2 * 2 cm = 481.8897637795276 pt).

Run with::

    python build_lecture_pdf.py

If Pillow is unavailable on the host (as in the build sandbox), put the
``pil_stub`` directory on ``PYTHONPATH`` so reportlab's top-level
``from PIL import Image`` can succeed; we only generate text/tables, so
no real image library is needed.
"""

from __future__ import annotations

import os
import sys

# Allow running without Pillow by vendoring a tiny stub package.
_STUB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pil_stub")
if os.path.isdir(_STUB) and _STUB not in sys.path:
    sys.path.insert(0, _STUB)

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# ---------------------------------------------------------------------------
# Page geometry
# ---------------------------------------------------------------------------

PAGE_W, PAGE_H = A4
MARGIN = 2 * cm
USABLE_W = PAGE_W - 2 * MARGIN  # 481.8897637795276 pt -> 481.89 pt
assert abs(USABLE_W - 481.8897637795276) < 1e-9, USABLE_W

CELL_PADDING = 8  # pt, on all four sides of every table cell
CELL_LEADING = 14  # pt, paragraph leading inside every table cell


# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------

_base = getSampleStyleSheet()

TITLE_STYLE = ParagraphStyle(
    "DocTitle",
    parent=_base["Title"],
    fontName="Helvetica-Bold",
    fontSize=20,
    leading=24,
    alignment=TA_LEFT,
    spaceAfter=6,
)
SUBTITLE_STYLE = ParagraphStyle(
    "DocSubtitle",
    parent=_base["Normal"],
    fontName="Helvetica-Oblique",
    fontSize=11,
    leading=14,
    textColor=colors.HexColor("#444444"),
    spaceAfter=18,
)
H1 = ParagraphStyle(
    "H1",
    parent=_base["Heading1"],
    fontName="Helvetica-Bold",
    fontSize=15,
    leading=19,
    spaceBefore=14,
    spaceAfter=6,
    textColor=colors.HexColor("#1f3a5f"),
)
H2 = ParagraphStyle(
    "H2",
    parent=_base["Heading2"],
    fontName="Helvetica-Bold",
    fontSize=12,
    leading=16,
    spaceBefore=8,
    spaceAfter=4,
    textColor=colors.HexColor("#2c5282"),
)
BODY = ParagraphStyle(
    "Body",
    parent=_base["BodyText"],
    fontName="Helvetica",
    fontSize=10.5,
    leading=14,
    alignment=TA_JUSTIFY,
    spaceAfter=6,
)
QUOTE = ParagraphStyle(
    "Quote",
    parent=BODY,
    leftIndent=14,
    rightIndent=8,
    fontName="Helvetica-Oblique",
    textColor=colors.HexColor("#333333"),
    spaceBefore=2,
    spaceAfter=6,
)
BULLET = ParagraphStyle(
    "Bullet",
    parent=BODY,
    leftIndent=16,
    bulletIndent=4,
    spaceAfter=2,
)

# Cell paragraph styles (must use the required 14pt leading).
CELL_BODY = ParagraphStyle(
    "CellBody",
    parent=_base["Normal"],
    fontName="Helvetica",
    fontSize=10,
    leading=CELL_LEADING,
    alignment=TA_LEFT,
)
CELL_HEAD = ParagraphStyle(
    "CellHead",
    parent=CELL_BODY,
    fontName="Helvetica-Bold",
    textColor=colors.whitesmoke,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def p(text: str, style: ParagraphStyle = BODY) -> Paragraph:
    """Convenience wrapper to build a Paragraph."""
    return Paragraph(text, style)


def bullets(items):
    """Return a list of bullet paragraphs."""
    return [Paragraph(f"&bull;&nbsp;&nbsp;{item}", BULLET) for item in items]


def make_table(header, rows, col_weights):
    """Build a Table whose column widths sum *exactly* to ``USABLE_W``.

    ``col_weights`` is a list of positive numbers; widths are the weights
    rescaled so they total ``USABLE_W``. Every cell is a ``Paragraph`` so
    that ``<br/>`` line breaks render. Padding is 8 pt on all sides.
    """
    total = float(sum(col_weights))
    widths = [w / total * USABLE_W for w in col_weights]
    # Correct any floating-point drift so the widths sum to USABLE_W exactly.
    drift = USABLE_W - sum(widths)
    widths[-1] += drift
    assert abs(sum(widths) - USABLE_W) < 1e-6, sum(widths)

    head_row = [Paragraph(c, CELL_HEAD) for c in header]
    body_rows = [[Paragraph(c, CELL_BODY) for c in r] for r in rows]
    data = [head_row] + body_rows

    style = TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3a5f")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#888888")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), CELL_PADDING),
            ("RIGHTPADDING", (0, 0), (-1, -1), CELL_PADDING),
            ("TOPPADDING", (0, 0), (-1, -1), CELL_PADDING),
            ("BOTTOMPADDING", (0, 0), (-1, -1), CELL_PADDING),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.whitesmoke, colors.HexColor("#eef2f7")]),
        ]
    )
    return Table(data, colWidths=widths, style=style, repeatRows=1)


# ---------------------------------------------------------------------------
# Document content (English translation, organised into subtopics)
# ---------------------------------------------------------------------------


def build_story():
    s = []

    # ---- Title -------------------------------------------------------------
    s.append(p("Seizures and Epilepsy in Infants and Children", TITLE_STYLE))
    s.append(
        p(
            "Word-for-word English translation of a Persian lecture by "
            "Dr. Inlu, Pediatric Neurology Fellow. Includes the speaker's "
            "asides, student interactions and informal remarks, organised "
            "into clear subtopics.",
            SUBTITLE_STYLE,
        )
    )

    # ---- 0. Pre-lecture chatter -------------------------------------------
    s.append(p("0. Pre-lecture chatter (informal)", H1))
    s.append(
        p(
            "&ldquo;&hellip;so we don&rsquo;t take up your time any more.&rdquo; "
            "&ldquo;Wait &mdash; are you serious? Why did I look for it myself?&rdquo; "
            "&ldquo;You really searched and didn&rsquo;t find it? They told me we recorded "
            "it and took it away. Imagine &mdash; he didn&rsquo;t even mention there was a "
            "lesson, between you and me.&rdquo; &ldquo;Oh, by God, we already said all "
            "this before.&rdquo; &ldquo;All right &mdash; in the name of God, the Most "
            "Gracious, the Most Merciful.&rdquo; &ldquo;Let&rsquo;s go through the exam "
            "questions together.&rdquo;",
            QUOTE,
        )
    )

    # ---- 1. Speaker introduction ------------------------------------------
    s.append(p("1. Speaker introduction", H1))
    s.append(
        p(
            "&ldquo;OK, let&rsquo;s look at the exam questions. Well &mdash; in the "
            "name of God, the Most Gracious, the Most Merciful. I am Dr. Inlu, "
            "fellowship-trained in pediatric neurology, at your service. The "
            "topic is seizures in infants and children. For the neonate we have a "
            "separate lecture and the discussion there is somewhat different; "
            "today our focus is more on the older infant and the child &mdash; "
            "rather than the patient who, for example, just feels frightened, "
            "anxious or has a similar state.&rdquo;",
            QUOTE,
        )
    )

    # ---- 2. Definitions ----------------------------------------------------
    s.append(p("2. Definitions: seizure vs. epilepsy", H1))
    s.append(
        p(
            "We have another word called &lsquo;epilepsy&rsquo;. What is the "
            "difference between epilepsy and seizure? It is that the seizure "
            "must <b>recur with an interval of more than 24 hours</b> and have "
            "<b>no acute cause</b>. If a patient seizes ten times in a single "
            "day we still do not call him epileptic. But if a patient seizes "
            "today, then 24 hours later seizes again, and the cause is not "
            "fever, not meningitis, not a low blood sugar &mdash; in other "
            "words it is <i>unprovoked</i> &mdash; we say the patient has "
            "epilepsy."
        )
    )
    s.append(
        p(
            "Or the patient may have seized only once but the EEG, or the "
            "semiology of the spell, tells us we are dealing with epilepsy "
            "or with a specific epileptic syndrome &mdash; we also call that "
            "epilepsy. We&rsquo;ll move on; this is just terminology, but "
            "when you enter the topic you must be familiar with these "
            "terms."
        )
    )

    # ---- 3. ILAE classification -------------------------------------------
    s.append(p("3. ILAE classification (terminology aside)", H1))
    s.append(
        p(
            "There is an international society called the ILAE &mdash; "
            "<i>International League Against Epilepsy</i> &mdash; that every "
            "few years issues a classification: generalised, focal, etc. I "
            "honestly don&rsquo;t pay much attention to their reshuffles &mdash; "
            "they put out yet another one in 2024. What your reference book "
            "<i>Essentials</i> uses, and what we&rsquo;ll use today, divides "
            "seizures into <b>focal</b>, <b>generalised</b>, and <b>unknown "
            "onset</b>."
        )
    )

    # Classification table
    s.append(p("Focal vs. generalised &mdash; quick comparison", H2))
    s.append(
        make_table(
            header=["Aspect", "Focal seizure", "Generalised seizure"],
            rows=[
                [
                    "Electrophysiology",
                    "Abnormal electrical activity arises from <b>one</b> area "
                    "of the brain. May propagate to the whole brain "
                    "(<i>secondary generalisation</i>) or stay local.",
                    "Both cortices depolarise <b>simultaneously</b> from the "
                    "very start.",
                ],
                [
                    "EEG appearance",
                    "Focal epileptiform discharges over a region.",
                    "Generalised epileptiform discharges across both "
                    "hemispheres.",
                ],
                [
                    "Clinical onset",
                    "Begins from one place &mdash; e.g. one hand starts "
                    "shaking, head/eye deviation to one side, then the body "
                    "may follow.",
                    "From the very beginning the patient loses awareness, "
                    "eyes roll up, the entire body shakes "
                    "(<i>generalised tonic&ndash;clonic</i>), or the patient "
                    "suddenly stares blankly (<i>non-motor &mdash; absence</i>).",
                ],
                [
                    "Workup implication",
                    "Description matters; usually warrants <b>MRI</b> to look "
                    "for a structural lesion.",
                    "Often does <b>not</b> need imaging if the syndrome is "
                    "classic (e.g. childhood absence, JME).",
                ],
            ],
            col_weights=[1.0, 2.0, 2.0],
        )
    )
    s.append(Spacer(1, 8))
    s.append(
        p(
            "Approximately 60% of seizures are focal-onset (older textbooks "
            "said 40%) &mdash; the proportion has been revised upward."
        )
    )

    # ---- 4. Motor seizure types -------------------------------------------
    s.append(p("4. Motor seizure types", H1))
    s.append(
        make_table(
            header=["Type", "Description (verbatim explanation)"],
            rows=[
                [
                    "Tonic",
                    "&ldquo;The patient suddenly stiffens like this &mdash; goes "
                    "rigid like a skewer.&rdquo;",
                ],
                [
                    "Myoclonic",
                    "&ldquo;Jerks &mdash; keeps jumping like this.&rdquo;",
                ],
                [
                    "Clonic",
                    "&ldquo;Like clonus &mdash; you see a high frequency of "
                    "movements but the amplitude is small.&rdquo;",
                ],
                [
                    "Atonic",
                    "&ldquo;The patient goes flaccid &mdash; loses tone.&rdquo;",
                ],
                [
                    "Mixed",
                    "A single patient can combine several types &mdash; tonic, "
                    "myoclonic and atonic together.",
                ],
            ],
            col_weights=[1.0, 3.0],
        )
    )
    s.append(Spacer(1, 6))
    s.append(
        p(
            "The <b>description of the spell</b> matters: from the parent or "
            "any witness we must extract &mdash; what was the spell like, "
            "where did it start, what happened first, was there an aura, what "
            "was the patient feeling beforehand? Then the description of the "
            "ictus itself, and finally what happened <i>after</i> the spell."
        )
    )

    # ---- 5. Approach to a 'spell' -----------------------------------------
    s.append(p("5. Approach to a patient with a &ldquo;spell&rdquo;", H1))
    s.append(
        p(
            "A patient comes to us with an abnormal movement. <b>Not every "
            "abnormal movement is a seizure.</b> Our reasoning therefore "
            "proceeds in four steps:"
        )
    )
    s.extend(
        bullets(
            [
                "<b>Was this spell actually a seizure?</b> Use the family&rsquo;s "
                "account, or any phone-video, to decide.",
                "<b>Is this epilepsy?</b> Has the patient had &ge;2 events more "
                "than 24 h apart, with no acute cause?",
                "<b>What kind of epilepsy?</b> Focal, generalised, syndromic?",
                "<b>What is the etiology?</b> &mdash; this drives management.",
            ]
        )
    )

    # ---- 6. Etiology -------------------------------------------------------
    s.append(p("6. Etiology of seizures and epilepsy", H1))
    s.append(
        make_table(
            header=["Category", "Examples / notes"],
            rows=[
                [
                    "Structural",
                    "The brain structure is abnormal.<br/>"
                    "&bull; <b>Congenital:</b> CNS anomaly.<br/>"
                    "&bull; <b>Acquired:</b> stroke, mass / tumour, "
                    "post-traumatic lesion, post-resection cavity.",
                ],
                [
                    "Genetic",
                    "Many epilepsies &mdash; especially refractory ones &mdash; turn "
                    "out to be genetic. Channelopathies of <b>Na<sup>+</sup>, "
                    "Cl<sup>-</sup>, K<sup>+</sup>, Ca<sup>2+</sup></b> are "
                    "common culprits.",
                ],
                [
                    "Infectious",
                    "May cause an <i>acute symptomatic</i> seizure or, via "
                    "sequelae, ongoing epilepsy.<br/>Example: a child with "
                    "herpes encephalitis recovers but is still seizing 1&ndash;"
                    "2 years later &mdash; that is post-infectious epilepsy.",
                ],
                [
                    "Metabolic",
                    "Acute metabolic derangement, or an <i>inborn error of "
                    "metabolism</i> (e.g. PKU and other amino-acidopathies). "
                    "Both groups predispose to seizures and epilepsy.",
                ],
                [
                    "Immune",
                    "Autoimmune disease such as <b>lupus</b>; also "
                    "<b>autoimmune encephalitis</b> &mdash; a relatively new "
                    "entity in the neurology field.",
                ],
                [
                    "Unknown",
                    "Despite a full workup, no cause is identified.",
                ],
            ],
            col_weights=[1.0, 3.0],
        )
    )

    # ---- 7. Comorbidities --------------------------------------------------
    s.append(p("7. Comorbidities to look for", H1))
    s.append(
        p(
            "Alongside the seizure or epilepsy, what else does the patient "
            "have? Ask about:"
        )
    )
    s.extend(
        bullets(
            [
                "Mental retardation / intellectual disability",
                "ADHD",
                "Autism spectrum disorder",
                "Depression and other mood disorders (more common in "
                "epilepsy as a whole)",
            ]
        )
    )

    # ---- 8. Case 1 ---------------------------------------------------------
    s.append(p("8. Case 1 &mdash; 13-year-old boy", H1))
    s.append(
        p(
            "&ldquo;A 13-year-old boy is brought to you with abnormal "
            "movements of the extremities, eyes rolling upward, hands and "
            "feet shaking, and impaired consciousness. What questions do you "
            "ask, doctor &mdash; whether the patient or the parents?&rdquo;",
            QUOTE,
        )
    )
    s.append(p("Student answers, with the lecturer&rsquo;s reactions:", H2))
    s.extend(
        bullets(
            [
                "&ldquo;Has there been a previous attack?&rdquo; &mdash; <i>So whether "
                "the same kind of spell has happened before.</i>",
                "&ldquo;Family history.&rdquo; &mdash; <i>Family history, yes.</i>",
                "&ldquo;A description from the patient himself.&rdquo; &mdash; "
                "<i>Bravo &mdash; what was the spell like, before, after, in what "
                "state was the patient, what was he doing, was he asleep or "
                "awake?</i>",
                "&ldquo;Duration.&rdquo; &mdash; <i>Yes.</i>",
                "&ldquo;Associated symptoms &mdash; did he have a fever?&rdquo; &mdash; "
                "<i>Yes.</i>",
                "&ldquo;Drugs?&rdquo; &mdash; <i>Bravo &mdash; did he use a particular "
                "drug, because drugs can cause seizures.</i>",
                "&ldquo;Vaccinations he has had.&rdquo; &mdash; <i>History of "
                "vaccination, yes.</i>",
                "&ldquo;Did it stop on its own?&rdquo; &mdash; <i>Yes.</i>",
                "&ldquo;History of trauma, etc., is important.&rdquo;",
            ]
        )
    )

    # ---- 9. History taking -------------------------------------------------
    s.append(p("9. Taking the history of a seizure", H1))
    s.append(
        p(
            "First, <b>a thorough history</b>. The setting in which the spell "
            "happened is critical &mdash; for example:"
        )
    )
    s.extend(
        bullets(
            [
                "A child was playing football, fell during heavy exercise and "
                "his lips foamed &mdash; suspect a <b>cardiac arrhythmia</b>, "
                "leading to hypoxia, then seizure.",
                "A patient went to the lab for a blood draw, stood up and "
                "stiffened &mdash; that is <b>syncope</b>, not seizure.",
            ]
        )
    )
    s.append(p("Structured history checklist:", H2))
    s.extend(
        bullets(
            [
                "<b>Pre-ictal</b> setting and aura",
                "<b>Ictal</b> description (semiology, side, duration)",
                "<b>Post-ictal</b> state",
                "Trauma history",
                "Drug and toxin exposure",
                "Past medical history",
                "Developmental history",
                "Family history",
            ]
        )
    )

    # ---- 10. Physical exam -------------------------------------------------
    s.append(p("10. Physical examination of a seizing child", H1))
    s.append(
        p(
            "A pearl from the lecturer: &ldquo;General appearance &mdash; in "
            "medicine in general, people really don&rsquo;t pay enough "
            "attention to general appearance, but it is extremely "
            "important.&rdquo; And: &ldquo;<i>Bani Adam a&lsquo;za-ye yekdigar-"
            "and</i> &mdash; the children of Adam are members of one another. "
            "All organs of the body are connected. So even though the patient "
            "is neurological, you must examine everywhere &mdash; though the "
            "focus stays on the nervous system. A single skin patch on this "
            "child could change the diagnosis completely.&rdquo;"
        )
    )
    s.append(
        make_table(
            header=["What to examine", "Why it matters"],
            rows=[
                [
                    "General appearance",
                    "Many seizing children have a <b>syndrome</b>: small or "
                    "large head, dysmorphic features &mdash; the face itself is "
                    "diagnostic.",
                ],
                [
                    "Head circumference and fontanelle",
                    "In infants: is the fontanelle open or closed? What size? "
                    "Is it bulging?",
                ],
                [
                    "Vital signs",
                    "Blood pressure, pulse rate and especially temperature "
                    "&mdash; very important.",
                ],
                [
                    "Eyes / fundus",
                    "Fundoscopy and overall eye exam are very important.",
                ],
                [
                    "Skin",
                    "Look for <b>neurocutaneous</b> markers (next section) "
                    "&mdash; sometimes worth ten genetic tests and an MRI.",
                ],
                [
                    "Hepatosplenomegaly",
                    "Clue to storage disease and other systemic causes.",
                ],
                [
                    "Cardiovascular",
                    "Some &ldquo;seizures&rdquo; are <b>cardiogenic</b> &mdash; "
                    "much more dangerous than cerebral seizures and can kill "
                    "the patient.",
                ],
                [
                    "Neurological exam",
                    "Performed last but in detail.",
                ],
            ],
            col_weights=[1.0, 2.2],
        )
    )

    # ---- 11. Skin findings -------------------------------------------------
    s.append(p("11. Skin findings &mdash; neurocutaneous syndromes", H1))
    s.append(
        p(
            "Skin examination in a child with seizures or any neurological "
            "complaint can be enormously high-yield. Always at least <i>ask</i> "
            "the parents whether they have noticed any spot or marking on "
            "the child &mdash; spots themselves are harmless, but in a child "
            "with a neurological complaint they may be diagnostic."
        )
    )
    s.append(
        make_table(
            header=["Finding", "Suggested diagnosis"],
            rows=[
                [
                    "Caf&eacute;-au-lait spots",
                    "<b>Neurofibromatosis</b> (NF1).",
                ],
                [
                    "&ge;3 fleshy nevi (cutaneous neurofibromas)",
                    "Highly suggestive of <b>neurofibromatosis</b>.",
                ],
                [
                    "Sebaceous adenomas (small acne-like bumps with a red top "
                    "on the face)",
                    "<b>Tuberous sclerosis</b> &mdash; the lecturer described "
                    "&ldquo;these little wart-like lesions, the tip is red&rdquo;.",
                ],
                [
                    "&ge;3 hypopigmented (&ldquo;ash-leaf&rdquo;) macules",
                    "<b>Tuberous sclerosis</b>. The lecturer recalled a recent "
                    "patient admitted as a febrile seizure who had several of "
                    "these macules.",
                ],
                [
                    "Capillary haemangioma on the face + congenital glaucoma "
                    "(very large eye)",
                    "<b>Sturge&ndash;Weber syndrome</b> &mdash; presents with "
                    "<i>focal seizures in the neonatal period</i>.",
                ],
            ],
            col_weights=[1.0, 1.5],
        )
    )

    # ---- 12. Investigations ------------------------------------------------
    s.append(p("12. Investigations", H1))
    s.append(
        p(
            "After a careful history and exam: simple metabolic labs first "
            "(glucose, calcium, phosphorus). If those are unremarkable and "
            "the patient was <b>unprovoked</b> (no fever), proceed to <b>EEG "
            "and imaging</b>."
        )
    )
    s.extend(
        bullets(
            [
                "<b>EEG</b> records the brain&rsquo;s electrical activity. "
                "Epileptiform discharges support starting an antiepileptic "
                "drug even after a single clinical event. EEG can also tell "
                "us the seizure type (e.g. absence, juvenile myoclonic), "
                "which changes the drug choice.",
                "<b>Long-term / video EEG</b> when standard EEG is unhelpful "
                "but suspicion remains.",
                "<b>MRI</b> is the imaging modality of choice &mdash; better "
                "resolution and shows CNS anomalies.",
                "<b>CT</b> still has a role in the emergency setting.",
                "<b>LP</b> only when CNS infection / inflammation is "
                "suspected.",
                "Metabolic workup is reserved for selected patients &mdash; "
                "not the general practitioner&rsquo;s first-line investigation.",
            ]
        )
    )

    # ---- 13. Case 2 - febrile seizure -------------------------------------
    s.append(p("13. Case 2 &mdash; 3-year-old girl with fever and a generalised "
               "tonic&ndash;clonic seizure", H1))
    s.append(
        p(
            "&ldquo;What is your diagnosis, doctor? What differentials do you "
            "raise?&rdquo; &mdash; the answer the lecturer is fishing for: "
            "<b>febrile seizure</b>, the commonest cause of fever-plus-"
            "seizure in children. But not every patient with fever and "
            "seizure has a febrile seizure: a known epileptic might seize "
            "with fever, the glucose might be low, there might be CNS "
            "infection.",
            QUOTE,
        )
    )
    s.append(p("13.1 Definition / criteria of a febrile seizure", H2))
    s.extend(
        bullets(
            [
                "<b>Age</b> 6 months &ndash; 5 years (some references accept "
                "older than 1 month).",
                "<b>Fever</b> is present.",
                "<b>No prior febrile seizure</b> required by the strict "
                "definition (note: the student initially said this and the "
                "lecturer corrected the criteria to follow).",
                "<b>No prior afebrile seizure</b> &mdash; if the child has "
                "ever seized without fever, this episode is no longer a "
                "febrile seizure.",
                "<b>No acute cause</b> other than fever &mdash; CNS infection "
                "and inflammation must be excluded.",
            ]
        )
    )
    s.append(p("13.2 Simple vs. complex febrile seizure", H2))
    s.append(
        make_table(
            header=["Feature", "Simple", "Complex"],
            rows=[
                ["Duration", "&lt; 10 minutes", "&ge; 10 minutes"],
                [
                    "Number in 24 h",
                    "One",
                    "More than one in the same illness",
                ],
                ["Type", "Generalised", "<b>Focal</b> features"],
                [
                    "Development",
                    "Normal neurodevelopment",
                    "Neurodevelopmental delay present",
                ],
                [
                    "Prognosis",
                    "Like the normal population &mdash; <b>not</b> a risk "
                    "factor for later epilepsy",
                    "<b>Risk factor</b> for later afebrile seizures / "
                    "epilepsy",
                ],
            ],
            col_weights=[1.0, 1.5, 1.5],
        )
    )
    s.append(p("13.3 Workup in suspected febrile seizure", H2))
    s.extend(
        bullets(
            [
                "Same approach as any seizing child: <b>good history, good "
                "exam, glucose, calcium, phosphorus</b>.",
                "<b>LP</b> if the child is &lt; 12 months <i>and</i> this is "
                "the first febrile seizure &mdash; to rule out CNS infection / "
                "inflammation.",
                "<b>EEG</b> and <b>imaging</b> have essentially <b>no role</b> "
                "if the diagnosis of febrile seizure is correct &mdash; unless "
                "you are suspicious of encephalitis.",
            ]
        )
    )
    s.append(p("13.4 Treatment and family education", H2))
    s.extend(
        bullets(
            [
                "Antiepileptic drugs <i>do</i> reduce recurrence but are "
                "<b>not recommended</b> &mdash; their adverse effects are too "
                "high for this benign entity.",
                "Tell the family: 30&ndash;50% of children may have another "
                "febrile seizure. Nothing prevents the seizure once fever "
                "starts &mdash; the child often seizes the moment the fever is "
                "noticed.",
                "<b>Family education is the main intervention.</b>",
                "During the seizure: keep your composure, lay the child on "
                "his side, support the head, do <b>not</b> hold the limbs "
                "tightly, do <b>not</b> hit yourself or the child.",
                "<b>Do not</b> put your finger in the mouth or pry it open. "
                "If the mouth is not yet locked you may slip something soft "
                "between the teeth on one side; if it is already locked, do "
                "not force.",
                "<b>Do not</b> pour anything into the mouth during the spell.",
                "If prolonged: give a <b>rectal diazepam</b> suppository.",
                "After the spell, take the child to a doctor to find the "
                "cause of the fever.",
                "<b>The single most important task</b> in a febrile seizure: "
                "<b>find the cause of the fever</b> and exclude CNS infection "
                "/ inflammation.",
            ]
        )
    )
    s.append(
        p(
            "Student aside: <i>&ldquo;What about midazolam &mdash; isn&rsquo;t "
            "there an option?&rdquo;</i> Lecturer: <i>Yes, midazolam can be "
            "given. We don&rsquo;t have rectal diazepam ready everywhere, so "
            "intranasal midazolam can be used when the mouth is locked &mdash; "
            "you drip it into the nose.</i>",
            QUOTE,
        )
    )

    # ---- 14. Acute management of seizure in hospital ----------------------
    s.append(p("14. Acute seizure management &mdash; 8-year-old in your ER", H1))
    s.append(
        p(
            "&ldquo;An 8-year-old is brought to your ER. He is seizing in front "
            "of you. What do you do, doctor?&rdquo; &mdash; <i>Before</i> "
            "diazepam, <b>ABC</b>: a seizure is an emergency like any other.",
            QUOTE,
        )
    )
    s.extend(
        bullets(
            [
                "Open the airway, check breathing, listen for stridor.",
                "Pulse oximeter, give oxygen.",
                "Place an IV line if not already in.",
                "Send labs: glucose (preferably <b>fingerstick first</b>), "
                "toxicology if poisoning suspected, electrolytes, and a "
                "drug level if the patient is on antiepileptics.",
                "If hypoglycaemic &rarr; <b>give glucose first</b>. If "
                "normoglycaemic &rarr; first-line drug is a benzodiazepine.",
            ]
        )
    )
    s.append(p("14.1 Antiepileptic drug ladder (per Essentials)", H2))
    s.append(
        make_table(
            header=["Step", "Drug", "Dose / route", "Cautions"],
            rows=[
                [
                    "1st line",
                    "Lorazepam (textbook) &mdash; in Iran we use "
                    "<b>diazepam</b> or <b>midazolam</b>",
                    "Diazepam IV 0.2&ndash;0.3 mg/kg<br/>"
                    "Diazepam <b>rectal 0.5 mg/kg</b><br/>"
                    "Midazolam IM, sublingual or intranasal",
                    "<b>Give slowly</b> &mdash; not as a shot. Bolus BZD can "
                    "cause respiratory arrest in a hypoxic, seizing patient. "
                    "Don&rsquo;t panic if the seizure lasts a minute or a "
                    "minute and a half &mdash; nothing terrible happens.",
                ],
                [
                    "Repeat 1st line",
                    "Same BZD again at 5&ndash;10 minutes if seizure "
                    "continues",
                    "Same dose",
                    "Add a second-line agent at the same time.",
                ],
                [
                    "2nd line",
                    "<b>Phenytoin</b> &nbsp;|&nbsp; phenobarbital &nbsp;|&nbsp;"
                    " levetiracetam &nbsp;|&nbsp; valproate",
                    "Phenytoin loading: dilute in <b>normal saline only</b>; "
                    "infuse at <b>1 mg/kg/min</b> with cardiac monitoring.",
                    "Bolus phenytoin can cause cardiac arrest. Phenytoin in "
                    "dextrose precipitates and the line clogs. Write the "
                    "order properly &mdash; if a nurse pushes it and the "
                    "patient is harmed, you are responsible.",
                ],
            ],
            col_weights=[0.8, 1.4, 2.0, 1.5],
        )
    )
    s.append(p("14.2 Pearl &mdash; rectal diazepam without a suppository", H2))
    s.append(
        p(
            "If you are somewhere without rectal diazepam pre-prepared (the "
            "plastic-shaped, oily suppository like an acetaminophen one), "
            "improvise: draw IV diazepam from an ampoule into a 1 mL "
            "tuberculin syringe, <b>remove the needle</b>, insert the plastic "
            "tip 2&ndash;3 cm into the rectum, and push slowly. Then either "
            "leave it in for a moment or, on withdrawal, immediately squeeze "
            "the buttocks together so the drug stays inside. Any suppository "
            "must reach the <b>mucosa</b>, not lie on the skin, otherwise it "
            "melts and runs out and absorption fails."
        )
    )

    # ---- 15. Known epileptic with breakthrough seizure --------------------
    s.append(p("15. Why a known, controlled epileptic seizes again", H1))
    s.append(
        p(
            "If a child known with epilepsy was previously controlled and now "
            "seizes again, ask:"
        )
    )
    s.extend(
        bullets(
            [
                "Was a dose missed, increased, decreased, or skipped?",
                "Has the brand / manufacturer of the drug changed (different "
                "company &mdash; doses can effectively shift)?",
                "Is the patient acutely ill / infected?",
                "Has any new medication caused a <b>drug interaction</b>?",
                "Is the underlying disease <b>progressive</b>?",
                "<b>Was the diagnosis correct?</b> Maybe the patient never "
                "had seizures, or the seizure type was misclassified and the "
                "wrong drug was prescribed.",
            ]
        )
    )

    # ---- 16. Case 3 -- breath-holding spells ------------------------------
    s.append(p("16. Case 3 &mdash; 11-month-old with &ldquo;cyanotic spells&rdquo;",
               H1))
    s.append(
        p(
            "&ldquo;An 11-month-old is brought in. Parents say the child "
            "suddenly arches up, lips turn blue, throws back, body goes limp, "
            "and this has happened several times &mdash; and always with "
            "crying. What do you think?&rdquo;",
            QUOTE,
        )
    )
    s.append(
        p(
            "Diagnosis: <b>breath-holding spell</b> (in colloquial Persian: "
            "<i>qash-rise / tase</i>; mothers will recognise this from your "
            "own infancies). Looks very like a seizure but is not."
        )
    )

    # ---- 17. Differential diagnoses of seizure ----------------------------
    s.append(p("17. Differential diagnosis of a seizure", H1))
    s.append(
        make_table(
            header=["Mimic", "Distinguishing features"],
            rows=[
                [
                    "Breath-holding spells",
                    "<b>Cyanotic</b> type (commonest) and <b>pallid</b> type. "
                    "Triggered by crying or pain.<br/>Underlying autonomic "
                    "dysfunction.<br/><b>Iron deficiency exaggerates</b> the "
                    "spells &rarr; treat with iron; <b>piracetam</b> may "
                    "help.<br/>Severe and especially <i>pallid</i> spells: "
                    "evaluate the heart.",
                ],
                [
                    "Sleep disorders",
                    "Movements, jumps, sleep-walking, sleep-talking.",
                ],
                [
                    "Syncope",
                    "Fall after standing, blood draw, exertion &mdash; "
                    "vasovagal.",
                ],
                ["Migraine", "Episodic; aura and headache."],
                ["TIA", "Transient focal deficit."],
                [
                    "Tics",
                    "<b>Voluntary</b> &mdash; suppressible. Disappear in "
                    "sleep; worsen with stress; mostly head and face.",
                ],
                ["Psychogenic non-epileptic spells", "Stress-related."],
            ],
            col_weights=[1.0, 2.5],
        )
    )

    # ---- 18. Absence seizures ---------------------------------------------
    s.append(p("18. Absence seizures (childhood absence epilepsy / petit mal)", H1))
    s.extend(
        bullets(
            [
                "Patient stares blankly for a brief moment &mdash; teachers "
                "often pick this up first (&ldquo;he was talking, then "
                "vacant for a moment&rdquo;).",
                "May or may not be accompanied by eyelid blinks &mdash; "
                "blinking is not obligatory.",
                "Bedside test: ask the child to blow on a tissue or pinwheel "
                "for 3&ndash;5 minutes (hyperventilation). The lecturer "
                "recalled a recent patient in whom this provoked a typical "
                "absence at the bedside.",
                "EEG hallmark: <b>3 Hz spike-and-wave</b> (three cycles per "
                "second).",
                "<b>No imaging needed</b> &mdash; no glucose, no fancy labs. "
                "EEG plus hyperventilation seals the diagnosis.",
                "Treatment: <b>ethosuximide</b> if the patient has only "
                "absences; <b>valproate</b> if generalised tonic&ndash;clonic "
                "seizures coexist.",
                "Although seizures are short, they are dangerous: the patient "
                "can walk into a wall, or, behind a steering wheel, kill "
                "himself and others &mdash; consciousness is lost.",
                "Student question: &ldquo;Is it treatable, professor?&rdquo; "
                "&mdash; <i>Yes, it usually responds well to medication.</i>",
            ]
        )
    )

    # ---- 19. Focal seizure with aura -- video case ------------------------
    s.append(p("19. Focal seizure with aura (video case)", H1))
    s.extend(
        bullets(
            [
                "&ldquo;The patient has an aura &mdash; a gastrointestinal "
                "aura. He&rsquo;s holding a tissue in front of his mouth "
                "because he feels he&rsquo;s going to vomit.&rdquo;",
                "Then his head turns, and clonic movements begin in the "
                "limbs &mdash; especially the <b>left hand</b>, more than the "
                "right.",
                "Throughout the seizure he is <b>not aware</b>.",
                "Such a focal seizure with impaired awareness <b>must</b> "
                "have an MRI &mdash; we are looking for a structural "
                "pathology.",
                "EEG may be abnormal in only one third of these patients; "
                "a normal EEG does <b>not</b> rule out epilepsy.",
                "Rebalanced figures (used to be 40% / 60%): now ~60% of "
                "seizures are focal-onset.",
            ]
        )
    )

    # ---- 20. Infantile / epileptic spasms ---------------------------------
    s.append(p("20. Infantile / epileptic spasms", H1))
    s.extend(
        bullets(
            [
                "The same girl with the skin macules (tuberous sclerosis "
                "case) had a history at 3&ndash;4 months of brief "
                "&ldquo;startle-like&rdquo; episodes &mdash; she would "
                "appear frightened and jerk.",
                "These cluster: many in a row, each only a moment &mdash; "
                "but they are <b>bad</b> seizures with significant effects on "
                "the developing brain.",
                "Specific EEG: <b>hypsarrhythmia</b> &mdash; you should know "
                "the term; it is in your textbook.",
                "Causes: <b>tuberous sclerosis</b>, hypoxic-ischaemic injury, "
                "metabolic disease.",
            ]
        )
    )

    # ---- 21. Juvenile myoclonic epilepsy (JME) ----------------------------
    s.append(p("21. Juvenile myoclonic epilepsy (JME)", H1))
    s.extend(
        bullets(
            [
                "An adolescent or young adult, <b>cognitively normal</b>, "
                "presents with a generalised tonic&ndash;clonic seizure.",
                "Always ask about <b>morning jerks</b>: &ldquo;Don&rsquo;t "
                "you ever, in the morning when you wake up or during the "
                "day, suddenly drop something from your hand &mdash; your "
                "hand jerks?&rdquo; Many patients say yes &mdash; "
                "&ldquo;I&rsquo;ve had that for six months, I thought it "
                "was a tic.&rdquo; <b>Those jerks are seizures</b>, not "
                "tics.",
                "Sleep myoclonus on falling asleep is <b>not</b> the same "
                "and is not pathological &mdash; JME jerks happen in <b>"
                "wakefulness</b>.",
                "<b>Photosensitivity</b>: about one third of patients have "
                "their first attack triggered by flashing light &mdash; in "
                "front of TV, video games, disco strobes; the lecturer "
                "recalled a patient brought after seizing under disco "
                "lighting at a wedding.",
                "EEG: <b>3&ndash;6 Hz spike-and-wave</b> (vs 3 Hz of "
                "absence).",
                "If history and EEG are typical &mdash; <b>no imaging</b> "
                "needed.",
                "Excellent response to a single drug, but treatment is "
                "<b>lifelong</b> &mdash; that is the catch.",
                "These patients are otherwise normal: medical students, "
                "engineers, today doctors and engineers themselves, married "
                "with children &mdash; on long-term antiepileptics and well.",
                "Mood disorders are an over-represented comorbidity in "
                "epilepsy in general.",
            ]
        )
    )

    # ---- 22. Closing -------------------------------------------------------
    s.append(p("22. Closing", H1))
    s.append(
        p(
            "&ldquo;That&rsquo;s the end of my talk. If there are any "
            "questions&hellip;&rdquo;",
            QUOTE,
        )
    )

    return s


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------


def main(out_path: str = "pediatric_seizures_lecture.pdf") -> str:
    doc = SimpleDocTemplate(
        out_path,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=MARGIN,
        title="Seizures and Epilepsy in Infants and Children",
        author="Dr. Inlu (Pediatric Neurology Fellow)",
    )
    doc.build(build_story())
    return out_path


if __name__ == "__main__":
    out = main()
    print(f"Wrote: {out}")
