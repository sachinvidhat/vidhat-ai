"""Work with the files and programs of this PC."""

from pc_tools.settings import BACK, HERE, NAMES, OUT, OUTSIDE, SECRET, SYSTEM
from pc_tools.yes_no import RISK, WAIT_MEANS_YES, ask, need, risky
from pc_tools.places import backup, free, known, named, place
from pc_tools.read_files import docx_text, pdf_text, pptx_text, xlsx_text
from pc_tools.calculator import calculate
from pc_tools.find import disk_space, find_duplicates, find_files
from pc_tools.make_excel import make_sheet
from pc_tools.file_tools import edit_file, list_folder, open_file, remind_me, run_command, write_file
from pc_tools.make_word import make_word
from pc_tools.make_media import ff, make_audio, make_video, voice
from pc_tools.toolbox import TOOLS, st
