# iCloud Connector for Muse

## What this is

Install the ThomasCrouzet `icloud-mcp` server so Muse can read and, when the user explicitly allows it, change the user's iCloud Mail, Calendar and Contacts. Mail goes over IMAP and SMTP, Calendar over CalDAV, Contacts over CardDAV. The server is one Go binary with read-only defaults and one explicit permission per effect.

Use this skill when the user asks Muse to install, set up or connect iCloud, iCloud Mail, or this repo's iCloud connector. Do not use it for Apple Health, Apple Music, or any other Apple service.

## Before you start

- The user needs an Apple Account with two-factor authentication and an active `@icloud.com`, `@me.com` or `@mac.com` address for Mail.
- The user needs an app-specific password, made at account.apple.com under Sign-In and Security, then App-Specific Passwords. Never use the main Apple Account password. Never ask for the main password.
- Decide the host with the user. The server runs on Linux and macOS. Mail, Calendar and Contacts work on both. Reminders, iCloud Drive and Photos need macOS 14 or later and the signed helper app, and this skill does not set those up.
- Decide the access level with the user. Default to read-only. Use full access only when the user explicitly says so, and say plainly what full access allows: creating, editing and deleting events, contacts and mailboxes, moving and trashing mail, and sending mail to any recipient.

## Install the server

- Check the machine first: `uname -m` for the architecture (`x86_64` maps to `amd64`, `aarch64`/`arm64` maps to `arm64`) and the operating system (`linux` or `darwin`).
- Find the latest release without the GitHub API, because shared egress IPs hit its rate limit. List tags and take the newest by version sort.

```sh
git ls-remote --tags https://github.com/ThomasCrouzet/icloud-mcp.git \
  | grep -o 'refs/tags/v[0-9.]*$' | sed 's|refs/tags/||' | sort -V | tail -1
```

- Download the release archive and its checksums file into an install directory such as `/opt/icloud-mcp` (needs root) or `~/.local/share/icloud-mcp`. The asset names follow this pattern, with `<version>` such as `v1.11.0` and `<os>-<arch>` such as `linux-amd64`.

```text
icloud-mcp-<version>-<os>-<arch>.tar.gz
icloud-mcp-<version>-checksums.txt
https://github.com/ThomasCrouzet/icloud-mcp/releases/download/<version>/icloud-mcp-<version>-<os>-<arch>.tar.gz
```

- Verify the SHA-256 checksum before extracting. Never run an unverified binary.

```sh
sha256sum -c --ignore-missing icloud-mcp-<version>-checksums.txt
tar xzf icloud-mcp-<version>-<os>-<arch>.tar.gz
./icloud-mcp -version
```

- Copy `server/run.sh` from this repo next to the binary and make it executable. It sets the configuration and execs the binary. Edit only the permission section to match the access level the user chose.

## Configure access

- Read-only. Set `ICLOUD_MCP_READ_ONLY=true`, leave `ICLOUD_MCP_PERMISSIONS` empty, and enable the domains. Reads only, no writes, no sends.

```sh
ICLOUD_MCP_ENABLE_CONTACTS=true
ICLOUD_MCP_ENABLE_MAIL=true
ICLOUD_MCP_DRAFTS_MAILBOX=Drafts
ICLOUD_MCP_DEFAULT_TZ=<the user's IANA timezone>
```

- Full access on Linux. Set `ICLOUD_MCP_READ_ONLY=false` and this exact permission list, which is every calendar, contacts and mail permission the Linux build supports. Leave Reminders, Drive and Photos out: they need a Mac and the server fails its doctor check on Linux when they are enabled.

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
- List the tools through the client and check the count and the read-only flag. A full-access Linux install exposes 42 tools with `readOnly` false. A read-only install exposes fewer tools and `readOnly` true.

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
- [Upstream icloud-mcp](https://github.com/ThomasCrouzet/icloud-mcp) for the server's own documentation.
