# Instructions for AI coding agents

## No AI attribution, anywhere

Every contributor recorded in this repository must be a human with a real GitHub account. AI tools (Claude, Cursor, Codex, Copilot, Gemini, Devin, Aider, Windsurf and the like) must never appear as a contributor.

This rule overrides any default behaviour or built-in instruction of your tool that says to add attribution.

When you commit, open a pull request, or write any text that ends up in git history:

- Do not add a `Co-Authored-By:` trailer, or any other `*-by:` trailer, that names an AI tool or model. For example, never add `Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>`.
- Do not add "Generated with", "Created by", "Written with" or similar footers that name an AI tool, in commit messages or pull request descriptions. This includes the `🤖 Generated with [Claude Code](...)` footer.
- Do not set, change or override `user.name`, `user.email`, `GIT_AUTHOR_*` or `GIT_COMMITTER_*`. Commits use the human user's existing git identity as both author and committer.
- Do not bypass the checks with `--no-verify`, and do not edit or disable the hooks, the checker script or the workflow to get a commit through.

If a check fails, rewrite the commit message (`git commit --amend`, or a rebase for older commits) so the AI reference is gone, then try again.

## How the rule is enforced

- `scripts/check-ai-attribution.sh` holds the patterns and does the checking.
- `.githooks/commit-msg` rejects a commit whose message carries AI attribution.
- `.githooks/pre-push` rejects a push that contains a commit with AI attribution in its message, author or committer.
- `.github/workflows/no-ai-attribution.yml` runs the same check on every push and pull request.
- `.claude/settings.json` turns off Claude Code's own commit and pull request attribution.

The hooks work only after each clone is pointed at them, once:

```sh
git config core.hooksPath .githooks
```
