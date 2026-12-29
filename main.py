import argparse
import json
import re
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def show(result):
    print(f"\n{result.text}\n\n[{result.stopped} in {result.steps} steps]")


def get_llm(args, script):
    from core.llm import GeminiLLM, ScriptedLLM

    if args.demo:
        print("DEMO: answers are scripted, no AI is called.\n")
        return ScriptedLLM(script)
    return GeminiLLM(args.model)


def browser(args):
    from agents import browser as agent

    if args.demo:
        import demo

        server, url = demo.serve()
        result = agent.run(get_llm(args, demo.browser_script(url)), "Join the club", headless=args.headless, allowed_hosts=["127.0.0.1"])
        server.shutdown()
    else:
        hosts = re.findall(r"(?:https?://)?((?:[\w-]+\.)+[a-z]{2,})(?=[/\s:,.?!]|$)", args.task, re.I)
        result = agent.run(get_llm(args, []), args.task, headless=args.headless, allowed_hosts=hosts)
    show(result)


def repo(args):
    import demo
    from agents import repo_watch as agent

    root = ROOT / "evals/mini/shop" if args.demo else args.path
    _, result, path = agent.run(get_llm(args, demo.REPO_SCRIPT), root, args.since, out_dir=ROOT / "reports")
    show(result)
    print(f"Report: {path}")


def debate(args):
    import demo
    from agents import debate as agent

    question = demo.DEBATE_QUESTION if args.demo else args.question
    verdict, _ = agent.run(get_llm(args, demo.DEBATE_SCRIPT), question, 2 if args.demo else args.rounds)
    print("\n=== VERDICT ===")
    for key, value in verdict.items():
        print(f"{key.replace('_', ' ')}: {value}")


def secretary(args):
    import demo
    from agents import google_bridge, secretary as agent

    on_accept = None
    if args.google and not args.demo:
        data, on_accept = google_bridge.load_google_day(
            credentials_path=ROOT / "credentials.json",
            token_path=ROOT / "token.json",
        )
    else:
        data_path = ROOT / "evals/secretary/day1.json" if args.demo else Path(args.data)
        data = agent.load_data(data_path)
    sec, result, path = agent.run(
        get_llm(args, demo.SECRETARY_SCRIPT),
        data,
        out_dir=ROOT / "reports",
        on_accept=on_accept,
    )
    show(result)
    print(f"Brief: {path}")
    if args.notify:
        google_bridge.notify_mac(
            "Agent Trio · Daily Brief",
            f"Accepted {len(sec.accepted)} invite(s), {len(sec.important)} important email(s).",
        )


def eval_secretary(args):
    import demo
    from agents import secretary as agent

    all_answers = json.loads((ROOT / "evals/answers/secretary_all.json").read_text(encoding="utf-8"))
    days = ["day1"] if args.demo else sorted(all_answers)
    llm = get_llm(args, demo.SECRETARY_SCRIPT)
    scores = []
    for day in days:
        print(f"=== {day} ===")
        data = agent.load_data(ROOT / f"evals/secretary/{day}.json")
        sec, result, _ = agent.run(llm, data, approve=lambda _: False, out_dir=ROOT / "reports")
        if result.stopped != "done":
            sys.exit(f"{day} did not finish ({result.stopped}): {result.text}")
        s = agent.score(sec, all_answers[day])
        scores.append(s)
        print(json.dumps(s, indent=2))
    avg_p = sum(s["email_precision"] for s in scores) / len(scores)
    avg_r = sum(s["email_recall"] for s in scores) / len(scores)
    free_ok = sum(s["free_invites_accepted"] for s in scores)
    free_tot = sum(s["free_invites_total"] for s in scores)
    conf_ok = sum(s["conflicts_detected"] for s in scores)
    conf_tot = sum(s["conflicts_total"] for s in scores)
    print(f"\nsecretary ({len(scores)} day(s)): invites {free_ok}/{free_tot}, conflicts {conf_ok}/{conf_tot}, email precision {avg_p:.2f}, recall {avg_r:.2f}")


def eval_folder(name):
    return next(p for p in sorted((ROOT / "evals" / name).iterdir()) if p.is_dir() and not p.name.startswith((".", "__")))


