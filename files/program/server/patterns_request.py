"""Patterns that tell what is to be done: job, picture, video, document, setup."""

import re

DOING = re.compile(
    r"\b(edit|fix|correct|improve|enhance|retouch|crop|resize|remove|erase|clean|cut|trim|join|merge|combine|split|convert|compress|extract|rename|sort|organi[sz]e|move|copy|delete|find|search|scan|compare|count|check|analy[sz]e|process|make|create|build|generate|draw|plot|chart|graph|design|colou?r|grade|caption|subtitle|transcribe|translate|download|install|run|automate|calculate|clear|tidy|back ?up|upload|ready|better|best version|what is missing|do (it|this|that|the)|set up|turn .+ into|brighter|darker|sharper|redo|again)\b",
    re.I,
)
THINGS = re.compile(
    r"\b(files?|folders?|drives?|disk|pc|computer|laptop|desktop|downloads?|documents?|photos?|pictures?|pics?|images?|videos?|clips?|reels?|audio|sound|song|voice|pdfs?|excel|sheets?|csv|word|docx?|ppt|slides?|json|zip|logs?|programs?|apps?|scripts?|data|thumbnail|poster|instagram|youtube)\b|[a-z]:[\\/]|\.(jpe?g|png|mp4|pdf|xlsx?|csv|docx?|txt|py|zip|mp3|wav)\b",
    re.I,
)
HEAVY = re.compile(
    r"\b(photos?|pictures?|images?|videos?|reels?|clips?|footage|colou?r|grade|retouch|excel|xlsx|csv|data|analy[sz]e|rename|duplicates?|organi[sz]e|tidy|sort|clean|merge|invoices?|bills?|bank|statement)\b",
    re.I,
)  # the slower, more careful model
OWNRULE = re.compile(r"^\W*(quick(ly)?|just chat)\b", re.I)  # begin with "quick" to skip all this
MANY = re.compile(
    r"\?.+\?|\b(and|also|then|plus|after that|as well|another|next|finally|besides)\b|\n|;|\b\d[.)]\s|\b(aur|phir|bhi)\b|और|फिर",
    re.I | re.S,
)
WIDE = re.compile(
    r"\bresearch\b|in.?depth|compar(e|ison)|\bvs\b|versus|\bbest\b|which (one )?should|pros and cons|recommend|\breview|alternatives?|options|market|trend|plan (a|my|the)|itinerary|report on|deep dive",
    re.I,
)
ABLE = re.compile(
    r"\bskills?\b|\bmcps?\b|\bplaywright\b|\bwork ?flows?\b|\bmemory\b|\b(remember|forget)\b|\bspec\b|in stages|plan it first|requirements|task list|याद",
    re.I,
)
SETUP = re.compile(
    r"\b(install|add|connect|set ?up|make|create|build|write|save|find|get|remove|delete|uninstall|turn|switch|list|show|update|change|improve|what|which)\b[^.?!\n]{0,50}\b(skills?|mcps?|mcp (server|tool)s?|playwright|work ?flows?|memor(y|ies))\b|\bskills?\b[^.?!\n]{0,40}\binstall|^\W*(please |now |ok |also )*(remember|forget)\b|\bremember (that|this|my|about me|i)\b",
    re.I,
)  # the assistant's own abilities
PAPER = re.compile(r"\b(pdf|word (file|document|doc)|docx)\b", re.I)
KINDP = r"(?:image|photo|picture|pic|poster|logo|wallpaper|drawing|painting|illustration|artwork|art|portrait|thumbnail|banner|sticker|avatar|meme|sketch|cartoon|selfie|icon|cover|flyer|infographic|scene)s?"
KINDV = r"(?:video|clip|reel|animation|film|movie|gif)s?"
VERB = r"(?:create|make|generate|draw|paint|design|show|give|need|want|produce|render|sketch|imagine|bana(?:o|na|do|de)?|bnao)"
DRAW = re.compile(
    rf"\b{VERB}\b[^.?!\n]{{0,60}}\b{KINDP}\b|\b{KINDP}\s+(?:of|for|showing|with|banao|bana|bnao)\b|^\W*(?:please |now |can you |could you )*(?:draw|paint|sketch|imagine)\b|(?:तस्वीर|फोटो|चित्र|पोस्टर)[^.?!\n]{{0,30}}(?:बना|दिखा)",
    re.I,
)
FILM = re.compile(
    rf"\b{VERB}\b[^.?!\n]{{0,60}}\b{KINDV}\b|\b{KINDV}\s+(?:of|showing|where|banao|bana|bnao)\b|^\W*(?:please |now )*animate\b|\bbring (?:it|this|that|him|her|them) to life|वीडियो[^.?!\n]{{0,30}}बना",
    re.I,
)
NOTNEW = re.compile(
    r"[a-z]:[\\/]|\b(give|show|need|want|tell)\b[^.?!\n]*\b(art|cover|scene|icon|film|movie|short)s?\b|\b(art|film|movie|video) (history|theory|director|style|editor|idea|name)|\b(chart|graph|plot|excel|csv|spreadsheet|dataset|data|slides?|pdf|word file)\b|\b(my|these|those|existing|attached|downloads?|folder|files?)\b[^.?!\n]{0,20}\b(photo|picture|image|video|clip)s?\b|\b(download|find|search|screenshot|compress|convert|crop|resize|trim|cut|merge|join|subtitles?|caption|transcribe|sort|rename|describe|analy[sz]e|what is in)\b|\b(how (do|does|to|can)|what is|explain|why)\b|\b(prompt|script|idea|code|program|html|website|app)s?\b",
    re.I,
)
MADE = re.compile(r"\*(Picture|Video) made on this PC")
CHANGE = re.compile(
    r"\b(make|change|add|remove|put|give|turn|without|with|instead|more|less|bigger|smaller|another|again|different|same|now|try|redo|replace|background|colou?r|style|brighter|darker|hindi|text|animate|move|moving|walk|dance|video|life|longer|slower|sound|voice|music|silent|louder|quieter|speaks?|says?)\b|बदल|हटा|जोड",
    re.I,
)
