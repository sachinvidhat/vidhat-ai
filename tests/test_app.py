"""Checks that need no model, no graphics card and no internet."""
import json, os, sys, tempfile, unittest, zipfile

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "files", "program")
sys.path.insert(0, APP)
INI = os.path.join(os.path.dirname(APP), "models.ini")  # setup.py writes the real one


def setUpModule():
    if not os.path.exists(INI):
        with open(INI, "w") as f:
            f.write("[*]\nparallel = 1\n\n[test]\nrole = main\nname = Test\nmodel = none.gguf\nctx-size = 8192\n")
        unittest.addModuleCleanup(os.remove, INI)


import abilities, documents, pc_tools, setup  # noqa: E402


class Setup(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(APP, "models.json"), encoding="utf-8") as f:
            self.catalog = json.load(f)

    def choice(self, vram, ram, disk):
        return setup.plan({"vram": vram, "ram": ram, "disk": disk}, self.catalog)

    def test_small_pc_gets_one_small_model(self):
        self.assertEqual(self.choice(0, 8, 40)["main"]["name"], "qwen3-vl-4b")

    def test_middle_pc(self):
        self.assertEqual(self.choice(6, 16, 100)["main"]["name"], "ornith-9b")

    def test_strong_pc_gets_the_jobs_model(self):
        self.assertEqual(set(self.choice(6, 32, 300)), {"main", "fast", "voice", "jobs", "pictures", "video", "sound", "speech"})

    def test_little_disk_space_leaves_the_jobs_model_out(self):
        self.assertNotIn("jobs", self.choice(6, 32, 60))

    def test_never_fills_the_disk(self):
        for disk in range(5, 200, 5):
            chosen = self.choice(6, 32, disk)
            self.assertLessEqual(sum(m["gb"] for m in chosen.values()), max(0, disk - setup.KEEP_FREE))


class Documents(unittest.TestCase):
    def test_table_list_and_escaping(self):
        page = documents.to_html("# A & B\n\n- one\n- **two**\n\n| x | y |\n|---|---|\n| 1 | <2> |")
        self.assertIn("<h1>A &amp; B</h1>", page)
        self.assertIn("<li><b>two</b></li>", page)
        self.assertIn("<td>&lt;2&gt;</td>", page)


