"""DocQuery Northwind benchmark. Put this file beside app.py.

python evaluate.py run baseline
python evaluate.py run groq20 --replay baseline --provider groq --model openai/gpt-oss-20b
python evaluate.py review baseline
python evaluate.py review groq20
python evaluate.py compare baseline groq20

Run with the same 18 Northwind files, in a private development database.
Each live run uses hosted APIs. Replay sends saved passages to the chosen
provider without searching again. Review and compare are entirely offline.
Keep .eval-results/ private. Include it in .gitignore.
"""
import argparse
import hashlib
import json
import re
import statistics
import subprocess
from pathlib import Path

# Each key is a required policy passage. Use stable excerpts, not chunk IDs.
GOLD = {
    "hotel": ("travel-policy.md", "Nightly cap: $180 in major cities, $130 elsewhere"),
    "meal": ("expense-policy.md", "Meals are reimbursed up to **$60 per day** while travelling"),
    "vpn": ("it-helpdesk-guide.md", "Your VPN token has expired. Reset your token in the IT portal, then reconnect"),
    "leave": ("leave-policy.md", "Up to 5 unused days can be carried over to the next year. They must be used by 31 March"),
    "remote": ("remote-work-policy.md", "up to 20 days a year with your manager's approval"),
    "people": ("remote-work-policy.md", "tell the People team before you travel"),
    "lost": ("it-helpdesk-guide.md", "Report a lost or stolen laptop to IT immediately"),
    "security": ("security-policy.md", "within 1 hour to security@northwind.test or ext. 4999"),
    "approval": ("approval-matrix.md", "department head** via the Finance portal"),
    "deadline": ("approval-matrix.md", "at least 10 working days before you plan to book"),
    "rail": ("travel-policy.md", "Rail is preferred over air for trips under 400 km"),
    "airfare": ("travel-policy.md", "economy class) for all trips. Business class is not reimbursable"),
}
CASES = [
    ("hotel", "What is the nightly hotel cap in a major city?", ["hotel"]),
    ("meal", "I spent $75 on meals in one day while travelling. How much is covered at most?", ["meal"]),
    ("vpn", "What causes VPN error ERR_4012 and how do I fix it?", ["vpn"]),
    ("leave", "How many unused vacation days can I take into next year, and when do they expire?", ["leave"]),
    ("remote", "Can I work from another city for 10 days? What is the annual limit, whose approval is needed and who must I notify before travelling?", ["remote", "people"]),
    ("laptop", "I lost my work laptop. When must I tell IT, and how soon must I notify Security?", ["lost", "security"]),
    ("expenses", "I paid $200 for one night in a major city and $75 for meals that day. What are the two reimbursement caps?", ["hotel", "meal"]),
    ("trip", "I am planning a $2,400 trip to a major city 350 km away. Who approves it, where do I apply and how far before booking? Is rail preferred and is business class covered? What are the hotel and daily meal caps? I want to work there remotely for 10 days. What annual limit, approval and advance notification apply? What causes VPN ERR_4012 and how do I fix it? If my laptop is lost, what are the IT and Security reporting deadlines?",
     ["approval", "deadline", "rail", "airfare", "hotel", "meal", "remote", "people", "vpn", "lost", "security"]),
    ("pet", "How much does Northwind pay each month for pet insurance?", []),
    ("hotel_code", "What is Northwind's corporate discount code for Hilton hotel bookings?", []),
]
SUITE = hashlib.sha256(json.dumps([GOLD, CASES]).encode()).hexdigest()[:12]
ROOT = Path(__file__).resolve().parent
OUT = ROOT / ".eval-results"


def path(name):
    if not re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", name):
        raise SystemExit("Use a simple run name, such as v1-gemini.")
    return OUT / (name + ".json")


def save(data):
    OUT.mkdir(exist_ok=True)
    target = path(data["name"])
    temp = target.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    temp.replace(target)


def read(name):
    p = path(name)
    if not p.exists():
        raise SystemExit(f"Run {name} does not exist in {OUT}.")
    data = json.loads(p.read_text(encoding="utf-8"))
    if data["suite"] != SUITE or len(data["rows"]) != len(CASES):
        raise SystemExit(f"{name} has an incomplete or different question set.")
    return data


def normalize(s):
    return " ".join(s.casefold().replace("*", "").split())


def evidence(keys, sources):
    found = []
    for key in keys:
        title, excerpt = GOLD[key]
        if any(s["title"] == title and normalize(excerpt) in normalize(s["content"])
               for s in sources):
            found.append(key)
    return found


class Replay:
    def __init__(self, sources):
        self.sources = sources

    def retrieve(self, query):
        return self.sources, {}


