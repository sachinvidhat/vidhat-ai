"""The list of tools for the model."""

from pc_tools.calculator import calculate
from pc_tools.file_tools import edit_file, list_folder, open_file, remind_me, run_command, write_file
from pc_tools.find import disk_space, find_duplicates, find_files
from pc_tools.make_excel import make_sheet
from pc_tools.make_media import make_audio, make_video
from pc_tools.make_word import make_word

st = lambda d: {"type": "string", "description": d}
TOOLS = {
    "list_folder": (
        list_folder,
        "List a folder on the user's PC.",
        {"path": st("Full folder path, for example C:\\Users\\name\\Documents")},
    ),
    "open_file": (
        open_file,
        "Read a file on the user's PC: text, code, Word, PDF, Excel or PowerPoint.",
        {"path": st("Full file path")},
    ),
    "edit_file": (
        edit_file,
        "Change part of a text or code file. Read it with open_file first. The user is asked to approve.",
        {
            "path": st("Full file path"),
            "old_text": st("Exact text to replace, found once in the file"),
            "new_text": st("New text"),
        },
    ),
    "write_file": (
        write_file,
        "Create a text, code or web page file. A plain name goes in the 'AI files' folder. For the desktop write Desktop\\\\name.txt; Documents, Downloads and Pictures work the same way.",
        {"path": st("File name or full path"), "content": st("Full content")},
    ),
    "run_command": (
        run_command,
        "Use this for anything about the PC itself: running programs, memory, disk space, settings, opening apps. Runs one PowerShell command on the user's PC, for example to open apps, convert files with ffmpeg or run a script. The user is asked to approve each one.",
        {"command": st("PowerShell command"), "folder": st("Folder to run in; empty for the 'AI files' folder")},
    ),
    "make_word": (
        make_word,
        "Make a Word document (.docx) from Markdown.",
        {"name": st("File name"), "markdown": st("Content in Markdown: # headings, lists, **bold**, tables")},
    ),
    "make_sheet": (
        make_sheet,
        "Make an Excel file (.xlsx).",
        {
            "name": st("File name"),
            "rows": st(
                "One row per line, cells separated by |, headings first. Formulas start with =, for example =SUM(B2:B9)"
            ),
        },
    ),
    "find_files": (
        find_files,
        "Find files on the user's PC by part of their name, newest first. Use it when you do not know where a file is.",
        {
            "words": st("Words from the file name, or an ending like .pdf"),
            "folder": st("Folder to look in; empty for the user's whole home folder"),
        },
    ),
    "find_duplicates": (
        find_duplicates,
        "Find identical files in a folder or a whole drive by comparing their content. Read only. Can take up to 9 minutes for a large drive.",
        {
            "folder": st("Folder or drive, for example Downloads or F:\\"),
            "min_mb": st("Smallest file size in MB to look at, normally 1"),
        },
    ),
    "disk_space": (
        disk_space,
        "Show free space and what takes the most room in a folder or drive, biggest first. Read only.",
        {"folder": st("Folder or drive, for example C:\\")},
    ),
    "calculate": (
        calculate,
        "Exact arithmetic. Use it for every sum, percentage, compound interest or number of days.",
        {"sum": st("For example 100000*(1+8/100)**3 or 17% of 2450 or days(date(2026,12,26),date(2027,2,16))")},
    ),
    "remind_me": (
        remind_me,
        "Show a reminder on the user's screen after some minutes.",
        {"minutes": st("Minutes from now, up to 1440"), "text": st("What to remind about")},
    ),
    "make_audio": (
        make_audio,
        "Turn text into a spoken MP3 with a Windows voice.",
        {"name": st("File name"), "text": st("Words to speak")},
    ),
    "make_video": (
        make_video,
        "Make a narrated slide video (MP4).",
        {
            "name": st("File name"),
            "slides": st("One slide per line: title on screen | words to speak | picture path or empty"),
        },
    ),
}
