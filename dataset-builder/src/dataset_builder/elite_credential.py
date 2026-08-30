"""
Elite credential lookup tables.

PROVISIONAL — edition span not yet pre-registered. Verify against source
before treating as final. See vault note:
"Elite Credential Flag - Lookup Table Construction"
"""

RANKING_SOURCE = "US News National Universities / Best Law Schools"
EDITIONS_SPAN = None  # TODO: pre-register, e.g. "2021-2026"

# Union of institutions appearing at/near the top 20 across recent editions.
ELITE_UNIVERSITIES = {
    "Princeton University",
    "Massachusetts Institute of Technology",
    "Harvard University",
    "Stanford University",
    "Yale University",
    "California Institute of Technology",
    "Duke University",
    "Johns Hopkins University",
    "Northwestern University",
    "University of Pennsylvania",
    "Cornell University",
    "University of Chicago",
    "Columbia University",
    "Brown University",
    "Dartmouth College",
    "University of California, Berkeley",
    "University of California, Los Angeles",
    "Rice University",
    "Vanderbilt University",
    "University of Notre Dame",
    "University of Michigan",
    "Carnegie Mellon University",
    "Washington University in St. Louis",
    "Emory University",
    "Georgetown University",
    "University of Virginia",
    "University of Southern California",
    "New York University",
    "University of North Carolina at Chapel Hill",
}

# T14 (stable) plus the usual 15-20 occupants.
ELITE_LAW_SCHOOLS = {
    "Yale University",
    "Stanford University",
    "Harvard University",
    "University of Chicago",
    "Columbia University",
    "New York University",
    "University of Pennsylvania",
    "University of Virginia",
    "University of Michigan",
    "University of California, Berkeley",
    "Duke University",
    "Northwestern University",
    "Cornell University",
    "Georgetown University",
    "University of California, Los Angeles",
    "University of Texas at Austin",
    "Vanderbilt University",
    "Washington University in St. Louis",
    "University of Southern California",
    "University of Minnesota",
}

# alias -> canonical. Grows as unmatched strings surface in review.
# Non-elite Michigan schools included so they resolve to False
# rather than clogging the review queue.
ALIASES = {
    # University of Michigan variants (the modal institution in this dataset)
    "u. of m.": "University of Michigan",
    "u of m": "University of Michigan",
    "um": "University of Michigan",
    "michigan": "University of Michigan",
    "university of michigan": "University of Michigan",
    "university of michigan, ann arbor": "University of Michigan",
    "university of michigan-ann arbor": "University of Michigan",
    "ann arbor": "University of Michigan",
    "michigan law school": "University of Michigan",
    "university of michigan law school": "University of Michigan",

    # Historical name changes
    "michigan state college": "Michigan State University",
    "michigan state normal college": "Eastern Michigan University",
    "wayne university": "Wayne State University",
    "detroit college of law": "Detroit College of Law",

    # Common non-elite Michigan institutions
    "msu": "Michigan State University",
    "michigan state": "Michigan State University",
    "michigan state university": "Michigan State University",
    "wayne state": "Wayne State University",
    "wayne state university": "Wayne State University",
    "western michigan university": "Western Michigan University",
    "eastern michigan university": "Eastern Michigan University",
    "central michigan university": "Central Michigan University",
    "ferris state college": "Ferris State University",

    # Elite-set variants
    "harvard": "Harvard University",
    "harvard law school": "Harvard University",
    "yale": "Yale University",
    "yale law school": "Yale University",
    "mit": "Massachusetts Institute of Technology",
    "columbia": "Columbia University",
    "cornell": "Cornell University",
    "notre dame": "University of Notre Dame",
    "georgetown": "Georgetown University",
    "northwestern": "Northwestern University",
    "penn": "University of Pennsylvania",
    "u. of chicago": "University of Chicago",
    "chicago": "University of Chicago",
    "berkeley": "University of California, Berkeley",
    "ucla": "University of California, Los Angeles",
    "nyu": "New York University",
}


def canonicalize(raw_name):
    """Return canonical name, or None if unmatched (-> review queue)."""
    if not raw_name:
        return None
    key = raw_name.strip().lower().rstrip(".,;")
    if key in ALIASES:
        return ALIASES[key]
    for canonical in ELITE_UNIVERSITIES | ELITE_LAW_SCHOOLS:
        if key == canonical.lower():
            return canonical
    return None


def elite_flags(raw_names):
    """
    raw_names: list of institution strings from extraction.
    Returns (is_elite_university, is_elite_law, unmatched).

    Flags are None when nothing matched AND something was unmatched --
    never silently False. Unknown != not-elite.
    """
    unmatched = []
    uni = law = False
    for raw in raw_names:
        canonical = canonicalize(raw)
        if canonical is None:
            unmatched.append(raw)
            continue
        if canonical in ELITE_UNIVERSITIES:
            uni = True
        if canonical in ELITE_LAW_SCHOOLS:
            law = True
    if not uni and not law and unmatched:
        return None, None, unmatched
    return uni, law, unmatched