# iCloud MCP

- `custom.icloud-mcp` connects Muse to an iCloud account through the icloud-mcp server vendored in this repo (`server/src/`). It reaches mail over IMAP and SMTP, calendar over CalDAV and contacts over CardDAV — only for the domains the user picked at install time (Mail, Calendar, Contacts, any subset). Full access with all three exposes 42 tools on Linux; fewer domains expose fewer tools.

- The server runs with either read-only access or full access, as the user chose at install time. Full access exposes 42 tools on Linux, covering reads, writes, deletes, mail send and reply, drafts, attachments and mailbox management. Reminders, iCloud Drive and Photos are disabled because they need a Mac.

- Helpers live in `custom.icloud-mcp/bin/`. The helper is `client.py`, a stdio MCP client that spawns the server locally or over SSH and speaks JSON-RPC to it.

## Connect

- The credential is an Apple ID email plus an app-specific password, never the main Apple Account password. Muse's secure vault cannot hold it: it is a username and password, not an API credential.

- The user must agree to file storage before you store anything. Store the three values as separate files under a directory only the server's user can read, each mode `0600`, each at most 4 KiB, holding only the value with no trailing newline.

```sh
printf "%s" "you@example.com" > <credential-dir>/email
printf "%s" "you@icloud.com" > <credential-dir>/mail-address
cat > <credential-dir>/password   # app-specific password on stdin, then EOF
chmod 600 <credential-dir>/email <credential-dir>/mail-address <credential-dir>/password
```

- Never record the app-specific password in chat, memory, a connector doc or a skill. The server wrapper reads the three files through `file://` URLs only.

- Generate the app-specific password at account.apple.com, under Sign-In and Security, then App-Specific Passwords. The Apple ID needs two-factor authentication, and Mail needs an active `@icloud.com`, `@me.com` or `@mac.com` address.

## Server

- The binary is built from the vendored source in `server/src/` with `server/build.sh` (Go 1.26+, no network needed — dependencies are vendored). See `SKILL.md` for the exact install steps.

- The wrapper `server/run.sh` sets the configuration and execs the binary. It sets the access level the user chose, the enabled domains, the Drafts mailbox and the user's timezone. With full access it also sets the mail write and send gates on and allows any SMTP recipient, and it sets no confirmation gate, so every granted tool runs without an extra prompt. Confirm each send, delete or move with the user in chat before calling it.

- Reminders, iCloud Drive and Photos stay disabled unless the server runs on macOS 14 or later with the signed helper app.

## Use the client

- Configure the client with environment variables. `ICLOUD_MCP_MODE=local` spawns the binary on this machine at `ICLOUD_MCP_BINARY`. `ICLOUD_MCP_MODE=ssh` spawns it on a remote host at `ICLOUD_MCP_SSH_TARGET` with `ICLOUD_MCP_REMOTE_COMMAND`.

- List the tools the server exposes.

```sh
python3 custom.icloud-mcp/bin/client.py list-tools
```

- Call one tool. Write the arguments as one JSON object in a workspace file first, then pass its path.

```sh
python3 custom.icloud-mcp/bin/client.py call-tool --name search_messages --arguments-file /path/to/args.json
```

- The client refuses any tool name outside its `ALLOWED_TOOLS` list. That list holds the 42 tools of a full-access Linux install.

- A transport success is not a tool success. The client exits with status 1 when the result carries `isError`, and it reports a JSON-RPC error without replaying the call.

## Verified

- The install this repo was built from was verified live: vendored source v1.11.0 built offline, `icloud_capabilities` reporting `readOnly` false, 42 tools, and every capability group true. A doctor check with dummy credentials reports authentication failures, which is the expected result for a fake account. A harmless read of `list_calendars` and `list_mailboxes` against the real account is the proof the connection works.

- After an uncertain write, inspect the current state before retrying. The first request may have completed.

## Related skills

- [iCloud connector install skill](../../SKILL.md) for the install playbook this connector comes from.
- The server source is vendored from `icloud-mcp` by Thomas Crouzet (MIT). Credit and origin are in the README and in `server/src/VENDORED.md`.
