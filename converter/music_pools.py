"""
Curated music pools for HimigTube — New Year 2027 Edition.

Only search queries are stored here. Real video IDs are always resolved live from
YouTube, so the feeds never point at hardcoded (and possibly dead) video IDs.
"""

# Fallback rails shown on the homepage when the visitor has no search history.
PH_FALLBACK_QUERIES = [
    "SB19 Gento official music video",
    "BINI Pantropiko official music video",
    "BINI Salamin Salamin official music video",
    "Ben&Ben Kapangyarihan official music video",
    "Cup of Joe Tingin official music video",
    "Zack Tabudlo Give Me Your Forever official music video",
]

GLOBAL_FALLBACK_QUERIES = [
    "Katy Perry Firework official music video",
    "ABBA Happy New Year official music video",
    "Kool & The Gang Celebration official music video",
    "Pharrell Williams Happy official music video",
    "Coldplay A Sky Full Of Stars official music video",
    "Avicii Wake Me Up official music video",
    "Lizzo Good As Hell official music video",
    "Whitney Houston I Wanna Dance With Somebody official music video",
]

DISCOVERY_PINOY = [
    {"artist": "SB19", "label": "SB19 🎆 (P-Pop Kings)", "query": "SB19 Bazinga official music video"},
    {"artist": "BINI", "label": "BINI ✨ (P-Pop Queens)", "query": "BINI Pantropiko official music video"},
    {"artist": "Ben&Ben", "label": "Ben&Ben 🌅 (Hopeful OPM)", "query": "Ben&Ben Kapangyarihan official music video"},
    {"artist": "Cup of Joe", "label": "Cup of Joe 🎶 (OPM Feels)", "query": "Cup of Joe Tingin official music video"},
    {"artist": "Zack Tabudlo", "label": "Zack Tabudlo 🎸 (OPM Anthem)", "query": "Zack Tabudlo Give Me Your Forever official music video"},
    {"artist": "December Avenue", "label": "December Avenue 💫 (OPM Hugot)", "query": "December Avenue Sa Ngalan Ng Pag-Ibig official music video"},
    {"artist": "Moira Dela Torre", "label": "Moira Dela Torre 💙 (OPM Ballad)", "query": "Moira Dela Torre Paubaya official music video"},
    {"artist": "Arthur Nery", "label": "Arthur Nery 🌙 (OPM R&B)", "query": "Arthur Nery Isa Lang official music video"},
]

DISCOVERY_GLOBAL = [
    {"artist": "Katy Perry", "label": "Katy Perry 🎆 (Firework)", "query": "Katy Perry Firework official music video"},
    {"artist": "ABBA", "label": "ABBA 🥂 (Happy New Year)", "query": "ABBA Happy New Year official music video"},
    {"artist": "Kool & The Gang", "label": "Kool & The Gang 🎉 (Celebration)", "query": "Kool & The Gang Celebration official music video"},
    {"artist": "Pharrell Williams", "label": "Pharrell Williams ☀️ (Happy)", "query": "Pharrell Williams Happy official music video"},
    {"artist": "Coldplay", "label": "Coldplay ⭐ (Sky Full Of Stars)", "query": "Coldplay A Sky Full Of Stars official music video"},
    {"artist": "Avicii", "label": "Avicii 🌍 (Wake Me Up)", "query": "Avicii Wake Me Up official music video"},
    {"artist": "Lizzo", "label": "Lizzo 💛 (Good As Hell)", "query": "Lizzo Good As Hell official music video"},
    {"artist": "Dua Lipa", "label": "Dua Lipa 🪩 (Dance The Night)", "query": "Dua Lipa Dance The Night official music video"},
    {"artist": "Alicia Keys", "label": "Alicia Keys 🔥 (Girl On Fire)", "query": "Alicia Keys Girl On Fire official music video"},
    {"artist": "Whitney Houston", "label": "Whitney Houston 💃 (Dance With Somebody)", "query": "Whitney Houston I Wanna Dance With Somebody official music video"},
]

# Spotify-style "Made For You" shelf. Keys: party / pinoy / fresh / hugot.
FYP_MOODS = {
    "party": "🎆 Countdown Party",
    "pinoy": "🇵🇭 Pinoy Pa-Party",
    "fresh": "🌅 Fresh Start",
    "hugot": "💫 Bagong Simula",
}

FYP_SEEDS = [
    # 🎆 Countdown Party
    {"mood": "party", "mix_tag": "Midnight Countdown Mix", "artist": "ABBA",
     "query": "ABBA Happy New Year official music video"},
    {"mood": "party", "mix_tag": "New Year Fireworks", "artist": "Katy Perry",
     "query": "Katy Perry Firework official music video"},
    {"mood": "party", "mix_tag": "Celebration Classics", "artist": "Kool & The Gang",
     "query": "Kool & The Gang Celebration official music video"},
    {"mood": "party", "mix_tag": "Dance Into 2027", "artist": "Whitney Houston",
     "query": "Whitney Houston I Wanna Dance With Somebody official music video"},
    # 🇵🇭 Pinoy Pa-Party
    {"mood": "pinoy", "mix_tag": "P-Pop New Year Mix", "artist": "SB19",
     "query": "SB19 Gento official music video"},
    {"mood": "pinoy", "mix_tag": "P-Pop Queens 2027", "artist": "BINI",
     "query": "BINI Pantropiko official music video"},
    {"mood": "pinoy", "mix_tag": "Hopeful OPM", "artist": "Ben&Ben",
     "query": "Ben&Ben Kapangyarihan official music video"},
    {"mood": "pinoy", "mix_tag": "OPM Fresh Picks", "artist": "Cup of Joe",
     "query": "Cup of Joe Tingin official music video"},
    # 🌅 Fresh Start
    {"mood": "fresh", "mix_tag": "Good Vibes Only", "artist": "Pharrell Williams",
     "query": "Pharrell Williams Happy official music video"},
    {"mood": "fresh", "mix_tag": "Confidence Boost", "artist": "Lizzo",
     "query": "Lizzo Good As Hell official music video"},
    {"mood": "fresh", "mix_tag": "Under The Stars", "artist": "Coldplay",
     "query": "Coldplay A Sky Full Of Stars official music video"},
    {"mood": "fresh", "mix_tag": "Wake Up Brighter", "artist": "Avicii",
     "query": "Avicii Wake Me Up official music video"},
    # 💫 Bagong Simula
    {"mood": "hugot", "mix_tag": "OPM Reset Playlist", "artist": "Moira Dela Torre",
     "query": "Moira Dela Torre Paubaya official music video"},
    {"mood": "hugot", "mix_tag": "OPM Late-Night Feels", "artist": "December Avenue",
     "query": "December Avenue Sa Ngalan Ng Pag-Ibig official music video"},
    {"mood": "hugot", "mix_tag": "New Year, New Chapter", "artist": "Taylor Swift",
     "query": "Taylor Swift New Year's Day official audio"},
    {"mood": "hugot", "mix_tag": "OPM Midnight Mood", "artist": "Cup of Joe",
     "query": "Cup of Joe Multo official music video"},
]
