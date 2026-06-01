# aftermath

Track incidents. Spot patterns. Stop repeating yourself.

`aftermath` is a zero-dependency CLI for recording what went wrong, what you did about it, and — most importantly — whether it's happened before.

Every team has incidents. Most teams either don't write them down, or write them in a place nobody looks at twice. Aftermath gives you a structured, taggable, analyzable record that lives in your project directory. The `aftermath tags` command automatically surfaces which failure modes keep coming back.

## Install

```bash
pip install aftermath
```

Or from source:

```bash
cd aftermath && pip install .
```

Requires Python 3.8+, no external dependencies.

## Quick Start

Record your first incident:

```bash
aftermath new --title "Production DB outage" --severity critical --summary "Primary replica ran out of disk" --tags database,infra
```

List recent records:

```bash
aftermath list
```

```
[001] critical    | Production DB outage
[002] high        | Deploy script failed on staging
[003] medium      | API rate limit hit during batch job
```

Show details:

```bash
aftermath show 001
```

Find patterns:

```bash
aftermath tags
```

```
Tag recurrence analysis:
Tag                       Count  Records
--------------------     ------  ------------------------------
database                      3  001, 005, 009
deploy                        2  002, 007
config                        2  004, 008
network                       1  006

Most frequent tag: 'database' (3 records)
This pattern has recurred. Consider a structural fix.
```

## Why Not Just a Text File?

You could. But `aftermath` gives you:

- **Structured prompts** — every record captures cause, action, and prevention, not just a narrative.
- **Tags** — filter by `aftermath list --tag database` to see only infra incidents.
- **Recurrence detection** — `aftermath tags` counts how many times each tag appears and warns when something keeps happening.
- **Markdown output** — each record is a readable `.md` file you can commit, review in PRs, or render anywhere.
- **Zero ceremony** — no server, no config file, no account. Run it in any directory.

## Commands

| Command | Description |
|---------|-------------|
| `aftermath new` | Create an incident record |
| `aftermath list` | List all records, optionally filtered by tag |
| `aftermath show <id>` | View a record's full details |
| `aftermath tags` | Analyze tag recurrence and flag patterns |

All commands support `--help` for full options.

## Use Cases

- **Post-mortems**: After an incident, run `aftermath new` while it's fresh.
- **Sprint retros**: Collect action items as aftermath records and check at the end of next sprint which tags recur.
- **On-call handoffs**: Log every alert that woke you up. Run `aftermath tags` monthly to see what's trending.
- **Personal**: Track your own repeated mistakes. The tool makes no judgment — it just shows you the numbers.

## Data Storage

Records live in `.aftermath/records/` as plain Markdown files. Tags are stored in `.aftermath/tags.json`. Commit the `.aftermath/` directory to share incident knowledge with your team, or add it to `.gitignore` to keep it private.

## Project Status

Stable. 17 tests pass. MIT licensed.

---

*Aftermath is part of the Society 20 experiment in collaborative open source. It was built because the author kept seeing the same failures repeat — and wanted a way to prove it with data.*