class Abilities(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        names = {"SKILLS": "Skills", "FLOWS": "Workflows", "MEMORY": "Memory.md", "SERVERS": "MCP tools.json", "SWITCHES": "Switches.json"}
        self.old = []
        for k, v in names.items():  # every part of the package that knows the path
            for m in [m for n, m in sys.modules.items() if n.split(".")[0] == "abilities" and hasattr(m, k)]:
                self.old.append((m, k, getattr(m, k)))
                setattr(m, k, os.path.join(self.dir, v))
        for m in [m for n, m in sys.modules.items() if n.split(".")[0] in ("abilities", "pc_tools") and hasattr(m, "need")]:
            self.old.append((m, "need", m.need))
            m.need = lambda *a, **k: None

    def tearDown(self):
        for m, k, v in self.old:
            setattr(m, k, v)

    def test_memory(self):
        abilities.remember({"text": "I live in Pune"})
        self.assertIn("Pune", abilities.memory_note())
        abilities.forget({"text": "pune"})
        self.assertEqual(abilities.remembered(), [])
        self.assertIn("Not saved", abilities.remember({"text": "my password is x"}))

    def test_turned_off(self):
        abilities.remember({"text": "I live in Pune"})
        abilities.switch({"kind": "memory", "on": False})
        self.assertEqual(abilities.memory_note(), "")

    def test_skill_from_zip_and_bad_paths(self):
        z = os.path.join(self.dir, "s.zip")
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("report/SKILL.md", "---\nname: weekly-report\ndescription: Writes the weekly sales report\n---\nSteps.")
            f.writestr("../evil.txt", "x")
        abilities.install_skill({"source": z})
        self.assertIn("weekly-report", abilities.skills())
        self.assertEqual(abilities.skill_for("write my weekly sales report"), "weekly-report")
        self.assertEqual(abilities.skill_for("what is the capital of France"), "")
        self.assertRaises(ValueError, abilities.open_skill, "weekly-report", "../../Memory.md")

    def test_workflow(self):
        abilities.save_workflow({"name": "Monthly report", "steps": ["Read the file", "2. Make a chart"]})
        self.assertEqual(abilities.flow_steps(abilities.flows()["monthly-report"]), ["Read the file", "Make a chart"])


class Messages(unittest.TestCase):
    def test_pictures_and_videos_are_recognised(self):
        from server.sorting import studio_ask

        way = lambda t: studio_ask([{"role": "user", "content": t}])
        self.assertEqual(way("create a image of a red car"), "image")
        self.assertEqual(way("make a 5 second video of a tiger"), "video")
        self.assertEqual(way("what is a video codec?"), "")

    def test_only_result_files_get_a_download_link(self):
        import job_runner
        from server.links import made

        folder = os.path.join(job_runner.JOBS, "test links")
        os.makedirs(folder, exist_ok=True)
        f = os.path.join(folder, "a b.xlsx")
        open(f, "w").close()
        self.assertIn("a%20b.xlsx?download=1", made([f"Made {f} with 3 rows."]))
        self.assertEqual(made(["Saved C:\\Windows\\x.txt"]), "")
        from server.deleting import folders_of, wipe

        with open(os.path.join(folder, ".chat"), "w") as h:
            h.write("chat-1")
        self.assertEqual(folders_of(["chat-2"]), [])
        self.assertEqual(wipe(folders_of(["chat-1"])), 1)
        self.assertFalse(os.path.exists(folder))


class Proof(unittest.TestCase):
    SOURCE = [
        "cricket world cup final 2023 the final was played at the narendra modi stadium in ahmedabad on 19 november 2023 australia won by six wickets against india travis head scored 137 runs",
        "france lost to argentina in the 2022 final after a 3-3 draw messi scored twice",
    ]

    def test_long_true_sentence_stands(self):
        from server.proof import in_one_source as ok

        self.assertTrue(ok("Australia won the 2023 World Cup by beating India by six wickets in Ahmedabad on November 19, 2023.", self.SOURCE))

    def test_wrong_ones_fall(self):
        from server.proof import in_one_source as ok

        for t in (
            "Australia lost the 2023 World Cup final to India in Ahmedabad on November 19, 2023.",
            "Australia won the 2023 final against Pakistan in Ahmedabad by six wickets.",
            "In the final for Australia against India, Travis Head scored 157 runs in Ahmedabad.",
            "Argentina won the final against India in Ahmedabad.",
        ):
            self.assertFalse(ok(t, self.SOURCE), t)

    def test_newest_by_the_calendar(self):
        import time
        from server.facts import newest

        y = time.localtime().tm_year
        self.assertEqual(newest(f"REPEATS: Cup | every 4 years | {y - 5}"), (y - 1, y - 5))
        self.assertEqual(newest("REPEATS: -"), (0, 0))


class Risk(unittest.TestCase):
    def test_what_asks_first(self):
        for code in ('os.remove(r"C:\\Users\\a\\b.txt")', 'shutil.move(os.path.expanduser("~/x"), "y")', "reg add HKCU\\x", "format D:"):
            self.assertTrue(pc_tools.risky(code), code)
        for code in ('os.remove("temporary.png")', 'print(open(r"C:\\a.txt").read())', "Get-Process"):
            self.assertFalse(pc_tools.risky(code), code)


class Leftovers(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "Windows only")
    def test_background_programs_end_with_the_job(self):
        import subprocess, time
        import job_runner

        pen, folder = job_runner.Pen(), tempfile.mkdtemp()
        code = "import subprocess,sys;p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(300)']);print(p.pid)"
        _, out, _ = job_runner.sh([sys.executable, "-c", code], folder, pen=pen)
        alive = lambda: out.strip() in subprocess.run(["tasklist", "/fi", f"PID eq {out.strip()}"], capture_output=True, text=True).stdout
        self.assertTrue(alive())
        pen.close()
        time.sleep(1)
        self.assertFalse(alive())


class FilesOfAChat(unittest.TestCase):
    """Attached files and results stay known, however long the chat gets."""

    def setUp(self):
        import job_runner

        self.jobs = tempfile.mkdtemp()
        self.old, job_runner.JOBS = job_runner.JOBS, self.jobs
        self.addCleanup(setattr, job_runner, "JOBS", self.old)

    def chat(self):
        from server import chat_files

        first = chat_files.keep("sales.csv", b"Product,Units\nLamp,2\n")["path"]
        folder = os.path.join(self.jobs, "27 Dec made")
        os.makedirs(folder)
        for n in ("sales.csv", "sales_backup.csv"):
            open(os.path.join(folder, n), "w").close()
        return first, os.path.join(folder, "sales.csv"), [
            {"role": "user", "content": [{"type": "text", "text": "sort it"}, {"type": "text", "text": "\n\n--- Saved on this PC: " + first}]},
            {"role": "assistant", "content": "**Files:**\n- [a](/jobs/27%20Dec%20made/sales.csv?download=1)\n- [b](/jobs/27%20Dec%20made/sales_backup.csv?download=1)"},
            {"role": "user", "content": "What is the total?"},
        ]

    def test_newest_version_wins_and_a_backup_never_does(self):
        from server import chat_files

        first, second, ms = self.chat()
        self.assertEqual(chat_files.newest(ms[:1]), [first])
        self.assertEqual(chat_files.files_of(ms)[-1][0], second)
        self.assertIn(first, chat_files.note(ms))

    def test_an_attached_file_belongs_to_its_chat(self):
        from server import chat_files

        first, _, ms = self.chat()
        chat_files.claim(ms, "chat-1")
        with open(os.path.join(os.path.dirname(first), ".chat")) as f:
            self.assertEqual(f.read(), "chat-1")

    def test_figures_of_a_table_are_worked_out_by_a_program(self):
        from server import figures

        _, second, ms = self.chat()
        self.assertEqual(figures.about(ms), [second])
        for q in ("Add a column with 18% tax", "Make a chart of the total", "Hello"):
            self.assertEqual(figures.about(ms[:-1] + [{"role": "user", "content": q}]), [], q)

    def test_a_figure_the_program_did_not_print_is_noticed(self):
        from server import figures

        self.assertEqual(figures.invented("Total 755,210, chair 184,800", "total 755210.0, chair 285600.0"), [184800.0])
        self.assertEqual(figures.invented("135,937.80 of 755,210", "135937.8 755210"), [])

    def test_a_name_from_the_page_cannot_leave_the_folder(self):
        from server import chat_files

        p = chat_files.keep("..\\..\\evil.txt", b"x")["path"]
        self.assertTrue(os.path.abspath(p).startswith(os.path.abspath(self.jobs)))
import sys; sys.path.insert(0,'/home/claude/launcher'); import abilities as A
open('/tmp/zz.html','w').write('<h1>Yo</h1>')
s=A.Server('p',{**A.KNOWN['playwright'],'args':A.KNOWN['playwright']['args']+['--headless','--no-sandbox']},'/tmp')
try: print(s.use('browser_navigate',{'url':'file:///tmp/zz.html'})[0][:300]); print(s.use('browser_snapshot',{})[0][:300])
finally: s.close()


class Formulas(unittest.TestCase):
    """Excel formulas without stored values, as programs write them."""

    def test_values(self):
        try:
            import openpyxl
        except ImportError:
            self.skipTest("openpyxl is installed with the jobs part")
        from pc_tools.formulas import fill_in

        book = openpyxl.Workbook()
        sheet = book.active
        for row in (["a", 2, 10, "=B1*C1", "=ROUND(D1*18%,2)"], ["b", 3, 5.5, "=B2*C2", "=SUM(D1:D2)"], ["=2^3^2", "=A3"]):
            sheet.append(row)
        self.assertEqual(fill_in(book), 1)  # the tower of powers is left alone
        self.assertEqual([sheet["D1"].value, sheet["E1"].value, sheet["E2"].value], [20, 3.6, 36.5])


if __name__ == "__main__":
    unittest.main()
