"""Saved Studio conversations, session resume and who answers (no real AI is called)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "ui"))

import studio_agent  # noqa: E402
import studio_history  # noqa: E402


class StoreFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        patcher = mock.patch.dict(os.environ, {"LARAVEL_DEV_STUDIO_DIR": str(self.tmp / "studio")})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.project = self.tmp / "shop"
        self.project.mkdir()
        # The fake CLIs below speak the headless formats; TestPermissions turns ACP back on.
        acp = mock.patch.object(studio_agent, "USE_ACP", False)
        acp.start()
        self.addCleanup(acp.stop)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestHistory(StoreFixture):
    def test_create_append_list_rename_delete(self):
        conv = studio_history.create("shop", "claude")
        studio_history.append("shop", conv["id"], [{"role": "user", "text": "Explain the routing please"},
                                                   {"role": "agent", "text": "Routes live in routes/", "agent": "Claude Code"}],
                              agent="Claude Code", session_id="sess-1")
        listed = studio_history.list_conversations("shop")
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["title"], "Explain the routing please", "title comes from the first question")
        self.assertEqual(listed[0]["messages"], 2)
        saved = studio_history.get("shop", conv["id"])
        self.assertEqual(saved["session_id"], "sess-1")
        studio_history.rename("shop", conv["id"], "Routing")
        self.assertEqual(studio_history.get("shop", conv["id"])["title"], "Routing")
        self.assertTrue(studio_history.delete("shop", conv["id"]))
        self.assertEqual(studio_history.list_conversations("shop"), [])

    def test_files_are_private_and_ids_validated(self):
        conv = studio_history.create("shop")
        path = self.tmp / "studio" / "shop" / f"{conv['id']}.json"
        self.assertEqual(oct(path.stat().st_mode & 0o777), "0o600")
        for bad in ("../../etc/passwd", "x" * 12, ""):
            with self.assertRaises(ValueError):
                studio_history.get("shop", bad)
        with self.assertRaises(ValueError):
            studio_history.list_conversations("../other")

    def test_context_prompt_contains_previous_turns(self):
        conv = {"messages": [{"role": "user", "text": "My model is Order"}, {"role": "agent", "text": "Noted"}]}
        text = studio_history.context_prompt(conv, "Add a scope to it")
        self.assertIn("User: My model is Order", text)
        self.assertIn("Assistant (another AI): Noted", text)
        named = studio_history.context_prompt({"messages": [{"role": "agent", "text": "I'm Claude", "agent": "Claude Code"}]}, "who are you")
        self.assertIn("Assistant (Claude Code): I'm Claude", named)
        self.assertIn("answer as yourself", named)
        self.assertTrue(text.endswith("Add a scope to it"))
        self.assertEqual(studio_history.context_prompt({}, "Hi"), "Hi")


def settings_mock(provider="gemini", has_key=True, call=None, error=None):
    s = mock.MagicMock()
    s.public.return_value = {"provider": provider, "has_key": has_key, "model": ""}
    if error:
        s.call_config.side_effect = ValueError(error)
    else:
        s.call_config.return_value = call or {"provider": provider, "api_key": "k", "model": ""}
    return s


class TestWhoAnswers(StoreFixture):
    def test_auto_prefers_the_ai_from_settings(self):
        with mock.patch.object(studio_agent.ai_assistant, "ask_llm", return_value=("answer", "")) as ask, \
             mock.patch.object(studio_agent, "notify_agent_completion"):
            res = studio_agent.run_studio_agent_task(str(self.project), "hi", ai_settings=settings_mock())
        self.assertEqual((res["agent_id"], res["source"], res["via_mcp"]), ("cloud_llm", "settings", False))
        self.assertEqual(ask.call_args[0][1]["provider"], "gemini")

    def test_locked_vault_is_an_error_not_a_silent_switch_to_ollama(self):
        with mock.patch.object(studio_agent.ai_assistant, "ask_llm") as ask, \
             mock.patch.object(studio_agent, "notify_agent_completion"):
            res = studio_agent.run_studio_agent_task(str(self.project), "hi", agent_id="cloud_llm",
                                                     ai_settings=settings_mock(error="Unlock the credential vault"))
        self.assertFalse(res["ok"])
        self.assertIn("Unlock", res["error"])
        ask.assert_not_called()

    def test_llm_gets_the_previous_turns(self):
        conv = {"messages": [{"role": "user", "text": "We use Pest"}, {"role": "agent", "text": "OK"}]}
        with mock.patch.object(studio_agent.ai_assistant, "ask_llm", return_value=("done", "")) as ask, \
             mock.patch.object(studio_agent, "notify_agent_completion"):
            studio_agent.run_studio_agent_task(str(self.project), "Write a test", agent_id="cloud_llm",
                                               conversation=conv, ai_settings=settings_mock())
        self.assertIn("User: We use Pest", ask.call_args[0][0])

    def test_claude_command_resumes_session_with_readonly_mcp(self):
        cmd = studio_agent._claude_command("claude", "hi", "sess-9", False, "/usr/local/bin/laravel-dev")
        self.assertEqual(cmd[cmd.index("--resume") + 1], "sess-9")
        self.assertEqual(json.loads(cmd[cmd.index("--mcp-config") + 1])["mcpServers"]["laravel-dev"]["args"], ["mcp"])
        allowed = cmd[cmd.index("--allowedTools") + 1].split(",")
        self.assertIn("mcp__laravel-dev__insights_analyze", allowed)
        self.assertNotIn("mcp__laravel-dev__site_env_set", allowed, "write tools are not pre-approved")
        self.assertNotIn("--permission-mode", cmd)
        self.assertIn("acceptEdits", studio_agent._claude_command("claude", "hi", "", True, ""))

    def test_claude_session_is_kept_and_reused(self):
        fake = self.tmp / "claude"
        log = self.tmp / "args.log"
        events = [
            {"type": "system", "subtype": "init", "session_id": "sess-42"},
            {"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Hello "}}},
            {"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "from Claude"}}},
            {"type": "assistant", "message": {"content": [{"type": "text", "text": "Hello from Claude"}]}},
            {"type": "result", "result": "Hello from Claude", "session_id": "sess-42", "is_error": False},
        ]
        body = "\n".join(json.dumps(e) for e in events)
        fake.write_text(f"#!/bin/sh\necho \"$@\" >> {log}\ncat <<'EOF'\n{body}\nEOF\n")
        fake.chmod(0o755)
        agents = [{"id": "claude", "name": "Claude Code", "kind": "cli", "installed": True, "path": str(fake),
                   "source": "cli", "mcp": True}]
        with mock.patch.object(studio_agent, "detect_installed_agents", return_value=agents), \
             mock.patch.object(studio_agent, "notify_agent_completion"):
            deltas = []
            first = studio_agent.run_studio_agent_task(str(self.project), "hi", agent_id="claude", mcp_cli="/x/laravel-dev",
                                                       on_delta=deltas.append)
            self.assertEqual(deltas, ["Hello ", "from Claude"], "text_delta events are streamed, the full message is not repeated")
            second = studio_agent.run_studio_agent_task(str(self.project), "more", agent_id="claude",
                                                        conversation={"agent_id": "claude", "session_id": first["session_id"]})
        self.assertEqual((first["reply"], first["session_id"], first["via_mcp"]), ("Hello from Claude", "sess-42", True))
        self.assertIn("--resume sess-42", log.read_text().splitlines()[1])
        self.assertTrue(second["ok"])


class TestAntigravity(StoreFixture):
    def fake_agy(self, payload):
        fake = self.tmp / "agy"
        self.log = self.tmp / "agy.log"
        fake.write_text(f"#!/bin/sh\necho \"$@\" >> {self.log}\ncat <<'EOF'\n{json.dumps(payload)}\nEOF\n")
        fake.chmod(0o755)
        return [{"id": "antigravity", "name": "Antigravity", "kind": "cli", "installed": True, "path": str(fake),
                 "source": "cli", "mcp": False}]

    def test_reply_and_conversation_resume(self):
        agents = self.fake_agy({"conversation_id": "conv-7", "status": "OK", "response": "Hello from Antigravity"})
        with mock.patch.object(studio_agent, "detect_installed_agents", return_value=agents), \
             mock.patch.object(studio_agent, "notify_agent_completion"):
            first = studio_agent.run_studio_agent_task(str(self.project), "hi", agent_id="antigravity")
            studio_agent.run_studio_agent_task(str(self.project), "more", agent_id="antigravity",
                                               conversation={"agent_id": "antigravity", "session_id": first["session_id"]},
                                               allow_edits=True)
        self.assertEqual((first["ok"], first["reply"], first["session_id"]), (True, "Hello from Antigravity", "conv-7"))
        calls = self.log.read_text().splitlines()
        self.assertIn("--output-format stream-json", calls[0])
        self.assertIn("--conversation conv-7", calls[1])
        self.assertIn("--mode accept-edits", calls[1])

    def test_real_stream_json_output(self):
        """tests/fixtures_agy_stream.jsonl is the real output of `agy -p … --output-format stream-json`."""
        fixture = (REPO / "tests" / "fixtures_agy_stream.jsonl").read_text()
        events = [json.loads(line) for line in fixture.splitlines() if line.strip()]
        agents = self.fake_agy(events[0])
        (self.tmp / "agy").write_text(f"#!/bin/sh\ncat <<'EOF'\n{fixture}EOF\n")
        deltas = []
        with mock.patch.object(studio_agent, "detect_installed_agents", return_value=agents), \
             mock.patch.object(studio_agent, "notify_agent_completion"):
            res = studio_agent.run_studio_agent_task(str(self.project), "hi", agent_id="antigravity", on_delta=deltas.append)
        self.assertEqual("".join(deltas).strip(), "OK")
        self.assertEqual((res["ok"], res["reply"]), (True, "OK"))
        self.assertEqual(res["session_id"], events[0]["conversation_id"])

    def test_permissions_let_it_look_around(self):
        cmd = studio_agent._antigravity_command("agy", "hi", "", False)
        allow = json.loads(cmd[cmd.index("--settings") + 1])["permissions"]["allow"]
        self.assertIn("command(ls)", allow)
        self.assertIn("command(php artisan route:list)", allow)
        self.assertIn("mcp(laravel-dev/get_routes)", allow)
        self.assertNotIn("command(php)", allow, "project commands only with Allow file edits")
        self.assertNotIn("mcp(laravel-dev/site_env_set)", allow, "no writes through MCP")
        self.assertFalse(any(r in allow for r in ("command(find)", "command(rm)", "command(*)")))
        cmd = studio_agent._antigravity_command("agy", "hi", "", True)
        edits = json.loads(cmd[cmd.index("--settings") + 1])["permissions"]["allow"]
        self.assertIn("command(php)", edits)

    def test_denied_action_continues_the_conversation(self):
        """agy ends the turn with an empty response when a tool needs a permission it cannot ask for."""
        fake = self.tmp / "agy"
        self.log = self.tmp / "agy.log"
        denied = json.dumps({"event": "result", "result": {"conversation_id": "c1", "status": "SUCCESS", "response": "",
                                                           "denied_actions": [{"action": "command", "display_name": "RunCommand"}]}})
        answer = json.dumps({"event": "result", "result": {"conversation_id": "c1", "status": "SUCCESS", "response": "Summary."}})
        fake.write_text(f"#!/bin/sh\necho \"$@\" >> {self.log}\nif grep -q 'not allowed' {self.log}; then echo '{answer}'; "
                        f"else echo '{denied}'; fi\n")
        fake.chmod(0o755)
        agents = [{"id": "antigravity", "name": "Antigravity", "kind": "cli", "installed": True, "path": str(fake),
                   "source": "cli", "mcp": False}]
        with mock.patch.object(studio_agent, "detect_installed_agents", return_value=agents), \
             mock.patch.object(studio_agent, "notify_agent_completion"):
            res = studio_agent.run_studio_agent_task(str(self.project), "summary", agent_id="antigravity")
        self.assertEqual((res["ok"], res["reply"]), (True, "Summary."))
        self.assertIn("--conversation c1", self.log.read_text().splitlines()[1])
        kinds = [(e["kind"], e.get("name")) for e in res["activity"]]
        self.assertIn(("tool", "RunCommand"), kinds, "the denied action is shown")

    def test_denied_without_answer_is_an_error(self):
        err = studio_agent._parse_antigravity_event({"event": "result", "result": {
            "conversation_id": "c", "status": "SUCCESS", "response": "", "denied_actions": [{"display_name": "CallMcpTool"}]}})[3]
        self.assertTrue(err.startswith(studio_agent.AGY_DENIED))
        self.assertIn("CallMcpTool", err)

    def test_mcp_tool_name_and_command_summary(self):
        events = []
        st = studio_agent._ActivityStream(self.project, None, events.append)
        st.antigravity({"event": "step_update", "step_update": {"step_index": 3, "state": "DONE", "step_type": "tool",
            "tool_name": "call_mcp_tool", "tool_info": {"name": "call_mcp_tool", "parameters": {
                "ServerName": "laravel-dev", "ToolName": "get_routes", "Arguments": {"name": "shop"}},
                "output": "Created At: x\nCompleted At: y\nCommand exited with code 0.\n\nCommand output:\n12 routes"}}})
        self.assertEqual((events[0]["name"], events[0]["detail"], events[0]["summary"]), ("laravel-dev: get_routes", "shop", "12 routes"))

    def test_stream_error_result(self):
        parse = studio_agent._parse_antigravity_event
        self.assertEqual(parse({"event": "result", "result": {"conversation_id": "c", "status": "ERROR",
                                                              "error": "Individual quota reached."}})[3],
                         "Individual quota reached.")
        self.assertEqual(parse({"event": "step_update", "step_update": {"step_type": "tool_call", "text_delta": "x"}})[0], "",
                         "only agent_response text is shown")

    def test_quota_error_is_reported(self):
        agents = self.fake_agy({"conversation_id": "c", "status": "ERROR", "response": "",
                                "error": "Individual quota reached. Resets in 42h."})
        with mock.patch.object(studio_agent, "detect_installed_agents", return_value=agents), \
             mock.patch.object(studio_agent, "notify_agent_completion"):
            res = studio_agent.run_studio_agent_task(str(self.project), "hi", agent_id="antigravity")
        self.assertFalse(res["ok"])
        self.assertIn("quota", res["error"])


class TestActivity(StoreFixture):
    """What the agent does on the way (thinking, tool calls), from real CLI output:
    tests/fixtures_claude_tools_stream.jsonl and tests/fixtures_agy_tools_stream.jsonl were recorded
    with a prompt that reads calc.php and notes.txt."""

    def fake_cli(self, agent_id, name, fixture):
        recorded = (REPO / "tests" / fixture).read_text().replace("/home/you/Sites/acttest", str(self.project.resolve()))
        (self.tmp / fixture).write_text(recorded)
        fake = self.tmp / agent_id
        fake.write_text(f"#!/bin/sh\ncat '{self.tmp / fixture}'\n")
        fake.chmod(0o755)
        return [{"id": agent_id, "name": name, "kind": "cli", "installed": True, "path": str(fake), "source": "cli", "mcp": False}]

    def run_fixture(self, agent_id, name, fixture):
        events, deltas = [], []
        with mock.patch.object(studio_agent, "detect_installed_agents", return_value=self.fake_cli(agent_id, name, fixture)), \
             mock.patch.object(studio_agent, "notify_agent_completion"):
            res = studio_agent.run_studio_agent_task(str(self.project), "check add()", agent_id=agent_id,
                                                     on_delta=deltas.append, on_activity=events.append)
        return res, events, deltas

    def test_claude_thinking_tools_and_notes(self):
        res, events, _ = self.run_fixture("claude", "Claude Code", "fixtures_claude_tools_stream.jsonl")
        self.assertTrue(res["ok"], res)
        self.assertEqual(events[0], {"kind": "status", "code": "starting", "agent": "Claude Code"})
        thinking = "".join(e["text"] for e in events if e["kind"] == "thinking")
        self.assertEqual(thinking, "Let me read both files in parallel.")
        notes = [e["text"] for e in events if e["kind"] == "note"]
        self.assertEqual(notes, ["Reading both files in parallel."], "text before a tool call is a remark, not the answer")
        tools = [e for e in res["activity"] if e["kind"] == "tool"]
        self.assertEqual([(t["name"], t["detail"], t["state"]) for t in tools],
                         [("Read", "calc.php", "done"), ("Read", "notes.txt", "done")], "paths are relative to the site")
        self.assertIn("function add", tools[0]["summary"], "the numbered Read output is cleaned up")
        self.assertEqual(tools[1]["summary"], "hello")
        self.assertEqual([e["kind"] for e in res["activity"]], ["thinking", "note", "tool", "tool"], "one entry per step")
        self.assertTrue(res["reply"].startswith("`add()` is **incorrect**"))
        self.assertGreaterEqual(res["duration"], 0)

    def test_antigravity_tools_and_thought(self):
        res, events, deltas = self.run_fixture("antigravity", "Antigravity", "fixtures_agy_tools_stream.jsonl")
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["activity"][0], {"kind": "thought", "seconds": 5.4}, "it reasoned without showing the text")
        tools = [e for e in res["activity"] if e["kind"] == "tool"]
        self.assertEqual([(t["name"], t["detail"], t["state"], t["summary"]) for t in tools],
                         [("read_file", "calc.php", "done", "2 lines, 41 bytes"), ("read_file", "notes.txt", "done", "1 lines, 6 bytes")])
        running = [e for e in events if e["kind"] == "tool" and e["state"] == "running"]
        self.assertEqual(len(running), 2, "each tool is shown while it runs")
        self.assertEqual("".join(deltas), res["reply"] + "\n")
        self.assertIn("is not correct", res["reply"])

    def test_tool_error_and_mcp_name(self):
        stream_events = []
        st = studio_agent._ActivityStream(self.project, None, stream_events.append)
        st.claude({"type": "stream_event", "event": {"type": "content_block_start", "content_block": {
            "type": "tool_use", "id": "t1", "name": "mcp__laravel-dev__get_routes", "input": {}}}})
        st.claude({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "is_error": True,
                                                            "content": [{"type": "text", "text": "Site not found"}]}]}})
        self.assertEqual(stream_events[0]["name"], "laravel-dev: get_routes")
        self.assertEqual((stream_events[1]["state"], stream_events[1]["summary"]), ("error", "Site not found"))

    def test_opencode_tools(self):
        res, events, _ = self.run_fixture("opencode", "OpenCode", "fixtures_opencode_stream.jsonl")
        self.assertTrue(res["ok"], res)
        tools = [e for e in res["activity"] if e["kind"] == "tool"]
        self.assertEqual([(t["name"], t["detail"], t["state"]) for t in tools], [("read", "calc.php", "done")])
        self.assertIn("incorrect", res["reply"])
        self.assertTrue(res["session_id"].startswith("ses_"))
        self.assertEqual(studio_agent._ActivityStream(self.project, None, None).opencode(
            {"type": "error", "error": {"name": "APIError", "data": {"message": "Rate limited"}}}), "Rate limited")

    def test_record_merges_thinking_and_tool_updates(self):
        log = []
        for e in [{"kind": "status", "code": "waiting"}, {"kind": "thinking", "text": "a"}, {"kind": "thinking", "text": "b"},
                  {"kind": "tool", "id": "1", "name": "Bash", "detail": "ls", "state": "running", "summary": ""},
                  {"kind": "tool", "id": "1", "state": "done", "summary": "3 files"}]:
            studio_agent._record_activity(log, e)
        self.assertEqual(log, [{"kind": "thinking", "text": "ab"},
                               {"kind": "tool", "id": "1", "name": "Bash", "detail": "ls", "state": "done", "summary": "3 files"}])

    def test_activity_is_saved_with_the_answer(self):
        conv = studio_history.create("shop", "claude")
        studio_history.append("shop", conv["id"], [{"role": "agent", "text": "x", "duration": 12.5,
                                                   "activity": [{"kind": "tool", "id": "1", "name": "Read", "state": "done"}]}])
        msg = studio_history.get("shop", conv["id"])["messages"][0]
        self.assertEqual((msg["duration"], msg["activity"][0]["name"]), (12.5, "Read"))


class TestModels(StoreFixture):
    def test_claude_models_from_its_binary_and_efforts(self):
        fake = self.tmp / "claude"
        fake.write_bytes(b"\x00claude-opus-4-7\x00claude-opus-4-20250514\x00claude-sonnet-4-6-v1 claude-haiku-4-5\x00"
                         b"claude-sonnet-3-7\x00claude-opus-4-6\x00")
        self.assertEqual([m["id"] for m in studio_agent._claude_known_models(str(fake))],
                         ["claude-opus-4-7", "claude-opus-4-6", "claude-haiku-4-5"], "newest first, no dated or retired ids")
        with mock.patch.object(studio_agent.shutil, "which", return_value=str(fake)):
            res = studio_agent.list_agent_models("claude", refresh=True)
        self.assertEqual(res["efforts"], ["low", "medium", "high", "xhigh", "max"])
        self.assertEqual(res["models"][0], {"id": "opus", "label": "Opus (latest)", "group": "Latest"})
        self.assertIn({"id": "claude-opus-4-7", "label": "Opus 4.7", "group": "Versions"}, res["models"])
        cmd = studio_agent._claude_command("claude", "hi", "", False, "", "claude-opus-4-7", "high")
        self.assertEqual(cmd[cmd.index("--effort") + 1], "high")
        bad = studio_agent.run_studio_agent_task(str(self.project), "hi", agent_id="auto", effort="turbo")
        self.assertIn("Invalid effort", bad.get("error", ""))

    def test_opencode_models(self):
        fake = self.tmp / "opencode"
        fake.write_text("#!/bin/sh\nprintf 'ollama/qwen3:8b\\nopencode/big-pickle\\nnot a model\\n'\n")
        fake.chmod(0o755)
        models, err = studio_agent._opencode_models(str(fake))
        self.assertEqual((models, err), ([{"id": "ollama/qwen3:8b", "label": "qwen3:8b", "group": "ollama"},
                                          {"id": "opencode/big-pickle", "label": "big-pickle", "group": "opencode"}], ""))

    def test_antigravity_models_from_agy(self):
        fake = self.tmp / "agy"
        fake.write_text("#!/bin/sh\necho 'Fetching available models...'\n"
                        "printf 'gemini-4-argon-high\\tGemini 4 Argon (High)\\nclaude-opus-5-5-high\\tClaude Opus 5.5 (High)\\n'\n")
        fake.chmod(0o755)
        studio_agent._MODEL_CACHE.clear()
        with mock.patch.object(studio_agent.shutil, "which", side_effect=lambda n: str(fake) if n == "agy" else None):
            res = studio_agent.list_agent_models("antigravity")
        self.assertEqual([m["id"] for m in res["models"]], ["gemini-4-argon-high", "claude-opus-5-5-high"])
        self.assertEqual(res["models"][1]["label"], "Claude Opus 5.5 (High)")
        self.assertTrue(res["selectable"])

    def test_model_is_passed_and_validated(self):
        cmd = studio_agent._antigravity_command("agy", "hi", "", False, "claude-opus-5-5-high")
        self.assertEqual(cmd[cmd.index("--model") + 1], "claude-opus-5-5-high")
        self.assertIn("--model", studio_agent._claude_command("claude", "hi", "", False, "", "opus"))
        self.assertNotIn("--model", studio_agent._claude_command("claude", "hi", "", False, ""))
        res = studio_agent.run_studio_agent_task(str(self.project), "hi", agent_id="claude", model="x; rm -rf /")
        self.assertFalse(res["ok"])
        self.assertIn("Invalid model", res["error"])

    def test_ollama_uses_the_chosen_model(self):
        fake_agents = [{"id": "cloud_llm", "name": "Ollama (AI settings)", "kind": "cloud_llm", "installed": True,
                        "path": "ollama", "source": "settings", "mcp": False, "model": "qwen3:8b"}]
        with mock.patch.object(studio_agent, "detect_installed_agents", return_value=fake_agents), \
             mock.patch.object(studio_agent.ai_assistant, "ask_llm", return_value=("ok", "")) as ask, \
             mock.patch.object(studio_agent, "notify_agent_completion"):
            s = settings_mock(provider="ollama", call={"provider": "ollama", "model": "qwen3:8b", "api_key": ""})
            res = studio_agent.run_studio_agent_task(str(self.project), "hi", agent_id="cloud_llm", ai_settings=s,
                                                     model="qwen2.5-coder:7b")
        self.assertEqual(ask.call_args[0][1]["model"], "qwen2.5-coder:7b")
        self.assertEqual(res["model"], "qwen2.5-coder:7b")


class TestCliStreamingAndStop(StoreFixture):
    def cli(self, script):
        fake = self.tmp / "opencode"
        fake.write_text("#!/bin/sh\n" + script)
        fake.chmod(0o755)
        return [{"id": "opencode", "name": "OpenCode", "kind": "cli", "installed": True, "path": str(fake),
                 "source": "cli", "mcp": False}]

    @staticmethod
    def oc_text(text):
        return "echo '" + json.dumps({"type": "text", "sessionID": "ses_1", "part": {"type": "text", "text": text}}) + "'\n"

    def test_opencode_json_text_session_and_stdin(self):
        log = self.tmp / "args.log"
        agents = self.cli(f'printf "%s\\n" "$@" > {log}\necho "pwd=$PWD" >> {log}\nread x && echo "stdin=$x" >> {log}\n'
                          + self.oc_text("line one") + self.oc_text(" line two"))
        deltas = []
        with mock.patch.object(studio_agent, "detect_installed_agents", return_value=agents), \
             mock.patch.object(studio_agent, "notify_agent_completion"):
            res = studio_agent.run_studio_agent_task(str(self.project), "-hi", agent_id="opencode", on_delta=deltas.append,
                                                     model="opencode/big-pickle")
        self.assertEqual(deltas, ["line one", " line two"])
        self.assertEqual((res["reply"], res["session_id"]), ("line one line two", "ses_1"))
        args = log.read_text().splitlines()
        self.assertEqual(args[:8], ["run", "--format", "json", "--thinking", "--model", "opencode/big-pickle", "--agent", "plan"],
                         "read-only plan agent without Allow file edits")
        self.assertEqual(args[8], " -hi", "a message starting with - is not read as a flag, and no '--' (it doubles the message)")
        self.assertIn(f"pwd={self.project.resolve()}", args, "OpenCode takes its directory from $PWD")
        self.assertFalse(any(a.startswith("stdin=") for a in args), "stdin is closed")

    def test_opencode_resume_and_edits(self):
        cmd = studio_agent._opencode_command("opencode", "more", "ses_1", True)
        self.assertEqual(cmd[-6:], ["--session", "ses_1", "--agent", "build", "--auto", "more"])

    def test_stop_kills_the_agent_and_keeps_the_partial_answer(self):
        import threading
        import time
        agents = self.cli(self.oc_text("partial") + "sleep 30\n" + self.oc_text("never"))
        cancel = threading.Event()
        threading.Timer(0.5, cancel.set).start()
        started = time.monotonic()
        with mock.patch.object(studio_agent, "detect_installed_agents", return_value=agents), \
             mock.patch.object(studio_agent, "notify_agent_completion"):
            res = studio_agent.run_studio_agent_task(str(self.project), "hi", agent_id="opencode", cancel=cancel)
        self.assertLess(time.monotonic() - started, 10, "the process group is killed, not waited for")
        self.assertTrue(res["cancelled"])
        self.assertEqual(res["reply"], "partial")


class TestOllamaStreaming(unittest.TestCase):
    def test_think_filter_across_chunks(self):
        import ai_assistant
        f = ai_assistant.ThinkFilter()
        out = "".join(f.feed(x) for x in ["<thi", "nk>secret reasoning</th", "ink>Hello", " <b", "ye"]) + f.flush()
        self.assertEqual(out, "Hello <bye")

    def test_deltas_and_cancel(self):
        import threading
        import ai_assistant
        chunks = [b'{"response": "a"}\n', b'{"response": "b"}\n', b'{"response": "c", "done": true}\n']
        cancel = threading.Event()

        class Resp:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def __iter__(self):
                for i, c in enumerate(chunks):
                    if i == 2:
                        cancel.set()
                    yield c
            def close(self): pass

        seen = []
        with mock.patch.object(ai_assistant.urllib.request, "urlopen", return_value=Resp()):
            reply, err = ai_assistant.ask_local_ollama("hi", model="m", on_delta=seen.append, cancel=cancel)
        self.assertEqual((seen, reply, err), (["a", "b"], "ab", ai_assistant.CANCELLED))

    def test_streamed_answer_without_think_block(self):
        import ai_assistant
        chunks = [b'{"response": "<think>long reasoning</think>Hel"}\n', b'{"response": "lo"}\n', b'{"response": "", "done": true}\n']

        class Resp:
            def __enter__(self): return iter(chunks)
            def __exit__(self, *a): return False

        with mock.patch.object(ai_assistant.urllib.request, "urlopen", return_value=Resp()) as op:
            reply, err = ai_assistant.ask_local_ollama("hi", model="qwen3:8b")
        self.assertEqual((reply, err), ("Hello", ""))
        body = json.loads(op.call_args[0][0].data)
        self.assertEqual((body["stream"], body["think"]), (True, False))

    def test_thinking_is_streamed_separately(self):
        import ai_assistant
        chunks = [b'{"thinking": "Let me "}\n', b'{"thinking": "think."}\n', b'{"response": "<think>old</think>Hi"}\n',
                  b'{"response": "", "done": true}\n']

        class Resp:
            def __enter__(self): return iter(chunks)
            def __exit__(self, *a): return False

        thoughts, seen = [], []
        with mock.patch.object(ai_assistant.urllib.request, "urlopen", return_value=Resp()) as op:
            reply, err = ai_assistant.ask_llm("hi", {"provider": "ollama", "model": "qwen3:8b", "think": True},
                                              on_delta=seen.append, on_thinking=thoughts.append)
        self.assertEqual((reply, err, "".join(seen)), ("Hi", "", "Hi"))
        self.assertEqual("".join(thoughts), "Let me think.old", "the think field and <think> blocks both go to on_thinking")
        self.assertTrue(json.loads(op.call_args[0][0].data)["think"])

    def test_idle_timeout_message(self):
        import ai_assistant
        with mock.patch.object(ai_assistant.urllib.request, "urlopen", side_effect=TimeoutError()):
            reply, err = ai_assistant.ask_local_ollama("hi", model="qwen3:8b")
        self.assertIsNone(reply)
        self.assertIn("sent nothing", err)


class TestRevert(StoreFixture):
    def test_revert_restores_tracked_and_removes_new_files(self):
        def git(*a):
            subprocess.run(["git", "-C", str(self.project), *a], check=True, capture_output=True)
        git("init", "-b", "main")
        git("config", "user.email", "t@e.com")
        git("config", "user.name", "T")
        (self.project / "a.php").write_text("original")
        git("add", ".")
        git("commit", "-m", "init")
        (self.project / "a.php").write_text("changed by agent")
        (self.project / "new.php").write_text("created by agent")
        status = studio_agent._git_status(self.project)
        self.assertEqual(status, {"a.php": " M", "new.php": "??"})
        res = studio_agent.revert_agent_changes(str(self.project), status)
        self.assertTrue(res["ok"], res)
        self.assertEqual((self.project / "a.php").read_text(), "original")
        self.assertFalse((self.project / "new.php").exists())
        outside = studio_agent.revert_agent_changes(str(self.project), {"../etc.txt": "??"})
        self.assertFalse(outside["ok"])


class TestPermissions(StoreFixture):
    """An agent asks for permission, waits for the answer and continues (or stops)."""

    def setUp(self):
        super().setUp()
        acp = mock.patch.object(studio_agent, "USE_ACP", True)
        acp.start()
        self.addCleanup(acp.stop)
        self.log = self.tmp / "agent.log"
        self.asked = []

    def acp_agent(self, agent_id="antigravity"):
        fake = self.tmp / agent_id
        fake.write_text(f"#!/bin/sh\nFAKE_ACP_LOG='{self.log}' exec '{sys.executable}' '{REPO / 'tests' / 'fake_acp_agent.py'}' \"$@\"\n")
        fake.chmod(0o755)
        return [{"id": agent_id, "name": agent_id.capitalize(), "kind": "cli", "installed": True, "path": str(fake),
                 "source": "cli", "mcp": False}]

    def answer(self, decision):
        def ask(request):
            self.asked.append(request)
            return {"decision": decision}
        return ask

    def run_agent(self, agents, ask, **kw):
        with mock.patch.object(studio_agent, "detect_installed_agents", return_value=agents), \
             mock.patch.object(studio_agent, "notify_agent_completion"):
            return studio_agent.run_studio_agent_task(str(self.project), "make the file", agent_id=agents[0]["id"],
                                                      ask_permission=ask, **kw)

    def test_acp_allow_continues_where_it_stopped(self):
        res = self.run_agent(self.acp_agent(), self.answer("allow"), model="gemini-3.8-flash-high")
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["reply"], "done", "the text before the tool call is a remark, the answer comes after")
        self.assertTrue((self.project / "made.txt").exists())
        self.assertEqual([(r["kind"], r["detail"]) for r in self.asked], [("execute", "echo hi > made.txt")],
                         "ls -1 is approved without asking the user")
        log = self.log.read_text()
        self.assertIn("answer ls -1: once", log)
        self.assertIn("answer echo hi > made.txt: once", log)
        self.assertIn('session/set_model {"modelId": "gemini-3.8-flash-high", "sessionId": "ses_new"}', log)
        self.assertIn(f"pwd {self.project.resolve()}", log)
        perms = [e for e in res["activity"] if e["kind"] == "permission"]
        self.assertEqual([(p["detail"], p["decision"]) for p in perms], [("echo hi > made.txt", "allow")])
        self.assertIn("I should look first.", [e.get("text") for e in res["activity"] if e["kind"] == "thinking"])
        self.assertEqual(res["session_id"], "ses_new")

    def test_acp_deny_ends_the_task_and_waits(self):
        res = self.run_agent(self.acp_agent("opencode"), self.answer("deny"))
        self.assertTrue(res["ok"], "stopping after a denied permission is not an error")
        self.assertFalse((self.project / "made.txt").exists())
        self.assertEqual(res["denied"], ["Run echo hi > made.txt"])
        self.assertIn("did not allow", res["reply"])
        self.assertIn("answer echo hi > made.txt: reject", self.log.read_text())
        config = json.loads(self.log.read_text().splitlines()[0].split(" config ", 1)[1])
        self.assertEqual(config["permission"]["bash"], "ask", "OpenCode is told to ask before commands")

    def test_acp_always_is_remembered_for_the_conversation(self):
        always = set()
        self.run_agent(self.acp_agent(), self.answer("always"), always_allowed=always)
        self.assertIn("answer echo hi > made.txt: always", self.log.read_text())
        self.asked.clear()
        (self.project / "made.txt").unlink()
        res = self.run_agent(self.acp_agent(), self.answer("deny"), always_allowed=always)
        self.assertEqual(self.asked, [], "approved for the whole conversation: not asked again")
        self.assertTrue(res["ok"] and (self.project / "made.txt").exists())

    def test_acp_resume_and_fallback_to_a_new_session(self):
        res = self.run_agent(self.acp_agent(), self.answer("allow"),
                             conversation={"agent_id": "antigravity", "session_id": "ses_known",
                                           "messages": [{"role": "user", "text": "earlier question"}]})
        self.assertEqual(res["reply"], "done", "the replayed history is not shown again")
        self.assertIn("prompt make the file", self.log.read_text())
        self.log.unlink()
        res = self.run_agent(self.acp_agent(), self.answer("allow"),
                             conversation={"agent_id": "antigravity", "session_id": "ses_gone",
                                           "messages": [{"role": "user", "text": "earlier question"}]})
        self.assertEqual(res["session_id"], "ses_new")
        self.assertIn("earlier question", self.log.read_text(), "a new session gets the recent messages")

    def test_stop_while_waiting_for_the_user(self):
        import threading
        cancel = threading.Event()

        def ask(request):
            cancel.set()  # the user presses Stop instead of answering
            return {"decision": "deny"}

        res = self.run_agent(self.acp_agent(), ask, cancel=cancel)
        self.assertTrue(res["cancelled"])
        self.assertFalse((self.project / "made.txt").exists())

    def test_no_acp_server_falls_back_to_headless(self):
        fake = self.tmp / "agy"
        fake.write_text("#!/bin/sh\nif [ \"$1\" = acp ]; then exit 1; fi\n"
                        "echo '{\"event\":\"result\",\"result\":{\"conversation_id\":\"c\",\"status\":\"SUCCESS\",\"response\":\"headless\"}}'\n")
        fake.chmod(0o755)
        agents = [{"id": "antigravity", "name": "Antigravity", "kind": "cli", "installed": True, "path": str(fake),
                   "source": "cli", "mcp": False}]
        res = self.run_agent(agents, self.answer("allow"))
        self.assertEqual((res["ok"], res["reply"]), (True, "headless"))

    def test_backend_waits_for_the_answer_from_the_page(self):
        """studio_agent_start → a {"permission"} event → studio_permission_reply → the agent continues."""
        import threading
        import time
        import types
        import backend
        events, finished = [], threading.Event()

        def emit(event):
            events.append(event)
            if event.get("finished"):
                finished.set()

        stub = types.SimpleNamespace(shell=types.SimpleNamespace(post=lambda fn, ev: fn(ev)), emit=emit, ai_settings=None)
        agents = self.acp_agent()
        with mock.patch.object(backend.sites, "find_site", return_value={"path": str(self.project)}), \
             mock.patch.object(studio_agent, "detect_installed_agents", return_value=agents), \
             mock.patch.object(studio_agent, "notify_agent_completion"):
            start = backend.Backend.api_studio_agent_start(stub, {"name": "shop", "prompt": "make the file", "agent_id": "antigravity"})
            request = None
            for _ in range(200):
                request = next((i["permission"] for e in events for i in e.get("events", []) if "permission" in i), None)
                if request:
                    break
                time.sleep(0.05)
            self.assertIsNotNone(request, "the page is asked")
            self.assertEqual(request["detail"], "echo hi > made.txt")
            self.assertFalse((self.project / "made.txt").exists(), "nothing runs before the answer")
            wrong = backend.Backend.api_studio_permission_reply(stub, {"run_id": "other", "request_id": request["id"], "decision": "allow"})
            self.assertFalse(wrong["ok"], "only the run that asked can be answered")
            with self.assertRaises(ValueError):
                backend.Backend.api_studio_permission_reply(stub, {"run_id": start["run_id"], "request_id": request["id"], "decision": "yolo"})
            ok = backend.Backend.api_studio_permission_reply(stub, {"run_id": start["run_id"], "request_id": request["id"], "decision": "allow"})
            self.assertTrue(ok["ok"])
            self.assertTrue(finished.wait(20))
        result = next(e["result"] for e in events if e.get("finished"))
        self.assertEqual((result["ok"], result["reply"]), (True, "done"), result)
        self.assertTrue((self.project / "made.txt").exists())
        saved = studio_history.get("shop", start["conversation_id"])["messages"][-1]
        self.assertIn("permission", [a["kind"] for a in saved["activity"]], "the answer is kept in the conversation")

    def claude_agent(self):
        fake = self.tmp / "claude"
        fake.write_text(f"""#!{sys.executable}
