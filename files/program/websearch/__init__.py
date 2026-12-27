"""Everything that touches the internet."""

from websearch.settings import HOST, LIMIT, PAGES, PORT, UA
from websearch.switches import OFFLINE, TOR_ON, gate, off, tor
from websearch.tor_network import TOR, TOR_WAY, TorHTTP, TorHTTPS, through_tor, tor_ready, tor_start, tor_stop
from websearch.download import Redirects, api, api1, check, get
from websearch.page_text import Text, clean, results
from websearch.state import REST
from websearch.engines import OPEN, SEEN, TURN, find, hits, keyed, open_search, rpc
from websearch.news import FEEDS, NEWS, feeds, headlines, show, tech
from websearch.official import OFFICIAL, TRUSTED
from websearch.patterns import HEALTH, MEDICAL, MINE, NOW, SKY, STAKES, STOP
from websearch.tools import SAFE, TOOLS, news_search, read_page, weather, web_search, wikipedia
from websearch.reading import FOUND, RULES_, best, exact_names, excerpt, joined, strict
from websearch.gather import facts
from websearch.tool_server import H, PROMPTS, answer, prompt
