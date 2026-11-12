#!/usr/bin/env python3
"""A fake ACP agent (like `agy acp` / `opencode acp`) for the Studio tests.

On session/prompt it thinks, runs `ls -1` (asks permission: Studio approves that by itself), then asks
to run `echo hi > made.txt`. Allowed: it creates made.txt and answers "done". Rejected: the turn ends
with stopReason "cancelled", like OpenCode. session/cancel while it waits ends the turn too.
Every method it receives is appended to $FAKE_ACP_LOG.
"""
import json
import os
import sys

LOG = os.environ.get("FAKE_ACP_LOG")
KNOWN_SESSION = "ses_known"


def log(text):
    if LOG:
        with open(LOG, "a") as fh:
            fh.write(text + "\n")


def send(obj):
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()


def update(sid, upd):
    send({"jsonrpc": "2.0", "method": "session/update", "params": {"sessionId": sid, "update": upd}})


def read():
    line = sys.stdin.readline()
    if not line:
        sys.exit(0)
    return json.loads(line)


def ask(sid, perm_id, call_id, command):
    tool = {"toolCallId": call_id, "name": "run_command", "kind": "execute", "title": command, "status": "pending",
            "rawInput": {"CommandLine": command, "toolSummary": f"Run {command}"}}
    update(sid, {"sessionUpdate": "tool_call", **tool})
    send({"jsonrpc": "2.0", "id": perm_id, "method": "session/request_permission", "params": {
        "sessionId": sid, "toolCall": tool, "options": [
            {"optionId": "once", "name": "Allow once", "kind": "allow_once"},
            {"optionId": "always", "name": "Always allow", "kind": "allow_always"},
            {"optionId": "reject", "name": "Reject", "kind": "reject_once"}]}})
    while True:  # wait for the answer (or a cancel)
        msg = read()
        if msg.get("method") == "session/cancel":
            log("cancel")
            return None
        if msg.get("id") == perm_id:
            outcome = msg["result"]["outcome"]
            log(f"answer {command}: {outcome.get('optionId') or outcome.get('outcome')}")
            return outcome.get("optionId")


def prompt(msg):
    sid = msg["params"]["sessionId"]
    text = msg["params"]["prompt"][0]["text"]
    log(f"prompt {text}")
    update(sid, {"sessionUpdate": "agent_thought_chunk", "content": {"type": "text", "text": "I should look first."}})
    if ask(sid, "p1", "c1", "ls -1") not in ("once", "always"):
        return {"stopReason": "cancelled"}
    update(sid, {"sessionUpdate": "tool_call_update", "toolCallId": "c1", "status": "completed",
                 "content": [{"type": "content", "content": {"type": "text", "text": "a.php"}}]})
    update(sid, {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "Now I create it."}})
    answer = ask(sid, "p2", "c2", "echo hi > made.txt")
    if answer not in ("once", "always"):
        update(sid, {"sessionUpdate": "tool_call_update", "toolCallId": "c2", "status": "failed"})
        return {"stopReason": "cancelled"}
    with open("made.txt", "w") as fh:
        fh.write("hi\n")
    update(sid, {"sessionUpdate": "tool_call_update", "toolCallId": "c2", "status": "completed"})
    update(sid, {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "done"}})
    return {"stopReason": "end_turn"}


def main():
    log(f"pwd {os.environ.get('PWD')} config {os.environ.get('OPENCODE_CONFIG_CONTENT', '')}")
    while True:
        msg = read()
        method, mid = msg.get("method"), msg.get("id")
        log(f"method {method}")
        if method == "initialize":
            send({"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": 1, "agentCapabilities": {"loadSession": True}}})
        elif method == "session/new":
            send({"jsonrpc": "2.0", "id": mid, "result": {"sessionId": "ses_new"}})
        elif method == "session/load":
            sid = msg["params"]["sessionId"]
            if sid == KNOWN_SESSION:
                update(sid, {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "OLD HISTORY"}})
                send({"jsonrpc": "2.0", "id": mid, "result": {}})
            else:
                send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32002, "message": "session not found"}})
        elif method in ("session/set_model", "session/set_config_option", "session/set_mode"):
            log(f"{method} {json.dumps(msg['params'], sort_keys=True)}")
            send({"jsonrpc": "2.0", "id": mid, "result": {}})
        elif method == "session/prompt":
            send({"jsonrpc": "2.0", "id": mid, "result": prompt(msg)})
        elif mid is not None:
            send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "unknown"}})


if __name__ == "__main__":
    main()
