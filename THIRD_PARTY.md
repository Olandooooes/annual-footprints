# Optional third-party backends

The skill ZIP contains this project's Python orchestrator and adapters, not copies of these runtimes. `setup` explicitly installs pinned npm packages in the private workspace; their code and licensing remain separate.

| Package | Pinned version | Upstream | License | Use |
|---|---|---|---|---|
| `@agent-wechat/cli` | 4.3.0 | [thisnick/agent-wechat](https://github.com/thisnick/agent-wechat) | MIT | Authenticated own Moments album and media |
| `@jackwener/opencli` | 2.1.0 | [jackwener/opencli](https://github.com/jackwener/opencli) | Apache-2.0 | Browser login and own creator content |

Review each upstream's license and sign-in behavior before use. Automatic setup does not authorize attaching official WeChat profile files, bypassing CAPTCHA, approving browser permissions, or accessing another person's account. Backend updates require command/schema validation and tests before changing pins. Network access, upstream availability and account visibility remain external dependencies.
