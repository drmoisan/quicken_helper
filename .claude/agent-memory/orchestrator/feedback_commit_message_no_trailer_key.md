---
name: feedback-commit-message-no-trailer-key
description: Never write the words of a forbidden trailer key (Claude-Session) anywhere in a commit message body, even in prose describing the trailer
metadata:
  type: feedback
---

Do not name the forbidden trailer key in commit message prose. Describe it as "the session-link trailer" instead.

**Why:** on #68 (2026-12-06) an orchestrator commit body mentioned the key while describing the accepted deviation. It carried no trailer line, but the epic check `git log --grep=<key>` matches any body text, so the commit was flagged alongside the two genuinely offending commits and could not be rewritten (force push is refused).

**How to apply:** before `git commit -F`, check the message file contains neither the key nor a session URL. The same applies to delegation prompts that ask agents to write commit messages. Related: [[project-prepared-epic-child-checkpoint]].
