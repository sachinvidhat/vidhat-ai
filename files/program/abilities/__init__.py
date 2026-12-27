"""Skills, MCP tools, workflows and memory: added by asking in the chat."""

from abilities.settings import FLOWS, HERE, KINDS, KNOWN, MEMORY, SERVERS, SKILLS, SWITCHES
from abilities.files import fetch, load, on, read, slug, write
from abilities.memory import forget, memory_note, remember, remembered
from abilities.skills import COMMON, head, open_skill, skill_for, skills, tokens
from abilities.install_skills import install_skill, save_skill, unpack, unzip
from abilities.workflows import flow_steps, flows, save_workflow
from abilities.mcp import Server, about, add_mcp, program, servers
from abilities.manage import ACTIONS, HOW, LIST, look_online, manage, remove, show, st, switch, tool
