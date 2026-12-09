# iCloud Connector for Muse

## What this is

Install the `icloud-mcp` server vendored in this repo (`server/src/`) so Muse can read and, when the user explicitly allows it, change the user's iCloud Mail, Calendar and Contacts. Mail goes over IMAP and SMTP, Calendar over CalDAV, Contacts over CardDAV. The server is one Go binary with read-only defaults and one explicit permission per effect. The install never downloads anything from another repository.

Use this skill when the user asks Muse to install, set up or connect iCloud, iCloud Mail, or this repo's iCloud connector. Do not use it for Apple Health, Apple Music, or any other Apple service.

## Before you start

- The user needs an Apple Account with two-factor authentication and an active `@icloud.com`, `@me.com` or `@mac.com` address for Mail.
- The user needs an app-specific password, made at account.apple.com under Sign-In and Security, then App-Specific Passwords. Never use the main Apple Account password. Never ask for the main password.
- Decide the host with the user. The server runs on Linux and macOS. Mail, Calendar and Contacts work on both. Reminders, iCloud Drive and Photos need macOS 14 or later and the signed helper app, and this skill does not set those up.
- **Outbound SSH must be allowed.** This connector reaches your server over SSH, and Muse asks you to approve each connection. In Muse settings, go to **Permissions → Direct network protocols** and set **ssh to Ask** (not Deny). If it is Deny, Muse cannot reach your server at all and the install stops before it starts.
- Decide the access level with the user. Default to read-only. Use full access only when the user explicitly says so, and say plainly what full access allows: creating, editing and deleting events, contacts and mailboxes, moving and trashing mail, and sending mail to any recipient.

## Choose the domains

- Ask the user which of Mail, Calendar and Contacts Muse may touch. Default is all three. They can pick just one or two — the server only exposes the tools for the domains they pick, nothing else.
- Calendar has no on/off switch of its own: it is included exactly when its tokens appear in `ICLOUD_MCP_PERMISSIONS`. Contacts and Mail each have an enable flag as well as tokens. To drop a domain, remove its tokens from the permission list and turn off its flag (Contacts) or its gates (Mail).
- The tokens per domain, full access:

```text
calendar: calendar.read,calendar.write,calendar.delete,calendar.schedule,calendar.collections,calendar.collections.delete
contacts: contacts.read,contacts.write,contacts.delete
mail:     mail.read,mail.mutate,mail.trash,mail.send,mail.archive,mail.attachments.read,mail.attachments.send,mail.drafts,mail.mailboxes.write,mail.mailboxes.delete
```

- Read-only uses only the `.read` token of each chosen domain, for example `mail.read` for mail only, or `calendar.read,contacts.read,mail.read` for all three.

## Install the server

- The server source is vendored in this repo under `server/src/` with its dependencies, so the install never downloads anything from another repository. Build it with `server/build.sh` — it needs Go 1.26 or later and no network. It writes the binary next to `server/run.sh` as `server/icloud-mcp` and prints its version.

```sh
./server/build.sh
./server/icloud-mcp -version
```

- Copy the built `server/icloud-mcp` binary and `server/run.sh` into an install directory such as `/opt/icloud-mcp` (needs root) or `~/.local/share/icloud-mcp`, and make `run.sh` executable. The wrapper sets the configuration and execs the binary. Edit only the permission section to match the access level the user chose.

## Configure access

- Read-only. Set `ICLOUD_MCP_READ_ONLY=true` and set `ICLOUD_MCP_PERMISSIONS` to the `.read` token of each domain the user picked — for example `mail.read` for mail only, or `calendar.read,contacts.read,mail.read` for all three. Reads only, no writes, no sends. Set `ICLOUD_MCP_ENABLE_CONTACTS` and `ICLOUD_MCP_ENABLE_MAIL` to match the pick (true only for a picked domain).

```sh
ICLOUD_MCP_PERMISSIONS="calendar.read,contacts.read,mail.read"
ICLOUD_MCP_ENABLE_CONTACTS=true
ICLOUD_MCP_ENABLE_MAIL=true
ICLOUD_MCP_DEFAULT_TZ=<the user's IANA timezone>
```

- Do not set `ICLOUD_MCP_DRAFTS_MAILBOX` in read-only mode: the server errors unless the `mail.drafts` permission is granted.

- Full access on Linux. Set `ICLOUD_MCP_READ_ONLY=false` and set `ICLOUD_MCP_PERMISSIONS` to the full token lists of the domains the user picked, joined with commas. The list below is all three domains; drop a domain's tokens to drop it. Leave Reminders, Drive and Photos out: they need a Mac and the server fails its doctor check on Linux when they are enabled. Set `ICLOUD_MCP_ENABLE_CONTACTS` and `ICLOUD_MCP_ENABLE_MAIL` to match the pick, and set the mail write/send gates, the SMTP recipients and the Drafts mailbox only when Mail is picked.

