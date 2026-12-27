# What every file does

Everything runs on this PC. The chat page is http://127.0.0.1:8090 and cannot be reached from other computers.

## The main folder
| | |
|---|---|
| `start.bat` | turns the AI on and opens the chat page |
| `stop.bat` | turns it off and frees the memory |
| `AI files` | what you make: jobs, pictures, videos, documents, skills, workflows, memory |
| `files` | the program itself, see below |

## files
| | |
|---|---|
| `settings.json` | your settings: country, Yes/No box, voice, names it should spell right |
| `models.ini` | which models there are and how they are loaded |
| `instructions` | what the models are told, in plain text. Change them as you like and restart |
| `program` | the Python files and the chat page |
| `models` | the models: chat models, `pictures` (pictures and videos), `voice`, `sound` (sounds and music for videos) |
| `engines` | the programs that run the models: `chat` (llama.cpp), `pictures` (stable-diffusion.cpp), `sound` (audio.cpp), `voice`, `tor`, `ffmpeg` |
| `job packages` | Python packages that jobs added |
| `logs` | the last errors and how long answers took. Never what you wrote, and no names of results |

## program: every Python file
The files have one job each. A folder is one topic.

### In the folder itself
| File | Job |
|---|---|
| `start.py` | Starts Vidhat AI. The chat page is then at http://127.0.0.1:8090. Runs only on this PC. |
| `stop.py` | Turns off only this folder's AI: its server and every program the server started. |
| `config.py` | Settings of this installation: settings.json next to this file. Anything missing there uses the value below. |
| `talker.py` | Turns text into speech on this PC (Supertonic 3, Hindi and English). Started by the server; talks only to it. |
| `blocked internet\sitecustomize.py` | Keeps job programs off the internet when a switch says so. |
| `app` | The chat page. `extras.js`: Live, privacy menu, video player. `private.js`: incognito. |

### server: the chat server
| File | Job |
|---|---|
| `activity.py` | When somebody last used the page. |
| `conductor.py` | Works through all the asks of one message, and through workflows. |
| `create.py` | New pictures and videos. |
| `deleting.py` | Deletes results for good, and those of incognito chats when they close. |
| `documents.py` | Writes PDF and Word files. |
| `facts.py` | Answers a question of fact: look up, write, check. |
| `gpu.py` | Is another program using the graphics card? |
| `handler.py` | Puts the parts of the page server together. |
| `hearing.py` | Speech to text. |
| `jobs.py` | Hands work on files and data to the job runner. |
| `chat_files.py` | Keeps attached files on the PC and knows every file of a chat: attached, made or changed. |
| `figures.py` | Works out questions about tables with a small program instead of in the model's head. |
| `warm.py` | Reads the chat again in the background after a job, so the next answer starts at once. |
| `links.py` | Download links under the answers. |
| `long_chats.py` | Keeps long chats inside the model's memory by summing up their oldest part. |
| `messages.py` | Small helpers that read a chat message. |
| `model_list.py` | Which models there are and what each is used for. |
| `names.py` | Looks up names and trends the model does not know. |
| `page_base.py` | What every request needs: who may ask, sending answers. |
| `page_get.py` | What the page asks for: files, models, state. |
| `page_live.py` | Live: one turn of a spoken conversation. |
| `page_post.py` | What the page sends: messages, sound, switches. |
| `paths.py` | Where things are, and the address of the page. |
| `patterns_proof.py` | Patterns used when an answer is checked against its sources. |
| `patterns_question.py` | Patterns that tell what kind of question a message is. |
| `patterns_request.py` | Patterns that tell what is to be done: job, picture, video, document, setup. |
| `proof.py` | Checks every sentence of an answer against its sources. |
| `request.py` | Prepares what the page sent for the model. |
| `research.py` | Research over many sources. |
| `runner.py` | Keeps one chat model running and swaps it when another is needed. |
| `sorting.py` | Finds out what a message asks for and which part answers it. |
| `speech.py` | Text to speech. |
| `tape.py` | Keeps an answer while it is written, so a page that lost its connection can go on. |
| `texts.py` | Fixed texts and what the models are told. The texts themselves are in the folder 'instructions'. |
| `thinking.py` | Talks to the running model. |
| `video_frames.py` | Turns an attached video into pictures the model can see. |