def evaluate(args):
    import demo
    from agents import repo_watch as agent

    name = "mini" if args.demo else args.set
    runs = 1 if args.demo else args.runs
    answers = json.loads((ROOT / f"evals/answers/{name}.json").read_text(encoding="utf-8"))
    llm = get_llm(args, demo.REPO_SCRIPT)
    scores = []
    for n in range(1, runs + 1):
        print(f"Run {n} of {runs}")
        with tempfile.TemporaryDirectory() as tmp:
            source = eval_folder(name)
            copy = shutil.copytree(source, Path(tmp) / source.name, ignore=shutil.ignore_patterns("__pycache__"))
            watched, result, _ = agent.run(llm, copy, out_dir=ROOT / "reports")
        if result.stopped != "done":
            sys.exit(f"Run {n} did not finish ({result.stopped}): {result.text}\nNothing was saved to results.md.")
        scores.append(agent.score(watched.bugs, answers))
        print(json.dumps(scores[-1], indent=2))

    precision = sum(s["precision"] for s in scores) / runs
    recall = sum(s["recall"] for s in scores) / runs
    print(f"\n{name}: precision {precision:.2f}, recall {recall:.2f} (average of {runs})")
    if args.demo:
        return
    path = ROOT / "evals/results.md"
    if not path.exists():
        path.write_text("| Date | Set | Model | Runs | Precision | Recall | Note |\n|---|---|---|---|---|---|---|\n", encoding="utf-8")
    with path.open("a", encoding="utf-8") as f:
        f.write(f"| {datetime.now():%Y-%m-%d %H:%M} | {name} | {llm.model} | {runs} | {precision:.2f} | {recall:.2f} | {args.note} |\n")


def main(argv=None):
    try:
        from dotenv import load_dotenv

        load_dotenv(ROOT / ".env")
    except ImportError:
        pass

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--demo", action="store_true", help="run a scripted demo without an API key")
    common.add_argument("--model", help="Gemini model name")

    parser = argparse.ArgumentParser(description="Three agents, one hand-written loop.")
    sub = parser.add_subparsers(required=True)

    p = sub.add_parser("browser", parents=[common], help="do a task in a real browser")
    p.add_argument("task", nargs="?")
    p.add_argument("--headless", action="store_true")
    p.set_defaults(run=browser, needs="task")

    p = sub.add_parser("repo", parents=[common], help="review a repo and write a bug report")
    p.add_argument("path", nargs="?")
    p.add_argument("--since", default="24 hours ago")
    p.set_defaults(run=repo, needs="path")

    p = sub.add_parser("debate", parents=[common], help="proposer vs critic, then a judge")
    p.add_argument("question", nargs="?")
    p.add_argument("--rounds", type=int, default=2, choices=range(1, 5))
    p.set_defaults(run=debate, needs="question")

    p = sub.add_parser("secretary", parents=[common], help="auto-accept free invites, ask on conflicts, brief Gmail/School")
    p.add_argument("--data", default=str(ROOT / "evals/secretary/day1.json"), help="JSON file with calendar + email data")
    p.add_argument("--google", action="store_true", help="use live Google Calendar and Gmail via OAuth")
    p.add_argument("--notify", action="store_true", help="send a macOS notification when done")
    p.set_defaults(run=secretary, needs=None)

    p = sub.add_parser("eval-secretary", parents=[common], help="score the secretary agent on multi-day offline scenarios")
    p.set_defaults(run=eval_secretary, needs=None)

    p = sub.add_parser("eval", parents=[common], help="score the repo agent on planted bugs")
    p.add_argument("--set", default="dev", choices=["mini", "dev", "dev_hard", "clean", "test"])
    p.add_argument("--runs", type=int, default=3, choices=range(1, 11))
    p.add_argument("--note", default="", help="what changed since the last run")
    p.set_defaults(run=evaluate, needs=None)

    args = parser.parse_args(argv)
    if args.needs and not args.demo and not getattr(args, args.needs):
        parser.error(f"give a {args.needs}, or add --demo")
    args.run(args)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nStopped.")
    except Exception as e:
        sys.exit(f"\nFailed: {type(e).__name__}: {str(e)[:600]}")
