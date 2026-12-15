#!/usr/bin/env python3
"""Per-phase token / AI-credit accounting for Copilot CLI sessions.

Reads `session.usage_record` events from one or more session `events.jsonl`
files, buckets them into phases and work steps by timestamp, and rewrites the
usage tables inside the effort report.

  token_usage.py --state <phases.json> mark "<phase name>" [--at ISO8601]
  token_usage.py --state <phases.json> close-phase [--at ISO8601]
  token_usage.py --state <phases.json> add-step "<step name>" --start ISO8601 [--end ISO8601]
  token_usage.py --state <phases.json> add-session <events.jsonl>
  token_usage.py --state <phases.json> report [--md <report.md>]

A phase runs from its marker to the next marker, or until explicitly closed.
Records are de-duplicated by usageId, so re-running is idempotent.
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

START, END = "<!-- TOKEN_TABLE_START -->", "<!-- TOKEN_TABLE_END -->"


def parse_ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def now_iso():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def duration_seconds(start, end):
    return max(0, int((end - start).total_seconds()))


def format_duration(seconds, ongoing=False):
    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours or days:
        parts.append(f"{hours}h")
    if minutes or hours or days:
        parts.append(f"{minutes}m")
    if seconds or not parts:
        parts.append(f"{seconds}s")
    return " ".join(parts) + (" (in progress)" if ongoing else "")


def load(path):
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else {
        "sessions": [], "phases": [], "steps": []}


def save(path, state):
    Path(path).write_text(json.dumps(state, indent=2) + "\n")


def records(state):
    seen = {}
    for ev_path in state["sessions"]:
        with open(ev_path) as fh:
            for line in fh:
                if '"session.usage_record"' not in line:
                    continue
                ev = json.loads(line)
                u = ev["data"]["usage"]
                uid = u.get("accounting", {}).get("usageId", ev["id"])
                seen[uid] = (parse_ts(ev["timestamp"]), u)
    return sorted(seen.values(), key=lambda r: r[0])


def empty():
    return dict(calls=0, input=0, output=0, cache_read=0, cache_write=0,
                reasoning=0, nano_aiu=0, premium_requests=0.0)


def add(acc, u):
    acc["calls"] += 1
    acc["input"] += u.get("inputTokens", 0)
    acc["output"] += u.get("outputTokens", 0)
    acc["cache_read"] += u.get("cacheReadTokens", 0)
    acc["cache_write"] += u.get("cacheWriteTokens", 0)
    acc["reasoning"] += u.get("reasoningTokens", 0)
    acc["nano_aiu"] += u.get("copilotUsage", {}).get("totalNanoAiu", 0)
    if u.get("initiator") == "user":
        acc["premium_requests"] += u.get("cost", 0.0)


def aggregate_ranges(state, ranges):
    buckets = [empty() for _ in ranges]
    models, initiators = [set() for _ in ranges], [set() for _ in ranges]
    for ts, u in records(state):
        for i, interval in enumerate(ranges):
            start = parse_ts(interval["start"])
            end = parse_ts(interval["end"]) if interval.get("end") else None
            if ts >= start and (end is None or ts < end):
                add(buckets[i], u)
                models[i].add(u.get("modelDisplayName") or u.get("model", "unknown"))
                initiators[i].add(u.get("initiator", "unknown"))
                break
    return buckets, models, initiators


def aggregate_phases(state):
    phases = state["phases"]
    buckets = [empty() for _ in phases]
    models, initiators = [set() for _ in phases], [set() for _ in phases]
    starts = [parse_ts(p["start"]) for p in phases]
    for ts, u in records(state):
        idx = next((i for i in range(len(starts) - 1, -1, -1)
                    if ts >= starts[i] and
                    (not phases[i].get("end") or ts < parse_ts(phases[i]["end"]))), None)
        if idx is not None:
            add(buckets[idx], u)
            models[idx].add(u.get("modelDisplayName") or u.get("model", "unknown"))
            initiators[idx].add(u.get("initiator", "unknown"))
    return buckets, models, initiators


def phase_duration(phase, now):
    start = parse_ts(phase["start"])
    end = parse_ts(phase["end"]) if phase.get("end") else now
    seconds = duration_seconds(start, end)
    return format_duration(seconds, ongoing=not phase.get("end")), seconds


def render(state):
    buckets, models, initiators = aggregate_phases(state)
    total = empty()
    for b in buckets:
        for k in total:
            total[k] += b[k]

    now = parse_ts(now_iso())

    def row(name, duration, b, model_names=(), roles=()):
        # "Input" from the API includes cache reads/writes; fresh = input - cached.
        fresh = b["input"] - b["cache_read"] - b["cache_write"]
        model_text = ", ".join(sorted(model_names)) or "–"
        agent_text = "Copilot SDK main agent"
        if "user" in roles:
            agent_text += " (user + agent requests)"
        elif roles:
            agent_text += " (agent requests)"
        else:
            agent_text = "–"
        return (f"| {name} | {duration} | {model_text} | {agent_text} | {b['calls']} | {b['input']:,} | {fresh:,} | {b['cache_read']:,} | "
                f"{b['cache_write']:,} | {b['output']:,} | {b['input'] + b['output']:,} | "
                f"{b['nano_aiu'] / 1e9:,.2f} | {b['premium_requests']:g} |")

    out = ["| Phase | Elapsed wall time | Model(s) | Agent / request origin | API calls | Input tokens (total) | of which fresh | of which cache-read | "
           "of which cache-write | Output tokens | Total tokens | AI credits (AIU) | Premium requests |",
           "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    phase_seconds = 0
    for p, b, model_set, roles in zip(state["phases"], buckets, models, initiators):
        duration, seconds = phase_duration(p, now)
        phase_seconds += seconds
        out.append(row(p["name"], duration, b, model_set, roles))
    out.append(row("**Cumulative**", format_duration(phase_seconds), total,
                   set().union(*models) if models else set(),
                   set().union(*initiators) if initiators else set()))
    out.append("")
    step_buckets, step_models, step_roles = aggregate_ranges(state, state.get("steps", []))
    out.extend(["### Work-step usage (the API calls attributed to each recorded step)",
                "",
                "| Work step | Model(s) | Agent / request origin | API calls | Input tokens | Output tokens | Total tokens | AI credits (AIU) |",
                "|---|---|---|---:|---:|---:|---:|---:|"])
    for step, b, model_set, roles in zip(state.get("steps", []), step_buckets, step_models, step_roles):
        fresh = b["input"] - b["cache_read"] - b["cache_write"]
        out.append(f"| {step['name']} | {', '.join(sorted(model_set)) or '–'} | "
                   f"{'Copilot SDK main agent' + (' (user + agent requests)' if 'user' in roles else ' (agent requests)' if roles else '') or '–'} | "
                   f"{b['calls']} | {b['input']:,} (fresh {fresh:,}; cache-read {b['cache_read']:,}; cache-write {b['cache_write']:,}) | "
                   f"{b['output']:,} | {b['input'] + b['output']:,} | {b['nano_aiu'] / 1e9:,.2f} |")
    out.append("")
    out.append(f"_Generated {now_iso()} from {len(state['sessions'])} session log(s); "
               f"phase start times are in `phases.json`._")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("mark")
    m.add_argument("name")
    m.add_argument("--at")
    c = sub.add_parser("close-phase")
    c.add_argument("--at")
    s = sub.add_parser("add-step")
    s.add_argument("name")
    s.add_argument("--start", required=True)
    s.add_argument("--end")
    a = sub.add_parser("add-session")
    a.add_argument("events")
    r = sub.add_parser("report")
    r.add_argument("--md")
    args = ap.parse_args()

    state = load(args.state)
    if args.cmd == "mark":
        marker = args.at or now_iso()
        marker_time = parse_ts(marker)
        if state["phases"]:
            previous = state["phases"][-1]
            previous_end = (parse_ts(previous["end"]) if previous.get("end")
                            else parse_ts(previous["start"]))
            if marker_time < previous_end:
                sys.exit("new phase start cannot overlap the previous phase")
            if not previous.get("end"):
                previous["end"] = marker
        state["phases"].append({"name": args.name, "start": marker})
        save(args.state, state)
    elif args.cmd == "close-phase":
        if not state["phases"] or state["phases"][-1].get("end"):
            sys.exit("there is no open phase to close")
        marker = args.at or now_iso()
        if parse_ts(marker) <= parse_ts(state["phases"][-1]["start"]):
            sys.exit("phase end must be later than its start")
        state["phases"][-1]["end"] = marker
        save(args.state, state)
    elif args.cmd == "add-step":
        start = parse_ts(args.start)
        end = parse_ts(args.end) if args.end else None
        if end and end <= start:
            sys.exit("step end must be later than start")
        steps = state.setdefault("steps", [])
        if steps and not steps[-1].get("end"):
            if start <= parse_ts(steps[-1]["start"]):
                sys.exit("new step start must be later than the previous step")
            steps[-1]["end"] = args.start
        steps.append({"name": args.name, "start": args.start, "end": args.end})
        save(args.state, state)
    elif args.cmd == "add-session":
        p = str(Path(args.events).resolve())
        if p not in state["sessions"]:
            state["sessions"].append(p)
        save(args.state, state)
    else:
        table = render(state)
        if not args.md:
            print(table)
            return
        md = Path(args.md)
        text = md.read_text()
        if START not in text or END not in text:
            sys.exit(f"{md} is missing {START} / {END} markers")
        text = re.sub(re.escape(START) + r".*?" + re.escape(END),
                      lambda _: f"{START}\n{table}\n{END}", text, flags=re.S)
        md.write_text(text)


if __name__ == "__main__":
    main()
