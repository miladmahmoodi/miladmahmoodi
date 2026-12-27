#!/usr/bin/env python3
"""Milad's Control Room: draws the profile scene and runs the chaos game.

Everything here is a simulation. Standard library only.

  control_room.py render   redraw the scene (scheduled)
  control_room.py chaos    break, heal and close every open "chaos: ..." issue
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from scene import button, scene

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state.json"
README = ROOT / "README.md"
ASSETS = ROOT / "assets"
TZ = ZoneInfo("Asia/Yerevan")
REPO = os.environ.get("GITHUB_REPOSITORY", "YOUR_USERNAME/YOUR_USERNAME")
OUTAGE_SECONDS = int(os.environ.get("OUTAGE_SECONDS", "45"))
MAX_PER_RUN = 10

# title -> what breaks and what the postmortem says. Titles not listed here are ignored.
CHAOS = {
    "kill redis": dict(
        node="Redis", button="Kill Redis", past="killed Redis",
        cause="Someone on the internet pressed a button labelled Kill Redis.",
        fix="Failed over to a replica. The cache is cold, and so is the coffee.",
        lesson="The cache was load-bearing. It is always load-bearing."),
    "flood kafka": dict(
        node="Kafka", button="Flood Kafka", past="flooded Kafka",
        cause="A very enthusiastic producer discovered a loop.",
        fix="Scaled the consumers and let the lag drain.",
        lesson="Backpressure is a feature. Enthusiasm needs a rate limit."),
    "delete pod": dict(
        node="API", button="Delete a Pod", past="deleted a pod",
        cause="kubectl delete pod, with feeling.",
        fix="None needed. Kubernetes had already replaced it.",
        lesson="Pods are cattle. The golden retriever is not."),
}


# ---------- state and activity ----------

def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"total": 0, "log": []}


def save_state(state):
    STATE.write_text(json.dumps(state, indent=2) + "\n")


CONTRIBUTIONS = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}"""


def contributions_per_day(days=14):
    """Contributions per day for the last `days` calendar days, oldest first.

    Days come from GitHub's contribution calendar as-is. None when GitHub can't be reached,
    so the panel says "waiting for GitHub" instead of showing a false zero.
    """
    token = os.environ.get("GH_TOKEN")
    if not token:
        print("contributions unavailable: GH_TOKEN is not set", file=sys.stderr)
        return None
    now = datetime.now(timezone.utc)
    variables = {"login": REPO.split("/")[0],
                 "from": (now - timedelta(days=days + 1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                 "to": now.strftime("%Y-%m-%dT%H:%M:%SZ")}
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": CONTRIBUTIONS, "variables": variables}).encode(),
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json",
                 "User-Agent": "control-room"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            reply = json.load(r)
        if reply.get("errors"):
            raise RuntimeError("; ".join(e.get("message", "unknown error") for e in reply["errors"]))
        weeks = reply["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        found = {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}
    except Exception as exc:
        print(f"contributions unavailable: {exc}", file=sys.stderr)
        return None
    # The calendar's own last day ends the window, so its dates are never shifted between zones.
    end = max(datetime.fromisoformat(d).date() for d in found) if found else now.date()
    return [found.get((end - timedelta(days=days - 1 - i)).isoformat(), 0) for i in range(days)]


# ---------- readme ----------

def replace_block(text, name, body):
    return re.sub(rf"(<!-- {name}:start -->).*?(<!-- {name}:end -->)",
                  lambda m: f"{m[1]}\n{body}\n{m[2]}", text, flags=re.S)


def write_readme(state):
    links = []
    for title, c in CHAOS.items():
        slug = title.replace(" ", "-")
        url = (f"https://github.com/{REPO}/issues/new?title=chaos%3A+{title.replace(' ', '+')}"
               "&body=Just+press+the+green+button.+The+control+room+does+the+rest.")
        links.append(f'<a href="{url}"><img src="assets/{slug}.svg" alt="{c["button"]}" height="44"></a>')
    if state["log"]:
        rows = ["| Who | What they did | Recovered in |", "|---|---|---|"]
        rows += [f"| [@{e['user']}](https://github.com/{e['user']}) | {e['what']} | {e['took']} |" for e in state["log"]]
        n = state["total"]
        log = "\n".join(rows) + f"\n\n{n} incident{'s' * (n != 1)} so far. All recovered."
    else:
        log = "No incidents yet. Suspicious."
    text = replace_block(README.read_text(), "buttons", "\n".join(links))
    README.write_text(replace_block(text, "log", log))


def draw(state, broken=None):
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / "room.svg").write_text(scene(datetime.now(TZ), contributions_per_day(), broken))
    for title, c in CHAOS.items():
        (ASSETS / f"{title.replace(' ', '-')}.svg").write_text(button(c["button"]))
    write_readme(state)


# ---------- chaos ----------

def run(*cmd):
    return subprocess.run(cmd, cwd=ROOT, check=True, text=True, stdout=subprocess.PIPE).stdout


def commit(message):
    run("git", "add", "README.md", "state.json", "assets")
    if run("git", "status", "--porcelain"):
        run("git", "commit", "-m", message)
        run("git", "pull", "--rebase")
        run("git", "push")


def parse(title):
    m = re.fullmatch(r"chaos:\s*(.+?)\s*", title, flags=re.I)
    return m and m[1].lower() if m and m[1].lower() in CHAOS else None


def took(created_at):
    s = int((datetime.now(timezone.utc) - datetime.fromisoformat(created_at.replace("Z", "+00:00"))).total_seconds())
    if s >= 3600:
        return f"{s // 3600}h {s % 3600 // 60}m"
    return f"{s // 60}m {s % 60}s" if s >= 60 else f"{s}s"


def chaos():
    issues = json.loads(run("gh", "issue", "list", "--state", "open", "--limit", "100", "--json", "number,title,author,createdAt"))
    todo = [(i, parse(i["title"])) for i in issues if parse(i["title"])]
    todo = sorted(todo, key=lambda t: t[0]["number"])[:MAX_PER_RUN]
    if not todo:
        print("nothing is broken")
        return
    state = load_state()
    save_state(state)
    draw(state, broken=CHAOS[todo[0][1]]["node"])
    commit(f"incident: {CHAOS[todo[0][1]]['node']} is down")
    time.sleep(OUTAGE_SECONDS)

    done = []
    for issue, key in todo:
        entry = {"user": issue["author"]["login"], "what": CHAOS[key]["past"], "took": took(issue["createdAt"])}
        state["log"] = [entry] + state["log"][:4]
        state["total"] += 1
        done.append((issue["number"], CHAOS[key], entry))
    save_state(state)
    draw(state)
    commit("incident: resolved")
    for number, c, e in done:
        body = (f"### Postmortem: {c['node']}\n\n**Status:** resolved in {e['took']}\n\n**Root cause:** {c['cause']}\n\n"
                f"**Fix:** {c['fix']}\n\n**Lesson:** {c['lesson']}\n\n"
                f"You're in the [incident log](https://github.com/{REPO.split('/')[0]}), @{e['user']}. "
                "This was a simulation. Thanks for testing the pager.")
        run("gh", "issue", "comment", str(number), "--body", body)
        run("gh", "issue", "close", str(number))


def render():
    state = load_state()
    save_state(state)
    draw(state)
    if os.environ.get("GITHUB_ACTIONS"):
        commit("control room: refresh")


if __name__ == "__main__":
    {"render": render, "chaos": chaos}[sys.argv[1] if len(sys.argv) > 1 else "render"]()
