#!/bin/sh
# icloud-mcp server wrapper. Copy next to the icloud-mcp binary and make it
# executable. Pick ONE access level below: read-only (default) or full access.
#
# Secrets are NOT in this file. The Apple ID email, the app-specific password
# and the iCloud mail address live in 0600 files under a credential directory
# (default /root/.icloud-mcp on a server, ~/.config/icloud-mcp on a personal
# machine) and are read through file:// URLs. Change CRED_DIR to match.
CRED_DIR="/root/.icloud-mcp"

export ICLOUD_EMAIL="file://${CRED_DIR}/email"
export ICLOUD_PASSWORD="file://${CRED_DIR}/password"
export ICLOUD_MAIL_ADDRESS="file://${CRED_DIR}/mail-address"

# --- Access level: read-only (default) ---
# Domains picked at install: all three by default. To drop a domain,
# remove its tokens from ICLOUD_MCP_PERMISSIONS below. Calendar has no
# on/off switch of its own: it is included exactly when its tokens are
# listed. Contacts and Mail also have enable flags further below.
export ICLOUD_MCP_READ_ONLY="true"
export ICLOUD_MCP_PERMISSIONS="calendar.read,contacts.read,mail.read"
export ICLOUD_MCP_CONFIRM_EFFECTS="off"

# --- Access level: full access (Linux) ---
# Uncomment this block AND comment out the read-only block above to grant
# full access. Only do this when the user explicitly asks for it.
# The permission list below is all three domains; drop a domain's tokens
# to drop it, and set ICLOUD_MCP_ENABLE_CONTACTS / ICLOUD_MCP_ENABLE_MAIL
# below to match. The mail gates, SMTP recipients and Drafts mailbox only
# apply when Mail is picked.
# export ICLOUD_MCP_READ_ONLY="false"
# export ICLOUD_MCP_PERMISSIONS="calendar.read,calendar.write,calendar.delete,calendar.schedule,calendar.collections,calendar.collections.delete,contacts.read,contacts.write,contacts.delete,mail.read,mail.mutate,mail.trash,mail.send,mail.archive,mail.attachments.read,mail.attachments.send,mail.drafts,mail.mailboxes.write,mail.mailboxes.delete"
# export ICLOUD_MCP_ENABLE_MAIL_WRITE="true"
# export ICLOUD_MCP_ENABLE_MAIL_SEND="true"
# export ICLOUD_MCP_SMTP_ALLOWED_RECIPIENTS="*"
# export ICLOUD_MCP_DRAFTS_MAILBOX="Drafts"
# export ICLOUD_MCP_CONFIRM_EFFECTS="off"

export ICLOUD_MCP_ENABLE_CONTACTS="true"
export ICLOUD_MCP_ENABLE_MAIL="true"
export ICLOUD_MCP_DEFAULT_TZ="Africa/Cairo"
export ICLOUD_MCP_LOG_LEVEL="error"

# Reminders, iCloud Drive and Photos need macOS 14+ and the signed helper app.
# They stay disabled here. On a Mac, enable them only with the helper installed.

exec "$(dirname "$0")/icloud-mcp" "$@"
