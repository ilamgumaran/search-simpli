"""One-off writer of the P10 files (S6-T28 Part 2). The labels are the builder's reading, written before any rule
runs on these files."""
import json, sys
from pathlib import Path

ROOT = Path(sys.argv[1])
FILES = [
 # ---- no extension ----
 ("inbox/shopping", "eggs\nself-raising flour\nwashing-up liquid\nbin bags\nfrozen peas\n", "list",
  "five short item lines, no sentence ends, no extension"),
 ("inbox/minutes", "The residents met in the hall on Tuesday evening. Most of the talk was about the broken gate "
  "at the back of the car park, and who should pay for it.\nIt was agreed that the committee will ask for three "
  "quotes before the next meeting.\n", "prose", "two sentences of running text"),
 ("inbox/costs", "date,shop,item,price\n2026-02-03,corner shop,milk,1.20\n2026-02-05,market,apples,2.40\n"
  "2026-02-09,hardware,fuse,3.10\n", "table", "comma-separated rows with four fields each and a header"),
 ("inbox/settings", "{\n  \"theme\": \"dark\",\n  \"font_size\": 14,\n  \"backup\": {\"enabled\": true, \"hour\": 2}\n}\n",
  "structured", "one JSON object"),
 ("inbox/events", "{\"at\": \"08:00\", \"door\": \"front\", \"state\": \"open\"}\n"
  "{\"at\": \"08:05\", \"door\": \"front\", \"state\": \"closed\"}\n{\"at\": \"19:40\", \"door\": \"back\", \"state\": \"open\"}\n",
  "structured", "JSON lines, one object per line"),
 ("inbox/server", "2026-05-02 06:00:01 INFO backup started\n2026-05-02 06:14:37 INFO backup finished, 3 files\n"
  "2026-05-02 06:14:38 WARN disk 91% full\n2026-05-03 06:00:01 ERROR backup could not reach the share\n",
  "log", "every line starts with a timestamp and a level"),
 ("inbox/backup", "#!/bin/sh\nset -e\nsrc=\"$HOME/photos\"\ndest=/mnt/share/photos\nrsync -a \"$src\" \"$dest\"\n",
  "source", "a shell script with a shebang"),
 ("inbox/page", "<!DOCTYPE html>\n<html>\n<head><title>Plant swap</title></head>\n<body>\n<p>Bring cuttings on "
  "Saturday.</p>\n</body>\n</html>\n", "source", "a web page (HTML is source, ADR 0007 K4)"),
 ("inbox/feed", "<?xml version=\"1.0\"?>\n<feed>\n  <entry><title>Bin day moved</title></entry>\n"
  "  <entry><title>Hall booked</title></entry>\n</feed>\n", "structured", "an XML document"),
 ("inbox/config", "[printer]\nname = hallway\nduplex = yes\n\n[scanner]\nname = study\ndpi = 300\n", "structured",
  "INI sections with key = value lines"),
 ("inbox/agenda", "# Committee agenda\n\n## Items\n\n- minutes of the last meeting\n- the gate\n- any other business\n",
  "markdown", "Markdown headings and bullets without a .md name"),
 ("inbox/rota", "day\tmorning\tevening\nMonday\tAsha\tBen\nTuesday\tCleo\tDev\nWednesday\tAsha\tCleo\n", "table",
  "tab-separated rows of three fields with a header"),
 ("inbox/build", "import os\nimport sys\n\ndef main():\n    root = os.getcwd()\n    print(root)\n    return 0\n\n"
  "if __name__ == \"__main__\":\n    sys.exit(main())\n", "source", "Python code without a name that says so"),
 ("inbox/marks", "----------\n**********\n==========\n~~~~~~~~~~\n", "other-text",
  "ruled lines of symbols, nothing to read"),
 ("inbox/kolam", "அரிசி மாவு\nவெள்ளை கோலப்பொடி\nசிவப்பு காவி\nமஞ்சள் பொடி\n", "list",
  "four short Tamil item lines"),
 # ---- .txt holding each kind ----
 ("txt/plain.txt", "We moved the compost bins behind the shed so the path stays clear. The council collects the "
  "brown bin every other Thursday, and the next one is after the holiday.\n", "prose", "running sentences"),
 ("txt/readme.txt", "# Allotment notes\n\nPlot 14, by the water tap.\n\n## To do\n\n- turn the beds\n- net the "
  "brassicas\n", "markdown", "Markdown headings and bullets in a .txt"),
 ("txt/table.txt", "name;flat;phone;keys\nAsha;2;01632 960001;yes\nBen;4;01632 960002;no\nCleo;6;01632 960003;yes\n",
  "table", "semicolon-separated rows of four fields"),
 ("txt/data.txt", "[\n  {\"plot\": 14, \"crop\": \"beans\"},\n  {\"plot\": 15, \"crop\": \"leeks\"}\n]\n",
  "structured", "a JSON array"),
 ("txt/server.txt", "Mar 14 06:00:01 nas backupd[211]: started\nMar 14 06:12:40 nas backupd[211]: finished\n"
  "Mar 15 06:00:02 nas backupd[214]: started\nMar 15 06:00:09 nas backupd[214]: share not mounted\n", "log",
  "syslog-stamped lines"),
 ("txt/script.txt", "function total(items) {\n  let sum = 0;\n  for (const item of items) {\n    sum += item.price;\n"
  "  }\n  return sum;\n}\n", "source", "JavaScript in a .txt"),
 ("txt/items.txt", "- tent pegs\n- head torch\n- spare batteries\n- first aid kit\n- rope\n", "list",
  "a bulleted list"),
 ("txt/symbols.txt", "+--------+--------+\n|        |        |\n+--------+--------+\n", "other-text",
  "an empty box drawn in symbols"),
 ("txt/pipes.txt", "| room | paint | litres |\n| --- | --- | --- |\n| hall | sage | 5 |\n| kitchen | cream | 2.5 |\n",
  "table", "a pipe table with a separator row"),
 ("txt/keys.txt", "boiler:\n  make: Ideal\n  serviced: 2026-01-12\nmeter:\n  gas: 48213\n  electric: 9921\n",
  "structured", "YAML-like keys with indented values"),
 ("txt/tamil.txt", "நேற்று மாலை பாட்டி வீட்டுக்கு வந்தார். அவர் எங்களுக்கு முறுக்கு செய்து கொடுத்தார்.\n"
  "நாளை காலை நாங்கள் கோயிலுக்குப் போவோம்.\n", "prose", "Tamil sentences"),
 # ---- a wrong extension ----
 ("wrong/data.md", "{\n  \"plots\": [14, 15, 16],\n  \"water\": \"shared\"\n}\n", "structured",
  "a JSON object named .md"),
 ("wrong/app.csv", "2026-06-01 09:00:00 INFO opened\n2026-06-01 09:30:12 INFO saved\n2026-06-01 10:02:55 ERROR lost "
  "connection\n", "log", "a log named .csv (no commas)"),
 ("wrong/table.log", "when,who,what\n2026-04-01,Asha,keys\n2026-04-02,Ben,ladder\n2026-04-05,Cleo,drill\n", "table",
  "a CSV table named .log"),
 ("wrong/page.md", "<html>\n<body>\n<h1>Swap shop</h1>\n<p>Saturday, ten till twelve.</p>\n</body>\n</html>\n",
  "source", "a web page named .md"),
 ("wrong/rows.json", "plot\tcrop\tsown\n14\tbeans\tApril\n15\tleeks\tMarch\n16\tchard\tMay\n", "table",
  "tab-separated rows named .json"),
 ("wrong/events.yaml", "{\"day\": \"Mon\", \"bin\": \"brown\"}\n{\"day\": \"Thu\", \"bin\": \"black\"}\n", "structured",
  "JSON lines named .yaml"),
 ("wrong/server.md", "2026-07-09 23:00:00 INFO sync started\n2026-07-09 23:04:10 WARN slow upload\n"
  "2026-07-09 23:09:44 INFO sync done\n", "log", "a log named .md"),
 ("wrong/feed.html", "<?xml version=\"1.0\"?>\n<plants>\n  <plant name=\"fern\"/>\n  <plant name=\"ivy\"/>\n</plants>\n",
  "structured", "an XML document named .html (not a web page)"),
 ("wrong/sheet.py", "item;room;cost\nbulb;hall;2.50\nfuse;kitchen;1.10\nhinge;shed;4.00\n", "table",
  "semicolon-separated rows named .py"),
 ("wrong/notes.csv", "ring the plumber\nbook the van\nreturn library books\npay the window cleaner\n", "list",
  "short item lines named .csv; no field separator, so the extension decides (an expected miss of rule K8)"),
 ("wrong/letter.json", "Dear neighbours, the street party is on the last Sunday of June. Please bring a chair and "
  "something to share.\n", "prose",
  "a letter named .json; not JSON, so the extension decides (an expected miss of rule K8)"),
]
labels = {}
for path, text, kind, why in FILES:
    target = ROOT / "fixtures" / "profile" / "kinds" / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(text.encode("utf-8"))
    labels[path] = {"kind": kind, "why": why}
doc = {"schema": "profile-kind-labels-v1",
       "about": "S6-T28 Part 2, ruling P10: invented files whose kind the extension does not decide (no extension, a "
                ".txt holding each kind, a wrong extension), each with the kind the builder reads in it, written and "
                "committed before the decision list ran on them. Weak evidence: the labels and the rules have one author.",
       "files": dict(sorted(labels.items(), key=lambda kv: kv[0].encode("utf-8")))}
(ROOT / "fixtures" / "profile" / "kinds-expected.json").write_text(
    json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(len(FILES), "files")