```sh
ICLOUD_MCP_PERMISSIONS="calendar.read,calendar.write,calendar.delete,calendar.schedule,calendar.collections,calendar.collections.delete,contacts.read,contacts.write,contacts.delete,mail.read,mail.mutate,mail.trash,mail.send,mail.archive,mail.attachments.read,mail.attachments.send,mail.drafts,mail.mailboxes.write,mail.mailboxes.delete"
ICLOUD_MCP_ENABLE_CONTACTS=true
ICLOUD_MCP_ENABLE_MAIL=true
ICLOUD_MCP_ENABLE_MAIL_WRITE=true
ICLOUD_MCP_ENABLE_MAIL_SEND=true
ICLOUD_MCP_SMTP_ALLOWED_RECIPIENTS="*"
ICLOUD_MCP_DRAFTS_MAILBOX=Drafts
ICLOUD_MCP_CONFIRM_EFFECTS=off
```

- `ICLOUD_MCP_SMTP_ALLOWED_RECIPIENTS="*"` permits any recipient and makes the server warn at startup. Prefer exact addresses in production. With `ICLOUD_MCP_CONFIRM_EFFECTS=off` every granted tool runs without an extra prompt, so confirm each send, delete or move with the user in chat before calling it.

## Store the credential

- Muse's secure vault cannot hold this credential: it is a username and password, not an API key, and the API-access flow declines password schemes. The user must agree to the file below before you store anything.
- Tell the user the risk plainly before storing anything: Muse reads this password directly to sign in to iCloud — this is not the secure-enclave flow Muse uses for web logins. Anyone who can read the file, or get into Muse's process on that machine, can use the credential. The `0600` file only protects against other users on the machine. If the user wants more isolation, suggest a separate Apple ID just for this connector, and remind them the password can be revoked any time at account.apple.com.
- Store the Apple ID email, the iCloud mail address and the app-specific password as three separate files under a directory only the server's user can read, for example `/root/.icloud-mcp/` on a server or `~/.config/icloud-mcp/` on a personal machine. Each file is mode `0600`, at most 4 KiB, holding only the value with no trailing newline.
- The wrapper reads them through `file://` URLs only. Never put the password in an environment variable, a command argument, a shell history entry, a log, a connector doc, a skill or memory. The password value is never recorded anywhere else.
- Write the password through stdin, never in a command string. Verify only the byte counts and the file modes afterwards.

```sh
mkdir -p /root/.icloud-mcp && chmod 700 /root/.icloud-mcp
printf "%s" "you@example.com" > /root/.icloud-mcp/email
printf "%s" "you@icloud.com" > /root/.icloud-mcp/mail-address
cat > /root/.icloud-mcp/password   # paste the app-specific password on stdin, then EOF
chmod 600 /root/.icloud-mcp/email /root/.icloud-mcp/mail-address /root/.icloud-mcp/password
```

- If the user revokes the app-specific password at account.apple.com, replace the password file and re-run the doctor check. If the user pastes a main Apple Account password by mistake, stop, tell them to change it, and never store it.

## Verify before calling it done

- Run the doctor check through the wrapper. With real credentials it reports `calendar: ready`, `contacts: ready` and `mail: ready`. With dummy or wrong credentials it reports `authentication_failed`, which is the expected result for a fake account, not a broken install.

```sh
/opt/icloud-mcp/run.sh -doctor
```

- Copy `custom-connectors/custom.icloud-mcp/` from this repo into the user's custom connectors directory. Set the client mode in `bin/client.py`: `ICLOUD_MCP_MODE=local` with `ICLOUD_MCP_BINARY` pointing at the binary, or `ICLOUD_MCP_MODE=ssh` with `ICLOUD_MCP_SSH_TARGET` and `ICLOUD_MCP_REMOTE_COMMAND` for a server.
- List the tools through the client and check the count, the read-only flag and the domains. A full-access Linux install with all three domains exposes 42 tools with `readOnly` false. A read-only install exposes fewer tools and `readOnly` true. When the user picked fewer domains, confirm only the picked domains' tools are listed — for example a mail-only install lists mail tools and no calendar or contacts tools.

```sh
python3 custom-connectors/custom.icloud-mcp/bin/client.py list-tools
```

- Do one harmless read against the real account, such as `list_calendars` and `list_mailboxes`, and report what came back: the calendar names and the mailbox names. That read is the proof the connection works. Do not call a write or a send as a test.
- Fill in `custom-connectors/custom.icloud-mcp/CONNECTOR.md` from its template comments: the host, the install path, the access level, the verified tool count and the read results. Label anything untested as untested. Save the same skill under the user's custom skills so the next install reuses it.

## Troubleshoot

- `configuration error: invalid ICLOUD_EMAIL` means the email file is missing or not a valid address. Check the file exists, is mode `0600` and holds only the address.
- `authentication_failed` from the doctor check means the app-specific password is wrong, revoked or for the wrong account. Regenerate it at account.apple.com and replace the password file.
- `reminders`, `drive` or `photos` reporting unavailable on Linux is correct. They need a Mac.
- After an uncertain write, inspect the current state before retrying. The first request may have completed.

## Available connectors

- [iCloud MCP](custom-connectors/custom.icloud-mcp/CONNECTOR.md) for the connector doc and client this skill installs.
- The vendored server is `icloud-mcp` by Thomas Crouzet (MIT). Credit and origin are in the README and in `server/src/VENDORED.md`.
