"""Talks to `pontiac mcp` the way an assistant would and checks the answers.
   python3 checks/mcp_checks.py <path to the pontiac program>"""
import json, subprocess, sys, tempfile, os

def session(binary, folder, messages):
    p = subprocess.run([binary, "mcp", "--folder", folder], input="".join(json.dumps(m) + "\n" for m in messages),
                       capture_output=True, text=True, timeout=600)
    lines = [l for l in p.stdout.splitlines() if l.strip()]
    return [json.loads(l) for l in lines], p

def call(i, name, args=None):
    return {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": name, "arguments": args or {}}}

def run(binary, long_solve=True):
    folder = tempfile.mkdtemp(prefix="lockpick-ai-")
    spot = json.load(open(os.path.join(os.path.dirname(__file__), "..", "examples", "river_quick.json")))
    locked = dict(spot, habits=[{"player": "BB", "effect": "fold_more", "strength": 0.3, "street": "river"}])
    out, p = session(binary, folder, [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "check", "version": "0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "ping"},
        call(4, "guide"),
        call(5, "estimate_solve", {"spot": spot}),
        call(6, "solve_spot", {"spot": spot, "save_as": "river check"}),
        call(7, "saved_solves"),
        call(8, "read_node", {"file": "river check", "node": "river/BB_check", "hand": "AQs"}),
        call(9, "solve_spot", {"spot": locked}),
        call(10, "push_fold", {"stack_bb": 10}),
        call(11, "prize_money", {"stacks": [5000, 3000, 2000], "payouts": [50, 30, 20]}),
        call(12, "solve_spot", {"spot": spot, "save_as": "../../outside"}),
        call(13, "read_node", {"file": "/etc/passwd", "node": "river"}),
        call(14, "solve_spot", {"spot": {"players": ["SB", "BB"]}}),
        call(15, "nothing"),
        {"jsonrpc": "2.0", "id": 16, "method": "resources/list"},
    ])
    assert p.returncode == 0, p.stderr
    by = {m.get("id"): m for m in out}
    assert len(out) == 16, f"one answer per request and none for the notification, got {len(out)}"
    init = by[1]["result"]
    assert init["protocolVersion"] == "2025-06-18" and "tools" in init["capabilities"] and init["serverInfo"]["name"] == "lockpick-gto"
    assert "Every figure comes from a tool call" in init["instructions"]
    names = [t["name"] for t in by[2]["result"]["tools"]]
    assert names == ["guide", "estimate_solve", "solve_spot", "solve_status", "read_node", "saved_solves", "push_fold", "prize_money"], names
    assert all(t["inputSchema"]["type"] == "object" and t["description"] for t in by[2]["result"]["tools"])
    assert by[3]["result"] == {}
    text = lambda i: by[i]["result"]["content"][0]["text"]
    ok = lambda i: by[i]["result"]["isError"] is False
    bad = lambda i: by[i]["result"]["isError"] is True
    assert ok(4) and text(4).startswith("# Tutoring with Lockpick")
    assert ok(5) and "memory_mb" in text(5), text(5)[:300]
    solved = json.loads(text(6)); assert ok(6)
    assert solved["saved_as"] == "river check.pontiac" and solved["exploitability_pct"] <= 0.25 and "river/BB_check" in solved["nodes"]
    assert abs(sum(solved["ev_bb"].values()) - 12) < 0.01
    assert ok(7) and json.loads(text(7))["solves"][0]["file"] == "river check.pontiac"
    node = json.loads(text(8)); assert ok(8) and node["player"] == "SB" and "AQs" in json.dumps(node)
    with_habit = json.loads(text(9)); assert ok(9) and "normal" in with_habit and with_habit["locked_decisions"] > 0
    assert with_habit["ev_bb"]["SB"] > with_habit["normal"]["ev_bb"]["SB"], "a big blind who folds too much should be worth more to the small blind"
    assert ok(10) and ok(11), (text(10)[:200], text(11)[:200])
    assert bad(12) and "file name" in text(12)
    assert bad(13) and "file name" in text(13)
    assert bad(14) and bad(15)
    assert by[16]["error"]["code"] == -32601
    left = sorted(os.listdir(folder)); assert left == ["river check.pontiac"], left
    # nothing but protocol lines on the output, and a broken line gets a protocol error rather than a crash
    out2, p2 = session(binary, folder, []); assert out2 == [] and p2.returncode == 0
    p3 = subprocess.run([binary, "mcp", "--folder", folder], input="not json\n", capture_output=True, text=True, timeout=30)
    assert json.loads(p3.stdout)["error"]["code"] == -32700
    # a solve that outlasts one call comes back as a job, and solve_status hands over the result
    long_solve_result = None
    if long_solve:
        flop = json.load(open(os.path.join(os.path.dirname(__file__), "..", "examples", "hu_sng_flop_20bb.json")))
        flop["max_seconds"] = 55; flop["detail"] = "class"
        out4, p4 = session(binary, folder, [call(1, "solve_spot", {"spot": flop}), call(2, "solve_status", {"job": "solve-1"}), call(3, "solve_status", {"job": "solve-1"}), call(4, "solve_status", {"job": "solve-9"})])
        first = json.loads(out4[0]["result"]["content"][0]["text"])
        if first.get("still_solving"):
            assert first["job"] == "solve-1"
            done = [m for m in out4[1:3] if not m["result"]["isError"] and not json.loads(m["result"]["content"][0]["text"]).get("still_solving")]
            assert done and done[0]["result"]["isError"] is False
            res = json.loads(done[0]["result"]["content"][0]["text"]); assert "exploitability_pct" in res and res["stopped_because"] in ("max_seconds", "target_reached")
            long_solve_result = {"answered_as_job": True, "seconds": res["total_seconds"], "pct": res["exploitability_pct"], "stopped_because": res["stopped_because"]}
        else:
            long_solve_result = {"answered_as_job": False, "seconds": first["total_seconds"]}
        assert out4[3]["result"]["isError"] is True
        assert [f for f in os.listdir(folder) if f.startswith("_spot_")] == []
    # linking to the Claude desktop app: other entries are kept, the old file is copied, and it can be taken out again
    settings = os.path.join(folder, "claude_desktop_config.json")
    json.dump({"mcpServers": {"other": {"command": "x"}}, "theme": "dark"}, open(settings, "w"))
    done = json.loads(subprocess.run([binary, "mcp", "--install", "--settings-file", settings], capture_output=True, text=True).stdout)
    now = json.load(open(settings))
    assert done["ok"] and now["theme"] == "dark" and now["mcpServers"]["other"] == {"command": "x"} and now["mcpServers"]["lockpick"]["args"] == ["mcp"]
    assert json.load(open(done["copy_of_the_file_as_it_was"])) == {"mcpServers": {"other": {"command": "x"}}, "theme": "dark"}
    subprocess.run([binary, "mcp", "--remove", "--settings-file", settings], capture_output=True, text=True)
    assert json.load(open(settings)) == {"mcpServers": {"other": {"command": "x"}}, "theme": "dark"}
    open(settings, "w").write("{broken")
    r = subprocess.run([binary, "mcp", "--install", "--settings-file", settings], capture_output=True, text=True)
    assert r.returncode != 0 and open(settings).read() == "{broken"
    cfg = json.loads(subprocess.run([binary, "mcp", "--config"], capture_output=True, text=True).stdout)
    entry = cfg["paste_this"]["mcpServers"]["lockpick"]; assert entry["args"] == ["mcp"] and os.path.isfile(entry["command"])
    return {"ok": True, "tools": names, "long_solve": long_solve_result, "river_solve_pct": solved["exploitability_pct"],
            "sb_ev_normal": with_habit["normal"]["ev_bb"]["SB"], "sb_ev_vs_folder": with_habit["ev_bb"]["SB"]}

if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1]), indent=1))