import json, sys
open({str(self.log)!r}, "a").write(" ".join(sys.argv[1:]) + "\\n")
def out(o): print(json.dumps(o), flush=True)
msgs = [json.loads(sys.stdin.readline()) for _ in range(2)]  # initialize + the user message
open({str(self.log)!r}, "a").write("prompt " + msgs[1]["message"]["content"] + "\\n")
out({{"type": "control_request", "request_id": "r1", "request": {{"subtype": "can_use_tool", "tool_name": "Bash",
     "input": {{"command": "echo hi > made.txt", "description": "Create made.txt"}}}}}})
resp = json.loads(sys.stdin.readline())["response"]["response"]
open({str(self.log)!r}, "a").write("response " + json.dumps(resp) + "\\n")
text = "done: " + resp["updatedInput"]["command"] if resp["behavior"] == "allow" else "I need that command."
out({{"type": "result", "result": text, "session_id": "s1", "is_error": False}})
""")
        fake.chmod(0o755)
        return [{"id": "claude", "name": "Claude Code", "kind": "cli", "installed": True, "path": str(fake),
                 "source": "cli", "mcp": False}]

    def test_claude_asks_and_can_change_the_command(self):
        def ask(request):
            self.asked.append(request)
            return {"decision": "allow", "input": "echo bye > made.txt"}

        res = self.run_agent(self.claude_agent(), ask)
        self.assertEqual(res["reply"], "done: echo bye > made.txt", "the edited command is what runs")
        req = self.asked[0]
        self.assertEqual((req["kind"], req["detail"], req["editable"], req["title"]),
                         ("execute", "echo hi > made.txt", True, "Create made.txt"))
        log = self.log.read_text()
        self.assertIn("--input-format stream-json --permission-prompt-tool stdio", log)
        self.assertIn("prompt make the file", log, "the prompt goes to stdin")

    def test_claude_deny_tells_it_to_stop(self):
        res = self.run_agent(self.claude_agent(), self.answer("deny"))
        self.assertEqual(res["reply"], "I need that command.")
        self.assertEqual(res["denied"], ["Create made.txt"])
        response = json.loads(self.log.read_text().split("response ", 1)[1].splitlines()[0])
        self.assertEqual(response["behavior"], "deny")
        self.assertIn("stop now", response["message"])

    def test_without_anyone_to_ask_claude_runs_headless(self):
        cmd = studio_agent._claude_command("claude", "hi", "", False, "")
        self.assertNotIn("--permission-prompt-tool", cmd)
        self.assertEqual(cmd[:3], ["claude", "-p", "hi"])


class TestPermissionRules(unittest.TestCase):
    def setUp(self):
        import studio_permissions
        self.sp = studio_permissions
        self.root = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.root, True)

    def test_readonly_commands(self):
        ok = ["ls", "ls -la app/Models", "git status", "git log --oneline -5", "php artisan route:list --json",
              "cat routes/web.php", f"cat {self.root}/composer.json"]
        ask = ["rm -rf vendor", "ls; rm -rf x", "cat a > b", "cat /etc/shadow", "cat ../other/.env", "find . -delete",
               "php artisan migrate", "git push", "echo $(whoami)", "ls | sh", "lsof", "git", ""]
        for c in ok:
            self.assertTrue(self.sp.readonly_command(c, self.root), c)
        for c in ask:
            self.assertFalse(self.sp.readonly_command(c, self.root), c)

    def test_auto_allowed(self):
        self.assertTrue(self.sp.auto_allowed("read", "Read", "app/Models/User.php", self.root))
        self.assertFalse(self.sp.auto_allowed("read", "Read", "/etc/passwd", self.root), "outside the project asks")
        self.assertTrue(self.sp.auto_allowed("mcp", "mcp__laravel-dev__get_routes", "", self.root))
        self.assertFalse(self.sp.auto_allowed("mcp", "mcp__laravel-dev__site_env_set", "", self.root))
        self.assertFalse(self.sp.auto_allowed("edit", "Edit", "app/a.php", self.root))
        self.assertFalse(self.sp.auto_allowed("fetch", "WebFetch", "https://x", self.root))

    def test_gate(self):
        events = []
        answers = iter([{"decision": "always"}, {"decision": "nonsense"}])
        gate = self.sp.PermissionGate(self.root, "A", lambda r: next(answers), activity=events.append)
        self.assertEqual(gate.decide("edit", "Edit", "Edit a.php", "a.php")["decision"], "always")
        self.assertEqual(gate.decide("edit", "Edit", "Edit b.php", "b.php")["decision"], "allow", "all edits approved")
        self.assertEqual(gate.decide("execute", "Bash", "Run", "make")["decision"], "deny", "unknown answers deny")
        self.assertEqual(gate.denied, ["Run"])
        self.assertFalse(gate.waiting.is_set())
        self.assertEqual([e["decision"] for e in events], ["always", "always", "deny"])
        headless = self.sp.PermissionGate(self.root, "A", None)
        self.assertEqual(headless.decide("execute", "Bash", "Run", "make")["decision"], "deny")
        self.assertEqual(headless.decide("execute", "Bash", "List", "ls")["decision"], "allow")


if __name__ == "__main__":
    unittest.main()
