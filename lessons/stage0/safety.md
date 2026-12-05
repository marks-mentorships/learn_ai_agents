# Safety and good habits

An agent can run any command you can. Set limits before you hand it the keys.

![The agent works inside a small blast radius of a dev target, an XSMALL warehouse, a limit and a read-only role, and it has no write grant on prod.](../../images/stage0/safety/blast_radius.png)

- **No prod writes.** Give it a dev target and a role that cannot write to production.
- **No secrets in chat.** Keep keys in env vars or a secrets manager, never in prompts or committed files.
- **Review before commit.** Read the diff. Run the tests yourself.
- **Watch cost.** Agents can loop on big queries. Use an XSMALL warehouse and `limit` when exploring.
- **Keep learning the basics.** You can only catch a wrong answer if you know what a right one looks like.

Next, meet the coding agent that Snowflake builds into its own tools.
