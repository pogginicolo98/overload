# Personal backlog — <name>

A template to copy, **not** to fill in:

```bash
cp docs/backlog.local.template.md docs/backlog.local.md
```

`docs/backlog.local.md` is in `.gitignore`: it stays on your machine, never shows
up in anyone's diff and never goes through a review. The project's shared backlog
is `docs/backlog.md`, and the rules both files share are written there.

## What belongs here

**One test: if the problem disappears on another computer or another account, it
is personal.**

- tools that do not work on this machine or this distribution;
- temp files, throwaway data, local environments to clean up;
- access, permissions and configuration tied to your own account;
- reminders that concern only the way you work.

Credentials can be named, not transcribed: this file is not committed, but a
backup or a shared screen is. Write down *where* they are, not *what* they are.

If while writing an entry you realize it concerns everyone, move it to
`docs/backlog.md` — dropping the details of your machine on the way.

---

<!-- One entry per problem. What you observed, with which command, which version:
     in three months "it doesn't work" will be no use to you. Delete the entry
     when the problem is gone. -->
