"""Rosé Pine colour theme for Junefeed.

Textual does not ship a Rosé Pine theme, so it is defined here.
Palette reference: https://rosepinetheme.com/palette/ (main variant).

Besides Textual's standard theme colours, the theme defines app-specific
colour roles (e.g. `$entry-read`) that junefeed.tcss refers to. Every role
must also have a fallback in VARIABLE_DEFAULTS, used when another theme is
active, or the stylesheet fails to parse.
"""

from textual.theme import Theme

# Rosé Pine (main) palette.
BASE = '#191724'
SURFACE = '#1f1d2e'
OVERLAY = '#26233a'
MUTED = '#6e6a86'
SUBTLE = '#908caa'
TEXT = '#e0def4'
LOVE = '#eb6f92'
GOLD = '#f6c177'
ROSE = '#ebbcba'
PINE = '#31748f'
FOAM = '#9ccfd8'
IRIS = '#c4a7e7'
HIGHLIGHT_LOW = '#21202e'
HIGHLIGHT_MED = '#403d52'
HIGHLIGHT_HIGH = '#524f67'

# App-specific colour roles, referenced as `$<name>` in junefeed.tcss.
ROLES = {
    'hint': SUBTLE,  # Empty-list messages and other secondary text.
    'entry-feed': SUBTLE,  # Feed name column in the entry list.
    'entry-unread': TEXT,
    'entry-read': MUTED,
    'entry-highlight': GOLD,  # Highlighted unread entry.
    'entry-highlight-read': ROSE,  # Highlighted read entry.
    'article-title': LOVE,
    'article-link': IRIS,
    'feed-name': PINE,  # Feed list screen.
}

# Textual cannot resolve one variable from another here, so fallbacks are
# fixed colours. Using the Rosé Pine values keeps other themes readable.
VARIABLE_DEFAULTS = dict(ROLES)

ROSE_PINE = Theme(
    name='rose-pine',
    primary=IRIS,
    secondary=PINE,
    accent=ROSE,
    warning=GOLD,
    error=LOVE,
    success=FOAM,
    foreground=TEXT,
    background=BASE,
    surface=SURFACE,
    panel=OVERLAY,
    dark=True,
    variables={
        **ROLES,
        'block-cursor-background': HIGHLIGHT_MED,
        'block-cursor-blurred-background': HIGHLIGHT_LOW,
        'block-hover-background': HIGHLIGHT_LOW,
        'footer-key-foreground': IRIS,
        'scrollbar': HIGHLIGHT_MED,
        'scrollbar-hover': HIGHLIGHT_HIGH,
    },
)