### websearch: everything that touches the internet
| File | Job |
|---|---|
| `download.py` | Fetches public web pages safely. |
| `engines.py` | Search services. |
| `gather.py` | Collects sources for a question from all places at once. |
| `news.py` | News feeds. |
| `official.py` | Official pages that are read directly. |
| `page_text.py` | Turns a web page into plain text. |
| `patterns.py` | Patterns that tell what a question needs. |
| `reading.py` | Finds the lines of a page that answer the question. |
| `settings.py` | Address and limits. |
| `state.py` | Search services that rest for a while, and why. |
| `switches.py` | The switches 'No internet' and 'Private search'. |
| `tool_server.py` | The tool server of the chat page (127.0.0.1:8091). |
| `tools.py` | The search tools the models can use. |
| `tor_network.py` | Private search: the Tor program and connections through it. |

### job_runner: jobs on files, photos, data
| File | Job |
|---|---|
| `files.py` | Lists and shows files of a job. |
| `helper_programs.py` | Ready-made picture tools that job programs can import. |
| `memory.py` | Keeps a long job inside the model's memory. |
| `process.py` | Runs a program without a window and ends everything it started. |
| `review.py` | The second look at a finished job. |
| `run.py` | Works on a job step by step until it is done. |
| `settings.py` | Folders, Python and limits of a job. |
| `texts.py` | What the model is told for a job. |
| `toolbox.py` | The tools a job can use. |

### studio: new pictures and videos
| File | Job |
|---|---|
| `files.py` | Where the picture program and its models are. |
| `limits.py` | The one limit for pictures and videos: nothing sexual with children. |
| `make.py` | Makes a picture, films it, joins clips. |
| `sound.py` | Makes the sounds and the music of a video. |
| `program.py` | Runs the picture program and reports its progress. |
| `sizes.py` | Sizes of pictures and videos. |

### pc_tools: work with files and programs of this PC
| File | Job |
|---|---|
| `calculator.py` | Exact sums. |
| `file_tools.py` | Lists, opens, writes and changes files, reminders and commands. |
| `find.py` | Finds files, duplicates and what fills the disk. |
| `make_excel.py` | Makes Excel files. |
| `make_media.py` | Makes sound files and narrated videos. |
| `make_word.py` | Makes Word files. |
| `places.py` | Finds the place of a file the user names. |
| `read_files.py` | Text out of Word, PDF, Excel and PowerPoint files. |
| `formulas.py` | Works out simple Excel formulas that have no stored value yet. |
| `settings.py` | Folders and protected places. |
| `toolbox.py` | The list of tools for the model. |
| `yes_no.py` | The Yes/No box. |

### documents: PDF files
| File | Job |
|---|---|
| `markdown.py` | Markdown to HTML. |
| `printing.py` | HTML to PDF with the browser of this PC. |
| `style.py` | The look of a document. |

### abilities: skills, MCP tools, workflows, memory
| File | Job |
|---|---|
| `files.py` | Reads and writes small files. |
| `install_skills.py` | Installs and saves skills. |
| `manage.py` | Does what the user asks about skills, tools, workflows and memory. |
| `mcp.py` | Connects MCP servers. |
| `memory.py` | What the user asked to remember. |
| `settings.py` | Folders and known MCP tools. |
| `skills.py` | Finds and opens skills. |
| `workflows.py` | Saved workflows. |

## Every system prompt
The main ones are text files in `instructions`. Shorter working notes inside the code:
| Where | For |
|---|---|
| `server\texts.py` | PLAN: choosing search words. PROOF and DECIDE: checking an answer. MEND: correcting it |
| `server\research.py`, `documents.py`, `conductor.py`, `names.py`, `long_chats.py` | planning research, writing documents, stages of a project, unknown names, long chats |
| `server\jobs.py`, `job_runner\texts.py`, `review.py` | is this a job, tools of a job, second look at the result |
| `abilities\manage.py` | setting up skills, tools, workflows and memory |

## Every limit
| Limit | Where | Change it |
|---|---|---|
| Yes/No questions before a job or a tool | `settings.json`, `ask` | `"always"`, `"important"` or `"never"` |
| Passwords, keys and card numbers are not saved in the memory; folders with passwords are not opened | `abilities\memory.py`, `pc_tools\settings.py` SECRET | protects you |
| Web pages cannot reach your home network, other websites cannot use your AI | `websearch\download.py` `check`, `server\page_base.py` `fair` | protects you |
| Facts are looked up and unproven sentences are removed | `server\facts.py`, `server\proof.py` | begin a message with "quick" |
| Repairing photos of people: faces and bodies stay as they are unless you ask | `instructions\8 jobs on the PC.txt` | edit the text |
| No sexual pictures or videos of children or of real people | `studio\limits.py`, `server\create.py` | stays |

The chat models are uncensored versions. No other filter is added to them.
