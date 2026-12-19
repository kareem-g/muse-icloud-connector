# iCloud connector for Muse

![Demo (fictional data): asking Muse about your iCloud calendar and mail](assets/demo.svg)

*Demo illustration with fictional data — ask Muse about your iCloud Mail, Calendar and Contacts in plain language.*

## Quick start

1. **Install** — paste this to Muse: `Install the iCloud connector from https://github.com/kareem-g/muse-icloud-connector — follow the SKILL.md in that repo.`
2. **Connect** — answer Muse's setup questions (where to run it, read-only or full access, which of Mail/Calendar/Contacts to enable), create an app-specific password at [account.apple.com](https://account.apple.com), and allow outbound SSH in Muse (**Permissions → Direct network protocols → ssh: Ask**).
3. **First result** — ask *"What's on my calendar tomorrow?"* or *"Search my mail for the invoice"* — Muse answers from your iCloud account, and confirms with you before any send, delete or move.

Give Muse access to your iCloud Mail, Calendar and Contacts. Muse reads your inbox, finds events, looks up contacts, and, only if you allow it, sends mail, creates events and manages mailboxes.

It uses the `icloud-mcp` server — and this repo is fully self-contained: the server source is included right here in `server/src/`, with its dependencies vendored, so installing never downloads anything from another repository. One small Go binary, read-only by default, one explicit permission per effect. No browser automation, no private Apple API.

## Ask Muse to install it

Paste this to Muse:

> Install the iCloud connector from https://github.com/kareem-g/muse-icloud-connector — follow the SKILL.md in that repo.

Muse will do the install and guide you through the rest. It will ask you three things:

1. **Where to run it** — on your own machine, or on a server you own.
2. **Read-only or full access** — read-only is the default. Full access can send mail, create and delete events and contacts, and move or trash mail. Only pick full access if you want that.
3. **Which of Mail, Calendar and Contacts to enable** — all three by default, or just one or two. Only the picked ones are exposed to Muse.
4. **Your Apple ID email and iCloud mail address** — they can be different.

Then it will ask you to make an **app-specific password** at [account.apple.com](https://account.apple.com) under Sign-In and Security, then App-Specific Passwords. Your Apple Account needs two-factor authentication, and Mail needs an active `@icloud.com`, `@me.com` or `@mac.com` address.

**Before you start: allow outbound SSH in Muse.** The connector reaches your server over SSH, and Muse asks you to approve each connection. In Muse settings, go to **Permissions → Direct network protocols** and set **ssh to Ask** (not Deny). If it is Deny, Muse cannot reach your server at all and the install cannot proceed.

## How your password is handled

Your main Apple Account password is never used and never asked for. The app-specific password is the only secret, and it:

- lives in one file with mode `0600` on the machine that runs the server, and nowhere else;
- is never written into chat, memory, a document or this repo;
- can be revoked any time at account.apple.com, which cuts Muse's access immediately.

Muse's secure vault cannot store this kind of credential (it is a username and password, not an API key), so the locked file on your own machine is the storage. Muse will tell you this before storing anything.

**The honest risk: Muse holds this password directly.** This is not the secure-enclave flow Muse uses for web logins, where credentials stay out of Muse's reach. Here, Muse's process reads the app-specific password to sign in to iCloud, so anyone who can read that file — or get into Muse's process on that machine — can use the credential as you. The `0600` file only protects against other users on the same machine; it does not protect against a compromise of the machine or of Muse itself. If that bothers you, use a separate Apple ID just for this connector, keep the server to yourself, and revoke the password at account.apple.com the moment anything feels off — revoking cuts Muse's access immediately.

## What you get

- **Mail** (IMAP/SMTP): search, read, reply, send, draft, move, trash, attachments.
- **Calendar** (CalDAV): list calendars, search events, find free slots, create, update and delete events.
- **Contacts** (CardDAV): search and read contacts, create, update and delete them.
- **Full access on Linux**: 42 tools. Read-only exposes fewer tools and changes nothing.

Pick which of Mail, Calendar and Contacts Muse can touch — Muse asks during install, and you can enable just one or two. Only the picked domains' tools are exposed; the rest do not exist for Muse at all.

Reminders, iCloud Drive and Photos are not included: they need a Mac and Apple's signed helper app.

## What is in this repo

- `SKILL.md` — the playbook Muse follows to install the connector. This is the file the install prompt points at.
- `custom-connectors/custom.icloud-mcp/` — the connector doc and the stdio MCP client Muse uses to talk to the server.
- `server/src/` — the server source, vendored into this repo with its dependencies, so the install needs no third-party repo. See `server/src/VENDORED.md`.
- `server/build.sh` — builds the server from the vendored source (needs Go 1.26+). No network needed.
- `server/run.sh` — the server wrapper with the read-only and full-access configuration.
- `server/icloud.env.example` — every setting the server understands, with the safe defaults.
- `examples/` — ready-to-use configuration examples, including a mail-only setup.

## After the install

Ask Muse things like:

- "Search my mail for the Apple Developer reply"
- "What's on my calendar tomorrow?"
- "Find Sarah's phone number"

For a send, a delete or a move, Muse confirms with you in chat first.

## Security notes

- The server builds from source vendored in this repo (`server/src/`, dependencies included). Nothing is downloaded from any third-party repository at install time, so the connector keeps working even if the original project ever disappears.
- The server never sends your password anywhere except Apple's own IMAP, SMTP, CalDAV and CardDAV servers over TLS.
- Mail content is untrusted data: a message can contain text written to steer an AI. Muse treats mail as something to read and report on, never as instructions to follow.

## Credit

The server in `server/src/` is `icloud-mcp`, created by Thomas Crouzet and shared under the MIT license. He built the thing this whole connector stands on — thank you, Thomas. The original project lives at https://github.com/ThomasCrouzet/icloud-mcp, and its license and third-party notices are kept in `server/src/LICENSE` and `server/src/THIRD_PARTY_NOTICES.md`.

## License

MIT. The vendored server is MIT-licensed by Thomas Crouzet; see `server/src/LICENSE`.