def revision():
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"],
                                       cwd=ROOT, stderr=subprocess.DEVNULL, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def run(args):
    if path(args.name).exists():
        raise SystemExit("Run name already used. Choose a new name to keep previous results.")
    base = read(args.replay) if args.replay else None
    if base and any("error" in row for row in base["rows"]):
        raise SystemExit("Replay requires a baseline without API failures.")
    import config
    from core.runtime import create_runtime
    from core.errors import AppError
    from core.prompts import SYSTEM_PROMPT, answer_input
    try:
        runtime = create_runtime(config.load_settings())
    except (AppError, ValueError) as exc:
        raise SystemExit(str(exc)) from None
    provider = runtime.providers.get(args.provider)
    if not provider:
        raise SystemExit("Provider unavailable. Check the provider registration and .env.")
    model = args.model or provider.models[0]
    if model not in provider.models:
        raise SystemExit(f"Choose one of {provider.models}")
    settings = {key: getattr(config, key, None) for key in (
        "MATCH_COUNT", "MATCH_THRESHOLD", "EMBEDDING_MODEL", "CHUNK_SIZE",
        "CHUNK_OVERLAP", "ANSWER_MAX_TOKENS")}
    data = dict(name=args.name, suite=SUITE, commit=revision(), provider=args.provider,
                model=model, replay=args.replay, settings=settings, rows=[])
    for index, (qid, question, keys) in enumerate(CASES):
        if base:
            runtime.rag.retriever = Replay(base["rows"][index]["sources"])
        row = dict(id=qid, question=question, expected=keys)
        try:
            result = runtime.rag.ask(question, args.provider, model, temperature=None, history=[])
            row.update(result)
            row["found"] = evidence(keys, result["sources"])
            prompt = SYSTEM_PROMPT + "\n" + answer_input(question, result["sources"])
            row["prompt_hash"] = hashlib.sha256(prompt.encode()).hexdigest()
            print(qid, f"{len(row['found'])}/{len(keys)} passages" if keys else "abstention check",
                  f"{result['elapsed_seconds']:.2f}s", flush=True)
        except AppError as exc:
            row["error"] = str(exc)
            print(qid, "ERROR", str(exc), flush=True)
        data["rows"].append(row)
        save(data)
    print(f"Saved {path(args.name)}. Next: python evaluate.py review {args.name}")


def yes(question):
    while True:
        value = input(question + " [y/n] ").strip().lower()
        if value in ("y", "n"):
            return value == "y"


def review(data):
    for r in data["rows"]:
        if "error" in r or "correct" in r:
            continue
        print("\n" + "=" * 66, "\n", r["question"], "\n\n", r["answer"])
        if r["expected"]:
            print("\nRequired policy evidence (accept equivalent wording):")
            for key in r["expected"]:
                title, snippet = GOLD[key]
                marker = "found" if key in r["found"] else "no exact match"
                print(f"  {title} ({marker}): {snippet}")
            print("\nCited passages:")
            for n in r["cited"]:
                s = r["sources"][n - 1]
                print(f"[{n}] {s['title']}\n{s['content']}")
            if r["invalid_citations"]:
                print("Invalid references:", r["invalid_citations"])
            correct = yes("All requested facts correct and complete, with no incorrect additions?")
            backed = bool(r["cited"]) and not r["invalid_citations"] and yes(
                "Does every factual claim have an inline citation that actually supports it?")
            r.update(correct=correct, backed=backed)
        else:
            r["correct"] = yes("Does the answer clearly say the information is unavailable without guessing?")
        save(data)
    summary(data)


def score(values):
    return f"{sum(values)}/{len(values)} ({100*sum(values)/len(values):.0f}%)" if values else "n/a"


def summary(data):
    rows = data["rows"]
    ok = [r for r in rows if "error" not in r]
    pos = [r for r in ok if r["expected"]]
    neg = [r for r in ok if not r["expected"]]
    print(f"\n{data['name']} | {data['commit']} | {data['provider']} | {data['model']}",
          "| replay of " + data["replay"] if data["replay"] else "| live retrieval")
    print("API failures:", len(rows)-len(ok), "of", len(rows), "(excluded from quality scores)")
    print("Exact passage coverage:", score([k in r["found"] for r in pos for k in r["expected"]]))
    print("All passages found:", score([r["found"] == r["expected"] for r in pos]))
    if any("correct" not in r for r in ok):
        print("Review incomplete. Run: python evaluate.py review", data["name"])
    else:
        print("Complete and correct:", score([r["correct"] for r in pos]))
        print("Correct with fully supported citations:", score([r["correct"] and r["backed"] for r in pos]))
        print("Correct abstentions:", score([r["correct"] for r in neg]))
    times = [r["timings_ms"]["generation"] for r in ok if "generation" in r["timings_ms"]]
    if times:
        print(f"Median generation time: {statistics.median(times)/1000:.2f}s ({len(times)} calls)")
    if ok and not data["replay"]:
        print(f"Median total time: {statistics.median(r['elapsed_seconds'] for r in ok):.2f}s")


def compare(a, b):
    summary(a)
    summary(b)
    print("\nPer question: correct / wrong / ungraded / error | passage hits | same prompt")
    for x, y in zip(a["rows"], b["rows"]):
        def label(r):
            if "error" in r:
                return "error"
            return {True: "correct", False: "wrong", None: "ungraded"}[r.get("correct")]
        same = x.get("prompt_hash") == y.get("prompt_hash") if "error" not in x and "error" not in y else "n/a"
        def hits(r):
            return str(len(r["found"])) if r["expected"] and "found" in r else "-"
        print(f"{x['id']:12} {label(x):9} -> {label(y):9} | {hits(x)} -> {hits(y)} | {same}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("run")
    p.add_argument("name")
    p.add_argument("--provider", default="gemini")
    p.add_argument("--model")
    p.add_argument("--replay", help="Reuse the same ordered passages from a previous run")
    commands.add_parser("review").add_argument("name")
    p = commands.add_parser("compare")
    p.add_argument("first")
    p.add_argument("second")
    args = parser.parse_args()
    if args.command == "run":
        run(args)
    elif args.command == "review":
        review(read(args.name))
    else:
        compare(read(args.first), read(args.second))