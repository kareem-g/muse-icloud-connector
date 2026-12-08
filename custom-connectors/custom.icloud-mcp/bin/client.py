#!/usr/bin/env python3
"""Muse client for the icloud-mcp server vendored in this repo.

The server is a local stdio MCP program, so this client spawns it and speaks
JSON-RPC over its stdin/stdout. No credential ever appears here: the server
reads the Apple ID, the app-specific password and the mail address from 0600
files through file:// URLs, as configured in server/run.sh.

Configure the client with environment variables:
  ICLOUD_MCP_MODE=local   spawn the binary on this machine (default)
    ICLOUD_MCP_BINARY     path to the icloud-mcp binary
                          (default: /opt/icloud-mcp/icloud-mcp)
  ICLOUD_MCP_MODE=ssh     spawn the server on a remote host over SSH
    ICLOUD_MCP_SSH_TARGET       user@host for ssh
    ICLOUD_MCP_SSH_KEY          path to the ssh private key (optional)
    ICLOUD_MCP_REMOTE_COMMAND   command run on the host
                                (default: /opt/icloud-mcp/run.sh)

Usage:
  python3 client.py list-tools
  python3 client.py call-tool --name search_messages --arguments-file /path/to/args.json
"""
import argparse
import json
import os
import subprocess
import sys

ALLOWED_TOOLS = {
    "calendar_capabilities", "create_calendar", "create_contact",
    "create_contact_group", "create_draft", "create_event",
    "create_mailbox", "delete_calendar", "delete_contact",
    "delete_contact_group", "delete_event", "delete_mailbox",
    "find_free_slots", "get_attachment", "get_calendar_changes",
    "get_contact", "get_contact_changes", "get_contact_group",
    "get_event", "get_mail_quota", "get_message", "get_thread",
    "icloud_capabilities", "list_address_books", "list_calendars",
    "list_contact_groups", "list_mailboxes", "move_message",
    "rename_mailbox", "reply_message", "search_contacts",
    "search_events", "search_messages", "send_message",
    "set_message_flags", "stage_attachment", "trash_message",
    "update_calendar", "update_contact", "update_contact_group",
    "update_event", "validate_event",
}


def spawn_command():
    mode = os.environ.get("ICLOUD_MCP_MODE", "local").lower()
    if mode == "ssh":
        target = os.environ.get("ICLOUD_MCP_SSH_TARGET")
        if not target:
            raise RuntimeError("ICLOUD_MCP_MODE=ssh needs ICLOUD_MCP_SSH_TARGET")
        cmd = ["ssh", "-o", "IdentitiesOnly=yes", "-o", "ConnectTimeout=20"]
        key = os.environ.get("ICLOUD_MCP_SSH_KEY")
        if key:
            cmd += ["-i", key]
        cmd += [target, os.environ.get(
            "ICLOUD_MCP_REMOTE_COMMAND", "/opt/icloud-mcp/run.sh")]
        return cmd
    if mode == "local":
        return [os.environ.get("ICLOUD_MCP_BINARY", "/opt/icloud-mcp/icloud-mcp")]
    raise RuntimeError(f"unknown ICLOUD_MCP_MODE: {mode}")


class Mcp:
    def __init__(self):
        self.proc = subprocess.Popen(
            spawn_command(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True)
        self._next_id = 1

    def send(self, obj):
        self.proc.stdin.write(json.dumps(obj) + "\n")
        self.proc.stdin.flush()

    def read(self):
        line = self.proc.stdout.readline()
        if not line:
            err = self.proc.stderr.read()
            raise RuntimeError(f"server closed stdio; stderr: {err[:1000]}")
        return json.loads(line)

    def request(self, method, params):
        rid = self._next_id
        self._next_id += 1
        self.send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
        resp = self.read()
        if "error" in resp:
            raise RuntimeError(f"JSON-RPC error: {resp['error']}")
        return resp.get("result", {})

    def __enter__(self):
        result = self.request("initialize", {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "muse-icloud-mcp-client", "version": "0.1"},
        })
        server = result.get("serverInfo", {})
        print(f"server: {server.get('name')} {server.get('version')}", file=sys.stderr)
        self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        return self

    def __exit__(self, *exc):
        try:
            self.proc.stdin.close()
        except BrokenPipeError:
            pass
        self.proc.wait(timeout=10)


def main():
    parser = argparse.ArgumentParser(description="Call icloud-mcp")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list-tools")
    call = sub.add_parser("call-tool")
    call.add_argument("--name", required=True)
    call.add_argument("--arguments-file", required=True)
    args = parser.parse_args()

    if args.cmd == "call-tool" and args.name not in ALLOWED_TOOLS:
        print(f"refused: tool {args.name} is not in ALLOWED_TOOLS", file=sys.stderr)
        return 1

    with Mcp() as mcp:
        if args.cmd == "list-tools":
            result = mcp.request("tools/list", {})
            tools = result.get("tools", [])
            print(json.dumps([t["name"] for t in tools], indent=2))
            return 0
        with open(args.arguments_file, encoding="utf-8") as f:
            arguments = json.load(f)
        result = mcp.request("tools/call", {"name": args.name, "arguments": arguments})
        if result.get("isError"):
            print(json.dumps(result, indent=2))
            return 1
        print(json.dumps(result, indent=2))
        return 0


if __name__ == "__main__":
    sys.exit(main())
