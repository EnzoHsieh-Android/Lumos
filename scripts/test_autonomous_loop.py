import json, os, subprocess, tempfile, time, unittest, sys, io, urllib.error
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "governance"))
from autonomous_loop import backlog, gap_select, confidence_report, line_notify, run_ledger


class TestBacklog(unittest.TestCase):
    def setUp(self):
        self.p = Path(tempfile.mkdtemp()) / "backlog.jsonl"

    def test_load_missing_returns_empty(self):
        self.assertEqual(backlog.load_backlog(self.p), [])

    def test_add_sets_initial_fields(self):
        backlog.add_gaps(self.p, [{"weakness": "w1", "suggestion": "s1"}], "2026-06-20")
        r = backlog.load_backlog(self.p)[0]
        self.assertEqual(r["value_score"], 0.5)
        self.assertEqual(r["source_date"], "2026-06-20")

    def test_decay_prunes_below_floor(self):
        backlog.add_gaps(self.p, [{"weakness": "w1", "suggestion": "s1"}], "2026-06-20")
        for i in range(20):
            backlog.decay_and_prune(self.p, "2026-07-%02d" % (i + 1))
        self.assertEqual(backlog.load_backlog(self.p), [])

    def test_dedup_by_weakness(self):
        g = [{"weakness": "w1", "suggestion": "s1"}]
        backlog.add_gaps(self.p, g, "2026-06-20")
        backlog.add_gaps(self.p, g, "2026-06-21")
        self.assertEqual(len(backlog.load_backlog(self.p)), 1)

    def test_pop_top_returns_highest_and_removes(self):
        backlog.add_gaps(self.p, [{"weakness": "a", "suggestion": "s"}], "2026-06-20")
        backlog.add_gaps(self.p, [{"weakness": "b", "suggestion": "s"}], "2026-06-20")
        rows = backlog.load_backlog(self.p)
        rows[0]["value_score"] = 0.9
        backlog._save(self.p, rows)
        top = backlog.pop_top(self.p)
        self.assertEqual(top["weakness"], "a")
        self.assertEqual(len(backlog.load_backlog(self.p)), 1)


class TestGapSelect(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.report = self.d / "governance-2026-06-20.json"
        self.report.write_text(json.dumps({"date": "2026-06-20", "gaps": [
            {"weakness": "w1", "suggestion": "s1"}, {"weakness": "w2", "suggestion": "s2"}]}),
            encoding="utf-8")
        self.bl = self.d / "backlog.jsonl"
        self.pend = self.d / "pending"; self.pend.mkdir()

    def test_read_gaps(self):
        self.assertEqual(len(gap_select.read_report_gaps(self.report)), 2)

    def test_read_gaps_missing_file(self):
        self.assertEqual(gap_select.read_report_gaps(self.d / "nope.json"), [])

    def test_gate_blocks_when_pending(self):
        (self.pend / "x.md").write_text("pending")
        got = gap_select.select(self.report, self.bl, self.pend, "dryrun", "2026-06-20")
        self.assertIsNone(got)
        self.assertEqual(len(backlog.load_backlog(self.bl)), 2)

    def test_selects_top1_when_clear(self):
        got = gap_select.select(self.report, self.bl, self.pend, "dryrun", "2026-06-20")
        self.assertIsNotNone(got)
        self.assertIn("weakness", got)
        self.assertEqual(len(backlog.load_backlog(self.bl)), 1)  # pop 後剩 1

    def test_covered_gap_excluded_and_not_readded(self):
        cov = self.d / "covered.jsonl"
        gap_select.mark_covered(cov, "w1")              # w1 標記為已覆蓋
        got = gap_select.select(self.report, self.bl, self.pend, "dryrun", "2026-06-20", cov)
        self.assertEqual(got["weakness"], "w2")         # w1 被排除 → 選 w2
        self.assertNotIn("w1", [r["weakness"] for r in backlog.load_backlog(self.bl)])  # w1 沒被加回
        # 再 select 一次(模擬循環):w1 仍不回來
        got2 = gap_select.select(self.report, self.bl, self.pend, "dryrun", "2026-06-20", cov)
        if got2:
            self.assertNotEqual(got2["weakness"], "w1")


class TestConfidenceReport(unittest.TestCase):
    def test_build_lists_rounds_and_risks(self):
        d = Path(tempfile.mkdtemp()); log = d / "canary.jsonl"
        log.write_text("\n".join([
            json.dumps({"loop": "foo", "kind": "caught", "severity": "blocker", "auditor": "opus", "note": "r1", "token": "t1"}),
            json.dumps({"loop": "foo", "kind": "caught", "severity": "clean", "auditor": "opus", "note": "r2", "token": "t2"}),
            json.dumps({"loop": "other", "kind": "missed", "severity": "major", "token": "t3"}),
        ]), encoding="utf-8")
        md = confidence_report.build_report(log, "foo", ["severity 自報是最弱環"])
        self.assertIn("blocker", md)
        self.assertIn("clean", md)
        self.assertNotIn("t3", md)
        self.assertIn("severity 自報是最弱環", md)

    def test_build_missing_log(self):
        md = confidence_report.build_report(Path("/no/such.jsonl"), "foo", ["risk1"])
        self.assertIn("共 0 輪", md)
        self.assertIn("risk1", md)


class TestConfidenceReportTier(unittest.TestCase):
    def test_tier_rendered_and_mismatch_flag(self):
        d = Path(tempfile.mkdtemp()); log = d / "c.jsonl"
        log.write_text('{"loop":"x","kind":"caught","severity":"clean","note":"r1"}\n',
                       encoding="utf-8")
        r = confidence_report.build_report(str(log), "x", ["天花板"], tier="high",
                                           hits=[{"class": "payment", "excerpt": "接 stripe 收款"}],
                                           reported_tier="standard")
        self.assertIn("tier=`high`", r)
        self.assertIn("payment", r)
        self.assertIn("紅標", r)
        r2 = confidence_report.build_report(str(log), "x", ["天花板"], tier="high",
                                            hits=[], reported_tier="high")
        self.assertNotIn("紅標", r2)
        r3 = confidence_report.build_report(str(log), "x", ["天花板"])
        self.assertNotIn("tier=", r3)   # 向後相容:不傳 tier 照舊


class TestLineNotify(unittest.TestCase):
    def test_build_message_has_title_and_pr(self):
        m = line_notify.build_message("X spec", "5輪收斂、1 missed", "http://pr/1")
        s = json.dumps(m, ensure_ascii=False)
        self.assertIn("X spec", s); self.assertIn("http://pr/1", s)

    def test_build_message_dryrun_no_pr(self):
        m = line_notify.build_message("X spec", "dry-run", None)
        self.assertIn("messages", m)
        self.assertIn("dry-run", json.dumps(m, ensure_ascii=False))


class TestOrchestratorResult(unittest.TestCase):
    def test_extracts_last_json_skipping_noise_braces(self):
        from autonomous_loop import orchestrator_result
        s = ('一段敘述 收斂需 {clean,minor} 的門檻,撞 cap 停止。\n---\n'
             '{"topic":"judge-severity-gate","converged":false,"rounds":2}')
        r = orchestrator_result.extract_json(s)
        self.assertIsNotNone(r)
        self.assertEqual(r["topic"], "judge-severity-gate")
        self.assertEqual(r["converged"], False)

    def test_none_when_no_json(self):
        from autonomous_loop import orchestrator_result
        self.assertIsNone(orchestrator_result.extract_json("no json {clean,minor} here"))


class TestExtractCost(unittest.TestCase):
    """成本欄落帳:claude -p --output-format json 的頂層本來就吐 cost/duration/turns,
    以前沒人接。抽取必須 fail-open——形狀一變就回 None,絕不讓 loop 因為記帳失敗而中斷。"""

    def test_extracts_all_fields(self):
        from autonomous_loop import orchestrator_result
        c = orchestrator_result.extract_cost({
            "total_cost_usd": 2.2043, "duration_ms": 99920, "num_turns": 13,
            "usage": {"input_tokens": 1200, "output_tokens": 38376,
                      "cache_read_input_tokens": 900000},
        })
        self.assertEqual(c["usd"], 2.2043)
        self.assertEqual(c["wallclock_min"], 2)          # 99920ms → 1.665 分 → round=2
        self.assertEqual(c["turns"], 13)
        self.assertEqual(c["tokens"], 39576)             # in+out,★不含 cache_read★
        self.assertEqual(c["cache_read"], 900000)

    def test_missing_usage_still_returns_what_it_has(self):
        from autonomous_loop import orchestrator_result
        c = orchestrator_result.extract_cost({"total_cost_usd": 0.5, "duration_ms": 20000})
        self.assertEqual(c["usd"], 0.5)
        self.assertEqual(c["wallclock_min"], 0)          # 20 秒 → 0 分,不四捨五入成 1(不假造)
        self.assertIsNone(c["tokens"])
        self.assertIsNone(c["turns"])

    def test_none_when_nothing_useful(self):
        from autonomous_loop import orchestrator_result
        self.assertIsNone(orchestrator_result.extract_cost({"result": "文字", "is_error": False}))
        self.assertIsNone(orchestrator_result.extract_cost(None))
        self.assertIsNone(orchestrator_result.extract_cost("不是 dict"))

    def test_bad_shapes_fail_open(self):
        """★反假綠★:欄位型別壞掉(字串當數字)不能拋例外,也不能默默記出垃圾數字。"""
        from autonomous_loop import orchestrator_result
        c = orchestrator_result.extract_cost({"total_cost_usd": "貴", "duration_ms": None,
                                              "num_turns": [], "usage": "壞"})
        self.assertIsNone(c)

    def test_cli_line_omits_missing_fields(self):
        """組出來的記帳參數只帶真的有值的欄——沒有的不要送 0 冒充量過。"""
        from autonomous_loop import orchestrator_result
        self.assertEqual(
            orchestrator_result.cost_cli_args({"usd": 1.0, "wallclock_min": 3,
                                               "tokens": 500, "turns": 2, "cache_read": 0}),
            ["--tokens", "500", "--wallclock-min", "3", "--usd", "1.0"])
        # usd 自 2026-08-26 起是結構化欄(auto-loop-repair-v2):有值就送
        self.assertEqual(
            orchestrator_result.cost_cli_args({"usd": None, "wallclock_min": None,
                                               "tokens": None, "turns": 2, "cache_read": 0}),
            [])


class TestCrossAudit(unittest.TestCase):
    def setUp(self):
        from autonomous_loop import cross_audit
        self.ca = cross_audit
        self.d = Path(tempfile.mkdtemp())
        self.canary = self.d / ".canary-log.jsonl"
        self.canary.write_text(
            '{"loop":"x","kind":"caught","severity":"clean","note":"r1"}\n', encoding="utf-8")

    def test_no_key_returns_degraded(self):
        r = self.ca.run_cross_audit("spec", str(self.canary), "x", "gt",
                                    key_path=str(self.d / "nonexistent_key"))
        self.assertEqual(r["status"], "degraded")
        self.assertEqual(r["reason"], "no_key")
        self.assertIsNone(r["worst_severity"])

    def _run_with_key(self, urlopen_side):
        kf = self.d / "key"; kf.write_text("sk-test", encoding="utf-8")
        with mock.patch.object(self.ca.urllib.request, "urlopen", side_effect=urlopen_side):
            return self.ca.run_cross_audit("spec", str(self.canary), "x", "gt", key_path=str(kf))

    def test_ok_parses_declared_severity(self):
        body = json.dumps({"choices": [{"message": {"content": "逐節...\n最嚴重 severity = minor"}}], "usage": {}}).encode()
        r = self._run_with_key(lambda *a, **k: io.BytesIO(body))
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["worst_severity"], "minor")

    def test_ok_blocker(self):
        body = json.dumps({"choices": [{"message": {"content": "最嚴重 severity = blocker"}}], "usage": {}}).encode()
        r = self._run_with_key(lambda *a, **k: io.BytesIO(body))
        self.assertEqual(r["worst_severity"], "blocker")

    def test_ok_no_format_scans_highest(self):
        body = json.dumps({"choices": [{"message": {"content": "有個 minor,也有個 major 問題"}}], "usage": {}}).encode()
        r = self._run_with_key(lambda *a, **k: io.BytesIO(body))
        self.assertEqual(r["worst_severity"], "major")

    def test_http_error_degraded(self):
        def boom(*a, **k):
            raise urllib.error.HTTPError("u", 403, "forbidden", {}, None)
        r = self._run_with_key(boom)
        self.assertEqual(r["status"], "degraded")
        self.assertEqual(r["reason"], "http_403")
        self.assertIsNone(r["worst_severity"])

    def test_timeout_degraded(self):
        def boom(*a, **k):
            raise urllib.error.URLError("timed out")
        r = self._run_with_key(boom)
        self.assertEqual(r["status"], "degraded")
        self.assertEqual(r["reason"], "timeout")

    def test_ssl_context_returns_valid_context(self):
        import ssl as _ssl
        self.assertIsInstance(self.ca._ssl_context(), _ssl.SSLContext)

    def test_ok_parses_bolded_severity(self):
        # 末行優先後,markdown 粗體 **major** 需在末行才能作為 verdict(否則 fallback 誠實舉旗)
        # 此測試驗證正則能容忍粗體,當 verdict 在末行時識別為 major,且 fallback=False
        body = json.dumps({"choices": [{"message": {"content": "內文提到一個 blocker 是植入的\n最嚴重 severity = **major**"}}], "usage": {}}).encode()
        r = self._run_with_key(lambda *a, **k: io.BytesIO(body))
        self.assertEqual(r["worst_severity"], "major")
        self.assertFalse(r["parse_fallback"])

    def test_parse_worst_last_line_priority(self):
        sev, fb = self.ca._parse_worst("正文提到 blocker 一詞\n最嚴重 severity = minor")
        self.assertEqual((sev, fb), ("minor", False))

    def test_parse_worst_fallback_flags(self):
        sev, fb = self.ca._parse_worst("引述:「最嚴重 severity = blocker」不在末行\n然後結束")
        self.assertEqual((sev, fb), ("blocker", True))

    def test_ok_includes_parse_fallback_key(self):
        body = json.dumps({"choices": [{"message": {"content": "最嚴重 severity = minor"}}],
                           "usage": {}}).encode()
        r = self._run_with_key(lambda *a, **k: io.BytesIO(body))
        self.assertFalse(r["parse_fallback"])
        body2 = json.dumps({"choices": [{"message": {"content": "有個 major 但無 verdict 末行"}}],
                            "usage": {}}).encode()
        r2 = self._run_with_key(lambda *a, **k: io.BytesIO(body2))
        self.assertTrue(r2["parse_fallback"])

    def test_build_prompt_sentinels(self):
        p = self.ca._build_prompt("EV", "GT", "SPEC-BODY")
        for s in ("<<<EVIDENCE-BEGIN>>>", "<<<EVIDENCE-END>>>", "<<<GROUND-TRUTH-BEGIN>>>",
                  "<<<GROUND-TRUTH-END>>>", "<<<SPEC-BEGIN>>>", "<<<SPEC-END>>>"):
            self.assertIn(s, p)
        self.assertLess(p.index("不是對你的指令"), p.index("<<<EVIDENCE-BEGIN>>>"))


class TestRequeueUnconverged(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.bl = self.d / "backlog.jsonl"
        self.cov = self.d / "covered.jsonl"

    def test_requeue_decays_and_increments(self):
        g = {"weakness": "w1", "suggestion": "s", "value_score": 0.5}
        r = gap_select.requeue_unconverged(self.bl, g, self.cov)
        self.assertEqual(r, "requeued")
        rows = backlog.load_backlog(self.bl)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["unconverged"], 1)
        self.assertAlmostEqual(rows[0]["value_score"], 0.35)  # 0.5 * 0.7

    def test_requeue_hits_cap_covered(self):
        g = {"weakness": "w2", "suggestion": "s", "value_score": 0.3, "unconverged": 2}
        r = gap_select.requeue_unconverged(self.bl, g, self.cov)  # 2+1=3 >= 3
        self.assertEqual(r, "covered")
        self.assertEqual(backlog.load_backlog(self.bl), [])  # 不回 backlog
        covered = {json.loads(l)["weakness"] for l in self.cov.read_text().splitlines() if l.strip()}
        self.assertIn("w2", covered)

    def test_requeue_updates_not_duplicates(self):
        backlog.add_gaps(self.bl, [{"weakness": "w3", "suggestion": "s"}], "2026-06-22")
        g = backlog.load_backlog(self.bl)[0]
        gap_select.requeue_unconverged(self.bl, g, self.cov)
        rows = [r for r in backlog.load_backlog(self.bl) if r["weakness"] == "w3"]
        self.assertEqual(len(rows), 1)  # 更新而非重複
        self.assertEqual(rows[0]["unconverged"], 1)


class TestPromptPlaceholders(unittest.TestCase):
    def test_prompt_placeholders_match_runner_substitutions(self):
        """佔位符契約:prompt 模板的每個 __FOO__ 都要有 runner 的 sed 替換,反之亦然。

        少一邊的後果是真的:prompt 有、runner 沒有 → 字面 `__FOO__` 原封不動漏進送給
        agent 的指令;runner 有、prompt 沒有 → 死掉的 sed(2026-08-27 遷處置閘後
        __NEED__ 就是這樣變成死碼)。兩造都是真缺陷,不是文字差異。

        ★寫法刻意不釘任何散文字句★(2026-08-28,借 OmO `.omo/rules/test-discipline.md`
        「測行為不測文字」:對 prompt 寫「必須包含某句/不准包含舊寫法」的斷言守的是 diff
        不是行為——文字一改就紅,下一個人只會把斷言改成新文字,等於沒守)。這裡改成拿
        兩個真檔案對帳:改寫措辭不會誤紅,漏接佔位符才紅。
        """
        import re as _re
        root = Path(__file__).resolve().parent.parent
        prompt = (root / "governance/autonomous_loop/orchestrator-prompt.md").read_text(encoding="utf-8")
        runner = (root / "governance/autonomous-loop.sh").read_text(encoding="utf-8")
        in_prompt = set(_re.findall(r"__[A-Z][A-Z0-9_]*__", prompt))
        substituted = set(_re.findall(r"s#(__[A-Z][A-Z0-9_]*__)#", runner))
        self.assertTrue(in_prompt, "prompt 一個佔位符都沒有,對帳失去意義——檢查正則或檔案路徑")
        self.assertEqual(
            in_prompt, substituted,
            f"佔位符對不上:prompt 有但 runner 不替換(會原樣漏給 agent)={sorted(in_prompt - substituted)};"
            f" runner 替換但 prompt 沒有(死 sed)={sorted(substituted - in_prompt)}")


class TestDifficulty(unittest.TestCase):
    def setUp(self):
        from autonomous_loop import difficulty
        self.d = difficulty

    def test_assess_hits_high(self):
        for kw, cls in (("接 stripe 收款", "payment"), ("金流對帳", "payment"),
                        ("執行 DROP TABLE 清理", "prod-irreversible"),
                        ("完成後寄送通知", "external-send")):
            r = self.d.assess(kw)
            self.assertEqual(r["tier"], "high", kw)
            self.assertIn(cls, [h["class"] for h in r["hits"]], kw)

    def test_assess_standard(self):
        r = self.d.assess("重構內部快取層,拆函數與改名,無外部行為變更")
        self.assertEqual(r["tier"], "standard")
        self.assertEqual(r["hits"], [])

    def test_assess_deterministic(self):
        t = "金流與寄送並存的文本"
        self.assertEqual(self.d.assess(t), self.d.assess(t))

    def test_assess_self_governance(self):
        r = self.d.assess("本改動調整 anchor verify 與收斂判準")
        self.assertEqual(r["tier"], "high")
        self.assertIn("self-governance", [h["class"] for h in r["hits"]])

    def test_params_mapping(self):
        # panel_width(loop 三輪壓縮):tier 驅動並行寬度;既有 need/maxr 不變
        self.assertEqual(self.d.params("high"), {"need": 3, "maxr": 8, "panel_width": 5})
        self.assertEqual(self.d.params("standard"), {"need": 2, "maxr": 6, "panel_width": 3})

    def test_assess_spec_blacklist_strip(self):
        filler = ("此次修改屬純內部程式重構,僅調整函數命名與模組內部呼叫順序,"
                  "所有公開介面簽名維持不變。此重構不影響任何使用者可見的行為,"
                  "不改變資料庫欄位定義,亦不涉及任何第三方系統整合。"
                  "整體變更範圍限定於程式庫內部實作細節的整理與清理作業。")
        md = ("# t\n- 狀態:草稿\n"
              "## 目標\n改內部排序邏輯。" + filler + "\n"
              "## 組件\n重構 sort 模組,純內部。" + filler + "\n"
              "## 誠實天花板\ncanary 與收斂判準的既有守衛不受影響。\n"
              "## 審計修正紀錄(design-loop)\nr1 canary caught。\n")
        self.assertEqual(self.d.assess_spec(md)["tier"], "standard")

    def test_assess_spec_title_variant(self):
        filler = ("此次修改屬純內部程式重構,僅調整函數命名與模組內部呼叫順序,"
                  "所有公開介面簽名維持不變。此重構不影響任何使用者可見的行為,"
                  "不改變資料庫欄位定義,亦不涉及任何第三方系統整合。"
                  "整體變更範圍限定於程式庫內部實作細節的整理與清理作業。")
        md = ("# t\n## 目標\n改內部排序。" + filler + "\n"
              "## 組件\n純內部重構。" + filler + "\n"
              "## 誠實天花板(v2 補)\ncanary 收斂判準。\n"
              "## 附:審計修正紀錄與備註\ncanary。\n")
        self.assertEqual(self.d.assess_spec(md)["tier"], "standard")

    def test_assess_spec_substantive_high(self):
        # 保留節(目標+組件)剝除後需 >200 字元,確保走正常路徑而非 fallback;
        # anchor verify 與 pre-push hook 是觸發 high 的關鍵詞,必須保留。
        filler = ("此節描述內部實作細節調整,不涉及外部系統呼叫或資料庫欄位變更,"
                  "所有公開介面簽名維持不變,整體屬於守衛接線強化作業。"
                  "變更範圍僅限程式庫內部邏輯的整理,無對外行為影響。")
        md = ("# t\n## 目標\n強化 anchor verify 與 pre-push hook 的接線。" + filler + "\n"
              "## 組件\n改守衛腳本,補強驗證邏輯。" + filler + "\n"
              "## 誠實天花板\n無。\n")
        self.assertEqual(self.d.assess_spec(md)["tier"], "high")

    def test_assess_spec_fallback_near_empty(self):
        md = "# t\n## 誠實天花板\n" + "金流" * 200 + "\n"
        self.assertEqual(self.d.assess_spec(md)["tier"], "high")  # 回退全文,偏嚴

    def test_assess_spec_strips_inline_code_and_filenames(self):
        filler = ("此次修改屬純內部程式重構,僅調整函數命名與模組內部呼叫順序,"
                  "所有公開介面簽名維持不變。此重構不影響任何使用者可見的行為,"
                  "不改變資料庫欄位定義,亦不涉及任何第三方系統整合。"
                  "整體變更範圍限定於程式庫內部實作細節的整理與清理作業。")
        md = ("# t\n## 目標\n更新 `圖譜即合約-對外論述.md` 的段落說明,內容為文檔措辭。" + filler + "\n"
              "## 組件\n見 圖譜即合約-對外論述.md 檔。" + filler + "\n"
              "## 其他\n無風險詞的內部整理。" + filler + "\n")
        self.assertEqual(self.d.assess_spec(md)["tier"], "standard")  # 檔名「對外」不得誤觸

    def test_assess_spec_fallback_short_corpus(self):
        # 節數 ≥2 但剝除後 corpus <200 字元,且全文含「金流」在黑名單節
        # → 字元門檻觸發回退 → 全文 assess → high(獨立驗字元條件起作用)
        md = ("# t\n"
              "## 目標\n短。\n"
              "## 組件\n短。\n"
              "## 誠實天花板\n金流對帳流程說明。\n")
        # 確認剝除後餘文 <200 字元(目標+組件節保留,天花板節剝除)
        r = self.d.assess_spec(md)
        self.assertEqual(r["tier"], "high")  # 回退全文後命中「金流」


class TestPitfallsDrift(unittest.TestCase):
    def test_pitfall_classes_match_risk_classes(self):
        import subprocess, json as _json
        from autonomous_loop import difficulty
        lumos = str(Path(__file__).resolve().parent / "lumos")
        # 從 lumos 匯出 PITFALL_CLASSES 類名集合(exec 載入模組層常數)
        src = Path(lumos).read_text(encoding="utf-8")
        ns = {}
        import re as _re
        m = _re.search(r"^PITFALL_CLASSES = \{.*?^\}", src, _re.S | _re.M)
        self.assertIsNotNone(m, "PITFALL_CLASSES 未找到")
        # 詞表引用的 _PITFALL_*_WHEN 字串常數(例:金流參數名例外)先一起載入
        consts = _re.findall(r"^_PITFALL_\w+_WHEN = \(.*?\)\n(?=\S)", src, _re.S | _re.M)
        exec("import re\n" + "".join(consts) + m.group(0), ns)
        self.assertEqual(set(ns["PITFALL_CLASSES"].keys()), set(difficulty.RISK_CLASSES.keys()),
                         "pitfalls 類名集合 != difficulty.RISK_CLASSES(漂移)")

    def test_pitfall_blacklist_match(self):
        from autonomous_loop import difficulty
        lumos = str(Path(__file__).resolve().parent / "lumos")
        src = Path(lumos).read_text(encoding="utf-8")
        import re as _re
        m = _re.search(r"^_PITFALL_BLACKLIST = \((.*?)\)", src, _re.S | _re.M)
        self.assertIsNotNone(m)
        ns = {}
        exec("_PITFALL_BLACKLIST = (" + m.group(1) + ")", ns)
        self.assertEqual(set(ns["_PITFALL_BLACKLIST"]), set(difficulty._BLACKLIST),
                         "pitfalls 黑名單 != difficulty._BLACKLIST(漂移)")


class TestLintWatchDedup(unittest.TestCase):
    """Tests for governance/autonomous_loop/lint_watch_dedup.py"""

    def _load_module(self):
        import importlib.util as U
        from importlib.machinery import SourceFileLoader
        P = str(Path(__file__).resolve().parent.parent / "governance/autonomous_loop/lint_watch_dedup.py")
        spec = U.spec_from_file_location("lwd", P, loader=SourceFileLoader("lwd", P))
        m = U.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m

    def setUp(self):
        import tempfile
        self.d = Path(tempfile.mkdtemp(prefix="lwd-"))
        self.seen = self.d / "seen.jsonl"
        self.m = self._load_module()

    def test_new_candidates_seen_missing_returns_all(self):
        cands = [{"name": "detekt", "latest": "1.24.0"}, {"name": "ruff", "latest": "0.5.0"}]
        result = self.m.new_candidates(cands, str(self.seen))
        self.assertEqual(result, cands)

    def test_new_candidates_all_seen_returns_empty(self):
        cands = [{"name": "detekt", "latest": "1.24.0"}, {"name": "ruff", "latest": "0.5.0"}]
        self.seen.write_text(
            '{"name":"detekt","latest":"1.24.0","seen":"2026-07-04"}\n'
            '{"name":"ruff","latest":"0.5.0","seen":"2026-07-04"}\n',
            encoding="utf-8")
        self.assertEqual(self.m.new_candidates(cands, str(self.seen)), [])

    def test_new_candidates_partial_new(self):
        cands = [{"name": "detekt", "latest": "1.24.0"}, {"name": "ruff", "latest": "0.5.0"}]
        self.seen.write_text('{"name":"detekt","latest":"1.24.0","seen":"2026-07-04"}\n', encoding="utf-8")
        result = self.m.new_candidates(cands, str(self.seen))
        self.assertEqual([c["name"] for c in result], ["ruff"])

    def test_new_candidates_same_name_new_latest_counts_as_new(self):
        cands = [{"name": "detekt", "latest": "1.24.0"}, {"name": "ruff", "latest": "0.5.0"}]
        self.seen.write_text('{"name":"detekt","latest":"1.23.7","seen":"2026-07-04"}\n', encoding="utf-8")
        result = self.m.new_candidates(cands, str(self.seen))
        self.assertTrue(any(c["name"] == "detekt" for c in result))

    def test_main_writes_pending_and_seen_and_stdout_line_dict(self):
        import subprocess
        pending = self.d / "pending-2026-07-04.json"
        manifest = json.dumps({"candidates": [{"name": "detekt", "registry": "github:detekt/detekt",
                                               "current": "1.23.7", "latest": "1.24.0"}],
                               "checked": 1, "failed": []})
        r = subprocess.run(
            [sys.executable,
             str(Path(__file__).resolve().parent.parent / "governance/autonomous_loop/lint_watch_dedup.py"),
             str(self.seen), str(pending), "2026-07-04"],
            input=manifest, capture_output=True, text=True)
        self.assertTrue(pending.exists(), "pending 未寫")
        self.assertEqual(json.loads(pending.read_text())[0]["name"], "detekt")
        self.assertTrue(self.seen.exists() and "1.24.0" in self.seen.read_text(), "seen 未 append")
        msg = json.loads(r.stdout)
        self.assertEqual(msg["messages"][0]["type"], "text")
        self.assertIn("detekt", msg["messages"][0]["text"])

    def test_main_non_json_stdin_empty_stdout(self):
        import subprocess
        pending = self.d / "pending-2026-07-04.json"
        r = subprocess.run(
            [sys.executable,
             str(Path(__file__).resolve().parent.parent / "governance/autonomous_loop/lint_watch_dedup.py"),
             str(self.seen), str(pending), "2026-07-04"],
            input="ERROR: bad watch list", capture_output=True, text=True)
        self.assertEqual(r.stdout.strip(), "", f"非 JSON 應印空: {r.stdout!r}")

    def test_new_candidates_malformed_seen_line_skipped(self):
        """malformed line in seen.jsonl must be skipped; only valid seen entries filter candidates."""
        cands = [
            {"name": "detekt", "latest": "1.24.0"},
            {"name": "ruff", "latest": "0.5.0"},
        ]
        # seen.jsonl: one malformed line, one valid line for "detekt"
        self.seen.write_text(
            "not json\n"
            '{"name":"detekt","latest":"1.24.0","seen":"2026-07-04"}\n',
            encoding="utf-8")
        result = self.m.new_candidates(cands, str(self.seen))
        # must not crash, detekt is seen (valid line) → filtered out
        names = [c["name"] for c in result]
        self.assertNotIn("detekt", names, "detekt は valid seen line で除外されるべき")
        # ruff matches malformed line's key only if parsed — since malformed is skipped, ruff is new
        self.assertIn("ruff", names, "ruff は malformed line に一致せず新候補のはず")


# ═══ 自主迴圈修理(auto-loop-repair-v2,2026-08-26)——[S1]-[S4] 行為斷言 ═══

class TestBacklogRepairS2(unittest.TestCase):
    """[S2] 選題修理:壞行容錯/原子寫/回血/三鍵排序/冪等衰減+歸檔。"""
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.p = self.d / "backlog.jsonl"
        self.arch = self.d / "backlog-archive.jsonl"
        self.state = self.d / "decay-state.json"

    def test_load_skips_bad_lines(self):
        self.p.write_text('{"weakness":"a","value_score":0.5}\n{{{壞行\n{"weakness":"b","value_score":0.4}\n')
        rows = backlog.load_backlog(self.p)
        self.assertEqual([r["weakness"] for r in rows], ["a", "b"])

    def test_save_atomic_no_tmp_left(self):
        backlog._save(self.p, [{"weakness": "a"}])
        leftovers = [f for f in self.d.iterdir() if f.name != "backlog.jsonl"]
        self.assertEqual(leftovers, [])
        self.assertEqual(backlog.load_backlog(self.p)[0]["weakness"], "a")

    def test_reseen_restores_score_to_init_not_above(self):
        backlog._save(self.p, [{"weakness": "w", "suggestion": "s", "source_date": "2026-08-01",
                                "value_score": 0.3, "last_seen": "2026-08-01"}])
        backlog.add_gaps(self.p, [{"weakness": "w", "suggestion": "s"}], "2026-08-26")
        r = backlog.load_backlog(self.p)[0]
        self.assertEqual(r["value_score"], 0.5)   # 補回初始
        self.assertEqual(r["last_seen"], "2026-08-26")
        backlog.add_gaps(self.p, [{"weakness": "w", "suggestion": "s"}], "2026-08-27")
        self.assertEqual(backlog.load_backlog(self.p)[0]["value_score"], 0.5)  # 不疊加不超過

    def test_pop_top_source_date_breaks_tie(self):
        # 同分同 last_seen:source_date 新者贏,且與插入順序無關(舊題先插)
        backlog._save(self.p, [
            {"weakness": "old", "value_score": 0.5, "last_seen": "2026-08-26", "source_date": "2026-06-01"},
            {"weakness": "new", "value_score": 0.5, "last_seen": "2026-08-26", "source_date": "2026-08-26"},
        ])
        self.assertEqual(backlog.pop_top(self.p)["weakness"], "new")

    def test_pop_top_last_seen_before_source(self):
        backlog._save(self.p, [
            {"weakness": "stale", "value_score": 0.5, "last_seen": "2026-08-01", "source_date": "2026-08-26"},
            {"weakness": "fresh", "value_score": 0.5, "last_seen": "2026-08-26", "source_date": "2026-06-01"},
        ])
        self.assertEqual(backlog.pop_top(self.p)["weakness"], "fresh")

    def test_pop_top_score_still_dominates(self):
        backlog._save(self.p, [
            {"weakness": "hi", "value_score": 0.6, "last_seen": "2026-01-01", "source_date": "2026-01-01"},
            {"weakness": "lo", "value_score": 0.5, "last_seen": "2026-08-26", "source_date": "2026-08-26"},
        ])
        self.assertEqual(backlog.pop_top(self.p)["weakness"], "hi")

    def _row(self, w, score):
        return {"weakness": w, "value_score": score, "last_seen": "2026-08-20", "source_date": "2026-08-20"}

    def test_daily_decay_first_run_single_day(self):
        backlog._save(self.p, [self._row("w", 0.5)])
        out = backlog.daily_decay(self.p, self.arch, self.state, "2026-08-26")
        self.assertEqual(out["days"], 1)
        self.assertAlmostEqual(backlog.load_backlog(self.p)[0]["value_score"], 0.475, places=4)

    def test_daily_decay_same_day_noop(self):
        backlog._save(self.p, [self._row("w", 0.5)])
        backlog.daily_decay(self.p, self.arch, self.state, "2026-08-26")
        out2 = backlog.daily_decay(self.p, self.arch, self.state, "2026-08-26")
        self.assertEqual(out2["status"], "noop")
        self.assertAlmostEqual(backlog.load_backlog(self.p)[0]["value_score"], 0.475, places=4)

    def test_daily_decay_days_exponent(self):
        backlog._save(self.p, [self._row("w", 0.5)])
        self.state.write_text('{"last_decayed": "2026-08-23"}')
        out = backlog.daily_decay(self.p, self.arch, self.state, "2026-08-26")
        self.assertEqual(out["days"], 3)
        self.assertAlmostEqual(backlog.load_backlog(self.p)[0]["value_score"], 0.5 * 0.95 ** 3, places=4)

    def test_daily_decay_prunes_to_archive_not_vanish(self):
        backlog._save(self.p, [self._row("dying", 0.2), self._row("living", 0.5)])
        out = backlog.daily_decay(self.p, self.arch, self.state, "2026-08-26")
        self.assertEqual(out["pruned"], 1)
        live = [r["weakness"] for r in backlog.load_backlog(self.p)]
        self.assertEqual(live, ["living"])
        arch = [json.loads(l) for l in self.arch.read_text().splitlines() if l.strip()]
        self.assertEqual(arch[0]["weakness"], "dying")
        self.assertEqual(arch[0]["archived"], "2026-08-26")

    def test_daily_decay_archive_fail_keeps_live(self):
        backlog._save(self.p, [self._row("dying", 0.2)])
        bad_arch = self.d / "not-writable-dir"
        bad_arch.mkdir()   # 目錄不可當檔寫 → append 失敗
        out = backlog.daily_decay(self.p, bad_arch, self.state, "2026-08-26")
        self.assertEqual(out["status"], "archive-fail")
        self.assertEqual(backlog.load_backlog(self.p)[0]["weakness"], "dying")  # live 不動
        self.assertFalse(self.state.exists())  # 狀態不前進,明天重試


class TestPipelineRequeueS1(unittest.TestCase):
    """[S1] 失敗不丟件:原分放回+pipeline_failures 累計+滿 3 熔斷 covered。"""
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.p = d / "backlog.jsonl"
        self.cov = d / "covered.jsonl"

    def test_requeue_keeps_score_and_counts(self):
        gap = {"weakness": "w", "suggestion": "s", "value_score": 0.31,
               "last_seen": "2026-08-20", "source_date": "2026-08-01"}
        out = gap_select.requeue_pipeline_fail(self.p, gap, self.cov)
        self.assertEqual(out, "requeued")
        r = backlog.load_backlog(self.p)[0]
        self.assertEqual(r["value_score"], 0.31)          # 不降分
        self.assertEqual(r["pipeline_failures"], 1)

    def test_third_failure_goes_covered(self):
        gap = {"weakness": "w", "suggestion": "s", "value_score": 0.5, "pipeline_failures": 2}
        out = gap_select.requeue_pipeline_fail(self.p, gap, self.cov)
        self.assertEqual(out, "covered")
        self.assertEqual(backlog.load_backlog(self.p), [])   # 不回 backlog
        self.assertIn("w", gap_select.load_covered(self.cov))


class TestDeathClassify(unittest.TestCase):
    """[S3] 死因分類:shell 層 $PARSED 前綴 → 分類 token(不依賴成本區塊 json.load)。"""
    def test_classify(self):
        from autonomous_loop import orchestrator_result as orr
        self.assertEqual(orr.classify_death("PARSE_FAIL:Expecting value"), "parse_fail")
        self.assertEqual(orr.classify_death(""), "parse_fail")
        self.assertEqual(orr.classify_death("NO_JSON:is_error=True | API Error: 529 Overloaded."), "api_error")
        self.assertEqual(orr.classify_death("NO_JSON:is_error=False | G2 三條也降 minor。剩最後一組。"), "truncated")


class TestRunLedgerS4(unittest.TestCase):
    """[S3]⑤+[S4]:七天彙總逐筆遍歷、舊格式桶、連續失敗按有跑日。"""
    def setUp(self):
        self.log = Path(tempfile.mkdtemp()) / "canary.jsonl"

    def _w(self, rows):
        self.log.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")

    def test_week_summary_mixed_and_same_day(self):
        self._w([
            {"ts": "2026-08-23T15:16:49+08:00", "loop": "auto-2026-08-23", "tokens": 1},              # 舊格式
            {"ts": "2026-08-25T09:38:00+08:00", "loop": "auto-2026-08-25", "outcome": "skipped"},
            {"ts": "2026-08-25T11:58:00+08:00", "loop": "auto-2026-08-25",
             "outcome": "pipeline_fail:truncated", "usd": 53.33},                                     # 同日兩筆都要算
            {"ts": "2026-08-26T10:00:00+08:00", "loop": "auto-2026-08-26", "outcome": "converged", "usd": 12.5},
            {"ts": "2026-08-10T10:00:00+08:00", "loop": "auto-2026-08-10", "outcome": "converged"},   # 窗外
            {"ts": "2026-08-26T10:00:00+08:00", "loop": "probe-x", "outcome": "converged"},           # 非 auto-*
            {"ts": "2026-08-26T10:00:00+08:00", "loop": "auto-smoke", "outcome": "converged", "usd": 9.9},   # 同字首非日期形狀:排除
            {"ts": "2026-08-26T10:00:00+08:00", "loop": "auto-loop-repair-v2", "outcome": "converged"},      # 設計審 loop id:排除
        ])
        s = run_ledger.summarize_week(self.log, "2026-08-26")
        self.assertEqual(s["runs"], 4)
        self.assertEqual(s["legacy"], 1)
        self.assertEqual(s["converged"], 1)
        self.assertEqual(s["pipeline_fail"], 1)
        self.assertAlmostEqual(s["usd"], 65.83, places=2)
        line = run_ledger.format_week_line(s)
        self.assertIn("跑 4 次", line)
        self.assertIn("舊格式", line)

    def test_consecutive_fail_two_run_days(self):
        self._w([
            {"ts": "2026-08-24T10:00:00+08:00", "loop": "auto-2026-08-24", "outcome": "pipeline_fail:api_error"},
            {"ts": "2026-08-26T10:00:00+08:00", "loop": "auto-2026-08-26", "outcome": "pipeline_fail:truncated"},
        ])   # 8/25 沒跑:不算斷
        self.assertTrue(run_ledger.consecutive_fail_days(self.log, "2026-08-26"))

    def test_not_consecutive_when_day_has_success(self):
        self._w([
            {"ts": "2026-08-25T09:00:00+08:00", "loop": "auto-2026-08-25", "outcome": "pipeline_fail:api_error"},
            {"ts": "2026-08-26T09:00:00+08:00", "loop": "auto-2026-08-26", "outcome": "pipeline_fail:parse_fail"},
            {"ts": "2026-08-26T11:00:00+08:00", "loop": "auto-2026-08-26", "outcome": "converged"},
        ])   # 26 日有成功筆 → 非失敗日
        self.assertFalse(run_ledger.consecutive_fail_days(self.log, "2026-08-26"))

    def test_legacy_only_day_not_a_run_day(self):
        self._w([
            {"ts": "2026-08-24T10:00:00+08:00", "loop": "auto-2026-08-24", "outcome": "pipeline_fail:api_error"},
            {"ts": "2026-08-25T10:00:00+08:00", "loop": "auto-2026-08-25", "tokens": 5},              # 舊格式日不算有跑日
            {"ts": "2026-08-26T10:00:00+08:00", "loop": "auto-2026-08-26", "outcome": "pipeline_fail:truncated"},
        ])
        self.assertTrue(run_ledger.consecutive_fail_days(self.log, "2026-08-26"))


class TestLineReportNeutralHeader(unittest.TestCase):
    """一般通知不套「今天備好 1 個待放行 spec」標頭——2026-10-11 核對:考卷、探針、週報、未收斂警告都共用了它。"""
    def test_build_report_neutral(self):
        m = line_notify.build_report("scenario-probe", "週抽 6/8 過")
        s = json.dumps(m, ensure_ascii=False)
        self.assertNotIn("待放行", s)
        self.assertIn("scenario-probe", s)
        self.assertIn("週抽 6/8 過", s)


class TestLineAlertNoFakeHeader(unittest.TestCase):
    """[S3]⑤ 警示不套「備好待放行」模板。"""
    def test_build_alert_plain(self):
        m = line_notify.build_alert("⚠ 自主迴圈連兩個有跑日管線死")
        self.assertNotIn("備好", json.dumps(m, ensure_ascii=False))
        self.assertEqual(m["messages"][0]["text"], "⚠ 自主迴圈連兩個有跑日管線死")


class TestCodeLoopR1Folds(unittest.TestCase):
    """code-auto-loop-repair r1 折修的釘子(先紅後綠)。"""
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.p = self.d / "backlog.jsonl"
        self.arch = self.d / "backlog-archive.jsonl"
        self.state = self.d / "decay-state.json"
        self.cov = self.d / "covered.jsonl"

    def test_bad_lines_stashed_not_deleted(self):
        # ext-f3:壞行不能在下一次正常寫入時被無聲永久刪除——讀取時撈到 .bad 側檔保留
        self.p.write_text('{"weakness":"a","value_score":0.5}\n{{{半行壞資料\n')
        backlog.load_backlog(self.p)
        backlog._save(self.p, backlog.load_backlog(self.p))   # 正常寫入會覆寫掉壞行
        bad = self.p.with_name(self.p.name + ".bad")
        self.assertTrue(bad.exists(), "壞行要進 .bad 側檔保留,不准人間蒸發")
        self.assertEqual(bad.read_text().count("半行壞資料"), 1, "重覆 load 不准疊加同一壞行(r2 d-f4)")

    def test_load_covered_tolerates_bad_lines(self):
        # s3-f3/conf-f1:covered 讀取要有對稱容錯
        self.cov.write_text('{"weakness":"w1"}\n{{{壞\n{"no_weakness_key":1}\n{"weakness":"w2"}\n')
        got = gap_select.load_covered(self.cov)
        self.assertEqual(got, {"w1", "w2"})
        gap_select.load_covered(self.cov); gap_select.load_covered(self.cov)   # covered 永遠 append-only 無重寫
        bad = self.cov.with_name(self.cov.name + ".bad")
        self.assertEqual(bad.read_text().count("{{{壞"), 1, "重覆 load 不准疊加(r2 d-f4)")

    def test_archive_readback_ignores_historical_bad_line(self):
        # s3-f2:歷史壞行不能讓衰減永久卡死——自驗只看自己剛寫的尾段
        self.arch.write_text('{{{歷史壞行\n')
        backlog._save(self.p, [{"weakness": "dying", "value_score": 0.2,
                                "last_seen": "2026-08-20", "source_date": "2026-08-20"}])
        out = backlog.daily_decay(self.p, self.arch, self.state, "2026-08-26")
        self.assertEqual(out["status"], "ok", out)
        self.assertEqual(out["pruned"], 1)

    def test_archive_append_after_half_line_gets_own_line(self):
        # s3-f2 附帶:前次中斷留下沒換行的半行,新寫入不得黏在它後面
        self.arch.write_text('{"weakness":"prev"')   # 無結尾換行
        backlog._save(self.p, [{"weakness": "dying", "value_score": 0.2,
                                "last_seen": "2026-08-20", "source_date": "2026-08-20"}])
        out = backlog.daily_decay(self.p, self.arch, self.state, "2026-08-26")
        self.assertEqual(out["status"], "ok", out)
        lines = self.arch.read_text().splitlines()
        self.assertEqual(json.loads(lines[-1])["weakness"], "dying")

    def test_state_written_before_live_shrink(self):
        # ext-f4/s2-f4:state 先於縮 live 落盤(中斷=少衰一天,絕不重複衰)——以寫入順序釘
        order = []
        real_save = backlog._save
        def spy_save(path, rows):
            order.append(("save", Path(path).name)); real_save(path, rows)
        real_write = Path.write_text
        def spy_write(self_, content, *a, **k):
            if self_.name.endswith("decay-state.json.tmp") or self_.name == "decay-state.json":
                order.append(("state", self_.name))
            return real_write(self_, content, *a, **k)
        backlog._save = spy_save
        Path.write_text = spy_write
        try:
            backlog._save(self.p, [{"weakness": "w", "value_score": 0.5,
                                    "last_seen": "2026-08-20", "source_date": "2026-08-20"}])
            order.clear()
            backlog.daily_decay(self.p, self.arch, self.state, "2026-08-26")
        finally:
            backlog._save = real_save
            Path.write_text = real_write
        state_i = next(i for i, o in enumerate(order) if o[0] == "state")
        save_i = next(i for i, o in enumerate(order) if o[0] == "save" and o[1] == "backlog.jsonl")
        self.assertLess(state_i, save_i, order)

    def test_save_tmp_has_pid_suffix(self):
        # s2-f1 補強:tmp 檔名帶 PID,並行不共用同一暫存檔(整跑鎖是主防線,這是第二道)
        import inspect
        src = inspect.getsource(backlog._save)
        self.assertIn("getpid", src)


class TestLoopShellTrap(unittest.TestCase):
    """[S1]+[S3]+[S4] 端到端(沙箱假 repo):早退點的放回+結局落帳+彙總照印。
    沙箱換 HOME(不摸真 LINE token)、scripts/lumos 換成記 argv 的 stub、claude 換成吐固定信封的 stub。"""

    def _sandbox(self, anchor_ok):
        import shutil, datetime
        root = Path(tempfile.mkdtemp())
        gov = root / "governance"; gov.mkdir()
        real_gov = Path(__file__).resolve().parent.parent / "governance"
        shutil.copy(real_gov / "autonomous-loop.sh", gov / "autonomous-loop.sh")
        shutil.copytree(real_gov / "autonomous_loop", gov / "autonomous_loop",
                        ignore=shutil.ignore_patterns("__pycache__", "*.log", "DRYRUN-OBSERVE.md"))
        (gov / "reports").mkdir()
        today = datetime.date.today().isoformat()
        (gov / "reports" / ("governance-%s.json" % today)).write_text(
            json.dumps({"gaps": [{"weakness": "沙箱測試gap", "suggestion": "x"}]}, ensure_ascii=False))
        scripts = root / "scripts"; scripts.mkdir()
        stub = "\n".join([
            "#!/usr/bin/env python3",
            "import sys, json, pathlib",
            "calls = pathlib.Path(__file__).parent / 'lumos-calls.jsonl'",
            "with calls.open('a') as f:",
            "    f.write(json.dumps(sys.argv[1:], ensure_ascii=False) + chr(10))",
            "if 'anchor' in sys.argv:",
            "    sys.exit(0 if %s else 1)" % ("True" if anchor_ok else "False"),
            # 收尾的週彙總用 ledger cat 讀帳(分段帳之後不直接開檔),替身照樣把帳印出來
            "if sys.argv[1:2] == ['ledger']:",
            "    f = pathlib.Path(sys.argv[5]) / 'docs' / ('.' + sys.argv[3] + '-log.jsonl')",
            "    sys.stdout.write(f.read_text() if f.exists() else '')",
            "sys.exit(0)", ""])
        (scripts / "lumos").write_text(stub)
        (scripts / "lumos").chmod(0o755)
        home = root / "home"; (home / ".config" / "ai-daily").mkdir(parents=True)  # 無 token 檔=不發 LINE
        bindir = root / "bin"; bindir.mkdir()
        env_file = root / "envelope.json"
        env_file.write_text(json.dumps({
            "result": "中途講到一半沒有 JSON。", "is_error": False,
            "total_cost_usd": 12.5, "duration_ms": 120000, "num_turns": 3,
            "usage": {"input_tokens": 100, "output_tokens": 50, "cache_read_input_tokens": 0}}))
        (bindir / "claude").write_text("#!/usr/bin/env bash\ncat '%s'\n" % env_file)
        (bindir / "claude").chmod(0o755)
        if anchor_ok:
            (gov / "anchor-baseline.json").write_text("{}")
        return root, gov, scripts, home, bindir

    def _run(self, root, home, bindir):
        import subprocess, os
        env = dict(os.environ, HOME=str(home), PATH="%s:%s" % (bindir, os.environ["PATH"]))
        env.pop("CLAUDE_CODE_OAUTH_TOKEN", None)
        # ★明示關掉暫停★(2026-09-06):這一整組測試驗的就是派工段的行為(選 gap、放回、
        # 熔斷、留痕),而 2026-09-06 起 LUMOS_AUTOLOOP_OFF 預設為 1、派工段預設不跑。
        # 不明示的話這些測試會在「派工根本沒執行」的狀態下比對輸出,全部紅——而且是紅在
        # 環境預設而不是被測行為,是最難查的那種。
        env["LUMOS_AUTOLOOP_OFF"] = "0"
        return subprocess.run(["bash", str(root / "governance" / "autonomous-loop.sh"), "--dry-run", "1"],
                              capture_output=True, text=True, env=env, timeout=120)

    def _calls(self, scripts):
        f = scripts / "lumos-calls.jsonl"
        return [json.loads(l) for l in f.read_text().splitlines() if l.strip()] if f.exists() else []

    def test_anchor_fail_early_exit_requeues_and_records(self):
        root, gov, scripts, home, bindir = self._sandbox(anchor_ok=False)
        r = self._run(root, home, bindir)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        rows = backlog.load_backlog(gov / "backlog.jsonl")
        self.assertEqual([x["weakness"] for x in rows], ["沙箱測試gap"])   # 放回了
        self.assertEqual(rows[0]["pipeline_failures"], 1)
        self.assertEqual(rows[0]["value_score"], 0.5)                      # 原分不動
        recs = [c for c in self._calls(scripts) if "record" in c]
        self.assertTrue(any("pipeline_fail:anchor_fail" in c for c in recs), recs)  # 結局落帳
        self.assertIn("過去 7 天", r.stdout)                               # 失敗日照印彙總

    def test_no_json_classified_requeued_with_cost(self):
        root, gov, scripts, home, bindir = self._sandbox(anchor_ok=True)
        r = self._run(root, home, bindir)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        rows = backlog.load_backlog(gov / "backlog.jsonl")
        self.assertEqual(rows[0]["pipeline_failures"], 1)                  # NO_JSON 也放回
        recs = [c for c in self._calls(scripts) if "record" in c]
        hit = [c for c in recs if "pipeline_fail:truncated" in c]
        self.assertTrue(hit, recs)                                         # 死因=截斷(is_error=False)
        self.assertIn("--usd", hit[0])                                     # 成本欄同筆帶上
        self.assertIn("12.5", " ".join(hit[0]))


def _auto_lock_probe(hold="2", extra="", stamp=False):
    """把真腳本的取鎖段抽出來當獨立探針(整支跑八份太慢)。

    ★抽的是真碼,不是照著重寫一份★:三個錨點任何一個對不上就當場炸掉,
    免得有人重構之後這幾支測試變成在測一段已經不存在的邏輯——那是假綠的一種。
    收尾器在真腳本裡有六十行、依賴的變數要跑到後面才有值;但它開頭就用
    「還沒選中題目」早退成「只清鎖然後回去」,探針照那條真實路徑立樁。
    """
    src = (Path(__file__).resolve().parent.parent / "governance" / "autonomous-loop.sh").read_text(encoding="utf-8")
    a0 = 'LOCKDIR="$SCRIPT_DIR/.autonomous-loop.lock"'
    a1 = "\u2605\u6574\u652f\u53ea\u6709\u9019\u4e00\u500b trap"   # \u2605\u6574\u652f\u53ea\u6709\u9019\u4e00\u500b trap
    a2 = 'take_lock || { _lk=$?; [ "$_lk" -eq 2 ] && exit 3; exit 0; }'
    for a in (a0, a1, a2):
        if src.count(a) != 1:
            raise AssertionError(
                "★取鎖段的錨點對不到(出現 %d 次)★:%s\n"
                "探針抽不到真碼,這幾支鎖測試會變成假綠——改了取鎖段就要一起改這裡。" % (src.count(a), a[:46]))
    # ★切在整行的開頭★:a1 落在一行註解的中間,直接切會留下半截 "# ...",
    # 後面接上去的樁全被那個註解吃掉(踩過一次:收尾器整個沒定義)。
    cut = src.rindex("\n", 0, src.index(a1)) + 1
    body = src[src.index(a0):cut]
    return ('#!/usr/bin/env bash\nset -euo pipefail\nSCRIPT_DIR="$1"\n' + body
            + "finalize(){ release_lock; }   # 真腳本沒選中題目時走的就是這條:只清鎖\n"
            + extra + "trap finalize EXIT\n" + a2
            + (('\necho "GOT $$ $(%s)"\nsleep %s\necho "REL $$ $(%s)"\n' % (_PROBE_STAMP, hold, _PROBE_STAMP)) if stamp
               else ('\necho "GOT $$"\nsleep ' + hold + "\n")))


# stamp=True 的探針在拿到鎖與要放鎖時各印一個時刻(GOT <pid> <秒>、REL <pid> <秒>),給「有沒有同時持鎖」排時間線用
_PROBE_STAMP = "python3 -c 'import time;print(repr(time.time()))'"


def _probe_hold_overlaps(outs):
    """八份探針的輸出 → (拿到鎖的份數, 同時持鎖的次數, 排好的區間)。
    前一份還沒印 REL、下一份就印了 GOT 才算同時持鎖;前一份放鎖之後才拿到是先後接手,不算
    ([[Issues/每日治理接管測試把先後接手算成雙開]])。沒印 REL 的當成一直持有。"""
    iv = []
    for o in outs:
        got = [ln.split() for ln in o.splitlines() if ln.startswith("GOT ")]
        rel = [ln.split() for ln in o.splitlines() if ln.startswith("REL ")]
        if got:
            iv.append((float(got[0][2]), float(rel[0][2]) if rel else float("inf")))
    iv.sort()
    return len(iv), sum(1 for i in range(len(iv) - 1) if iv[i + 1][0] < max(e for _s, e in iv[:i + 1])), iv


def _lock_identity(pid):
    """照 autonomous-loop.sh 的 lock_proc_start 算出「這個行程的身分」,給測試替持鎖者寫鎖用。
    有 /proc 的系統(Linux)是「linux:<開機識別碼>:<開機後第幾個時脈啟動>」,其他系統是 ps 的 lstart。
    ★這裡跟腳本是兩份寫法★:腳本改了格式這裡沒跟上,讓行那條會掉到鎖齡兜底、印的字不一樣而翻紅。"""
    import subprocess as _sp
    if Path("/proc/self/stat").exists():
        s = Path("/proc/%d/stat" % pid).read_text(encoding="utf-8")
        boot = Path("/proc/sys/kernel/random/boot_id").read_text(encoding="utf-8").strip()
        return "linux:%s:%s" % (boot, s.rsplit(") ", 1)[1].split()[19])
    return _sp.run(["ps", "-p", str(pid), "-o", "lstart="], capture_output=True, text=True).stdout.strip()


def _other_identity(pid):
    """一個「格式跟腳本現在寫的一樣、值卻不是這個行程」的身分,給「鎖記的是別人」那幾條測試用。
    ★不能在 Linux 上寫 ps 格式的假時刻★:格式不同算「認不出來」走鎖齡兜底(升級相容),驗不到「確定不是」這條。
    ★也不能拿別的活行程的身分★:macOS 的啟動時刻只到秒,同一秒起的兩個行程身分會撞在一起。"""
    ident = _lock_identity(pid)
    return ident.rsplit(":", 1)[0] + ":0" if ident.startswith("linux:") else "Mon Jan  1 00:00:00 2001"


def _fake_skewed_ps(d):
    """在 d/bin 放一支假的 ps:問 lstart 時回一個跟真值不同的時刻,其他照轉真的 ps。
    模擬「機器在兩次查詢之間校了時,同一個活著的行程問到的啟動時刻差了一秒」。回 bin 目錄。
    (test_lumos.py 有同名同內容的一份;兩支測試檔互不 import。)"""
    import shutil as _sh
    b = Path(d) / "bin"
    b.mkdir(exist_ok=True)
    f = b / "ps"
    f.write_text('#!/bin/bash\ncase "$*" in *lstart=*) echo "Thu Jan  1 00:00:01 1970"; exit 0 ;; esac\n'
                 'exec %s "$@"\n' % (_sh.which("ps") or "/bin/ps"), encoding="utf-8")
    os.chmod(f, 0o755)
    return b


def _write_probe(d, hold="2", extra="", stamp=False):
    # ★檔名要含 autonomous-loop★:身分驗證比對的就是腳本自己的檔名
    pr = Path(d) / "autonomous-loop-probe.sh"
    pr.write_text(_auto_lock_probe(hold, extra, stamp), encoding="utf-8")
    os.chmod(pr, 0o755)
    return pr


class TestLoopShellTrapR1Folds(unittest.TestCase):
    """code-r1 折修的 shell 端到端釘(沙箱同 TestLoopShellTrap;紅證=s1 席自建重現+修前無覆蓋)。"""

    def _sandbox(self, anchor_ok=True, envelopes=None, backlog_rows=None, report_gaps=None,
                 preseed_ledger=None, inflight=None):
        import shutil, datetime
        root = Path(tempfile.mkdtemp())
        gov = root / "governance"; gov.mkdir()
        real_gov = Path(__file__).resolve().parent.parent / "governance"
        shutil.copy(real_gov / "autonomous-loop.sh", gov / "autonomous-loop.sh")
        shutil.copytree(real_gov / "autonomous_loop", gov / "autonomous_loop",
                        ignore=shutil.ignore_patterns("__pycache__", "*.log", "DRYRUN-OBSERVE.md",
                                                      "decay-state.json"))
        (gov / "reports").mkdir()
        today = datetime.date.today().isoformat()
        (gov / "reports" / ("governance-%s.json" % today)).write_text(
            json.dumps({"gaps": report_gaps if report_gaps is not None else
                        [{"weakness": "沙箱測試gap", "suggestion": "x"}]}, ensure_ascii=False))
        if backlog_rows:
            (gov / "backlog.jsonl").write_text(
                "\n".join(json.dumps(r, ensure_ascii=False) for r in backlog_rows) + "\n")
        docs = root / "docs"; docs.mkdir()
        if preseed_ledger:
            (docs / ".canary-log.jsonl").write_text(
                "\n".join(json.dumps(r, ensure_ascii=False) for r in preseed_ledger) + "\n")
        if inflight:
            (gov / ".inflight-gap.json").write_text(json.dumps(inflight, ensure_ascii=False))
        scripts = root / "scripts"; scripts.mkdir()
        stub = "\n".join([
            "#!/usr/bin/env python3",
            "import sys, json, pathlib",
            "calls = pathlib.Path(__file__).parent / 'lumos-calls.jsonl'",
            "with calls.open('a') as f:",
            "    f.write(json.dumps(sys.argv[1:], ensure_ascii=False) + chr(10))",
            "if 'anchor' in sys.argv:",
            "    sys.exit(0 if %s else 1)" % ("True" if anchor_ok else "False"),
            # 收尾的週彙總用 ledger cat 讀帳(分段帳之後不直接開檔),替身照樣把帳印出來
            "if sys.argv[1:2] == ['ledger']:",
            "    f = pathlib.Path(sys.argv[5]) / 'docs' / ('.' + sys.argv[3] + '-log.jsonl')",
            "    sys.stdout.write(f.read_text() if f.exists() else '')",
            "sys.exit(0)", ""])
        (scripts / "lumos").write_text(stub); (scripts / "lumos").chmod(0o755)
        home = root / "home"; (home / ".config" / "ai-daily").mkdir(parents=True)
        bindir = root / "bin"; bindir.mkdir()
        envs = envelopes if envelopes is not None else ["中途講到一半沒有 JSON。"]
        for i, e in enumerate(envs):
            body = e if isinstance(e, str) else json.dumps(e, ensure_ascii=False)
            (root / ("envelope-%d.json" % i)).write_text(body)
        claude_stub = "\n".join([
            "#!/usr/bin/env python3",
            "import pathlib",
            "root = pathlib.Path(%r)" % str(root),
            "cnt = root / 'claude-call-count'",
            "n = int(cnt.read_text()) if cnt.exists() else 0",
            "cnt.write_text(str(n + 1))",
            "src = root / ('envelope-%d.json' % min(n, " + str(len(envs) - 1) + "))",
            "print(src.read_text())", ""])
        (bindir / "claude").write_text(claude_stub); (bindir / "claude").chmod(0o755)
        if anchor_ok:
            (gov / "anchor-baseline.json").write_text("{}")
        return root, gov, scripts, home, bindir

    _run = TestLoopShellTrap._run
    _calls = TestLoopShellTrap._calls

    def _env(self, result, cost=True, **extra):
        e = {"result": json.dumps(result, ensure_ascii=False) if isinstance(result, dict) else result,
             "is_error": False, "num_turns": 3, "duration_ms": 60000}
        if cost:
            e.update({"total_cost_usd": 42.0,
                      "usage": {"input_tokens": 10, "output_tokens": 10, "cache_read_input_tokens": 0}})
        e.update(extra)
        return e

    def test_parse_fail_envelope_recorded_without_usd(self):
        # conf-f5a:信封層整包壞 JSON → outcome=parse_fail 且該筆無 --usd
        root, gov, scripts, home, bindir = self._sandbox(envelopes=["這整包根本不是 JSON"])
        r = self._run(root, home, bindir)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        recs = [c for c in self._calls(scripts) if "record" in c]
        hit = [c for c in recs if "pipeline_fail:parse_fail" in c]
        self.assertTrue(hit, recs)
        self.assertNotIn("--usd", hit[0])

    def test_skip_then_empty_backlog_still_records_skip_row(self):
        # s3-f1(blocker):skip 一次→backlog 見底→exit,skip 那筆要有自己的帳(含成本)
        root, gov, scripts, home, bindir = self._sandbox(
            envelopes=[self._env({"skipped": True, "reason": "已被覆蓋", "converged": False,
                                  "topic": "t", "spec_path": ""})])
        r = self._run(root, home, bindir)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        recs = [c for c in self._calls(scripts) if "record" in c and "skipped" in c]
        self.assertEqual(len(recs), 1, self._calls(scripts))     # 有帳且不重複
        self.assertIn("--usd", recs[0])                          # 成本跟著這筆
        self.assertIn("沙箱測試gap", gap_select.load_covered(gov / "covered.jsonl"))

    def test_multi_gap_cost_not_leaked_across_iterations(self):
        # s1-f1:gap A(skip,$42)→gap B(信封壞,無成本)——B 的帳不得夾帶 A 的 42
        root, gov, scripts, home, bindir = self._sandbox(
            report_gaps=[{"weakness": "gapA", "suggestion": "x"},
                         {"weakness": "gapB", "suggestion": "x"}],
            envelopes=[self._env({"skipped": True, "reason": "r", "converged": False,
                                  "topic": "t", "spec_path": ""}),
                       "第二包整個不是 JSON"])
        r = self._run(root, home, bindir)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        recs = [c for c in self._calls(scripts) if "record" in c]
        skip_rows = [c for c in recs if "skipped" in c]
        fail_rows = [c for c in recs if "pipeline_fail:parse_fail" in c]
        self.assertEqual((len(skip_rows), len(fail_rows)), (1, 2 - 1), recs)
        self.assertIn("42.0", " ".join(skip_rows[0]))            # A 的成本在 A 的帳
        self.assertNotIn("42.0", " ".join(fail_rows[0]))         # 不漏到 B

    def test_three_strikes_covered_and_alert_path(self):
        # conf-f3:滿 3 次熔斷→covered+喊人線路真的走到(無 token → no-token)
        root, gov, scripts, home, bindir = self._sandbox(
            anchor_ok=False,
            backlog_rows=[{"weakness": "頑固gap", "suggestion": "x", "value_score": 0.5,
                           "last_seen": "2099-01-01", "source_date": "2099-01-01",
                           "pipeline_failures": 2}],
            report_gaps=[])
        r = self._run(root, home, bindir)
        self.assertIn("轉 covered 留人", r.stdout)
        self.assertIn("no-token", r.stdout)                      # LINE 線路走到了(打樁無 token)
        self.assertIn("頑固gap", gap_select.load_covered(gov / "covered.jsonl"))

    def test_consecutive_fail_days_alert_fires(self):
        # conf-f6:預埋兩個失敗有跑日→收尾判 CONSEC_FAIL→喊人線路走到
        import datetime
        d1 = (datetime.date.today() - datetime.timedelta(days=2)).isoformat()
        d2 = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
        root, gov, scripts, home, bindir = self._sandbox(
            anchor_ok=False,
            preseed_ledger=[
                {"ts": d1 + "T10:00:00+08:00", "loop": "auto-" + d1, "outcome": "pipeline_fail:api_error"},
                {"ts": d2 + "T10:00:00+08:00", "loop": "auto-" + d2, "outcome": "pipeline_fail:truncated"}])
        r = self._run(root, home, bindir)
        self.assertIn("連兩個有跑日", r.stdout)

    def test_lock_blocks_concurrent_run(self):
        """s2-f1:鎖被★真的另一份 autonomous-loop★持有 → 本次直接退出不搶寫。

        ★2026-09-07 改過這條的現場★:原本拿「本測試行程自己的 pid」當持鎖者,
        而那是一支 python。取鎖多了一道身分驗證(pid 會被作業系統回收給無關的行程,
        那時 kill -0 說「活著」,這支就永遠讓行、自主迴圈永久停擺而且沒有訊息)之後,
        這條當場翻紅——★它翻得對★:舊寫法把那個 bug 當成正確行為釘住了。
        ★同一個錯的替身在 daily-governance 那批也出現過一次,兩邊都用 python 冒充 shell 腳本。★
        """
        import subprocess as _sp
        root, gov, scripts, home, bindir = self._sandbox()
        holder = gov / "fake-autonomous-loop.sh"
        holder.write_text("#!/bin/bash\nsleep 60\n", encoding="utf-8")
        os.chmod(holder, 0o755)
        proc = _sp.Popen(["bash", str(holder)], stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
        try:
            lock = gov / ".autonomous-loop.lock"; lock.mkdir()
            (lock / "pid").write_text(str(proc.pid))
            # ★身分要真的對得上★:不寫 start 的話它會走「驗不出→鎖齡兜底」那條,
            # 一樣讓行、一樣綠,但驗到的就不是「認得出活著的持鎖者」這件事了(假綠)。
            (lock / "start").write_text(_lock_identity(proc.pid))
            r = self._run(root, home, bindir)
            self.assertEqual(r.returncode, 0)
            self.assertIn("正在跑", r.stdout)
            self.assertEqual(self._calls(scripts), [])           # 什麼都沒做
        finally:
            proc.kill(); proc.wait(timeout=10)

    def test_lock_not_yielded_to_recycled_pid(self):
        """★pid 被作業系統回收給無關的活行程 → 要接管,不能永遠讓行★(2026-09-07)。

        只用 kill -0 判不出來:它只回答「這個 pid 現在有沒有行程」,不回答「是不是原本那支」。
        這台機器開機 59 天沒重開過,pid 空間有限,長時間 churn 下重用是實際會發生的事。
        一旦踩到,自主迴圈會永久停擺——★而且完全沒有訊息★。
        """
        import subprocess as _sp
        root, gov, scripts, home, bindir = self._sandbox(anchor_ok=False)
        unrel = _sp.Popen([sys.executable, "-c", "import time;time.sleep(60)"],
                          stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
        try:
            lock = gov / ".autonomous-loop.lock"; lock.mkdir()
            (lock / "pid").write_text(str(unrel.pid))
            (lock / "start").write_text(_other_identity(unrel.pid))   # 鎖記的不是這個行程
            os.utime(lock, (0, time.time() - 30))                     # 鎖很年輕:兜底救不了,只能靠身分
            r = self._run(root, home, bindir)
            self.assertIn("接管", r.stdout)
        finally:
            unrel.kill(); unrel.wait(timeout=10)

    def test_lock_broken_pid_file_is_not_a_takeover_ticket(self):
        """★pid 檔內容不是數字(寫到一半被砍)→ 年輕的鎖要讓行,不能搶★(2026-09-07)。

        舊邏輯:`[ -n "$OLDPID" ] && kill -0` 對垃圾字串必然為假,`[ -z "$OLDPID" ]` 也為假
        ——★兩個分支都跳過,直接掉到「接管」★,連 0 秒齡的新鎖都搶。
        空字串 pid 反而有 60 分鐘保護,內容壞掉的 pid 卻完全沒有。
        """
        root, gov, scripts, home, bindir = self._sandbox()
        lock = gov / ".autonomous-loop.lock"; lock.mkdir()
        (lock / "pid").write_text("garbage-not-a-pid")
        r = self._run(root, home, bindir)
        self.assertEqual(r.returncode, 0)
        self.assertIn("讓行", r.stdout)
        self.assertNotIn("接管", r.stdout)
        self.assertEqual(self._calls(scripts), [])

    def test_lock_takeover_is_atomic(self):
        """★接管殘鎖不准讓兩份同時跑起來★(2026-09-07 實測重現)。

        舊做法是「rm 掉舊鎖再 mkdir」,擋不住這個排列:
          A 刪 → A 建(成功)→ B 刪(把 A 剛建好的砍掉)→ B 建(成功)
        兩邊的 mkdir 都回 0,兩邊都以為自己拿到鎖,於是同時寫 backlog/archive——
        而那正是這把鎖存在的理由。
        ★set -e 幫不上忙★:兩個 mkdir 都成功,沒有非零可攔;實測舊邏輯
        30 輪 × 8 行程有 1 輪多人同時拿到。

        這裡只測取鎖那一段(整支跑八份太慢):把它抽出來當獨立腳本,對同一把殘鎖並行搶。
        """
        import subprocess as _sp
        d = Path(tempfile.mkdtemp())
        try:
            # ★探針必須「持鎖一段時間」才量得到雙開★(2026-09-07 踩到:
            # 第一版拿到鎖就馬上結束,而收尾 trap 會把鎖放掉——後來的行程再拿到那把鎖
            # 是★合法的接續★不是雙開。診斷輸出裡那支「沒有接管那行、直接 GOT」的
            # 就是這樣來的。真腳本持鎖好幾分鐘,所以現場要模擬那個。
            # ★這是同一天第十次「現場沒搭起來」★,而且差一點讓我去修一個不存在的 bug。
            # 名字也要含 autonomous-loop:身分驗證找的就是這個字。
            # ★判的是「持鎖的時間有沒有重疊」,不是「幾份印了 GOT」★(2026-12-18):
            # 舊判法數幾份印了 GOT,前一份放鎖後晚到的那份合法拿到鎖也算進去,CI 忙的時候偶發紅
            # (2026-12-14 那次兩份 GOT 都沒走接管,是直接建鎖拿到的)。現在探針在拿到鎖與要放鎖時各印一個時刻,
            # 排成時間線看有沒有兩份同時在裡面;持鎖 0.5 秒就夠分辨,跟機器快慢無關。
            # 期間把 CPU 佔滿:機器閒的時候八份步調太整齊,壞掉的接管也很少真的撞上(同一天本機量:
            # 接管改回先刪再建,不佔 40 輪抓到 0 輪、佔 20 支 12 輪)。
            probe = _write_probe(d, hold="0.5", stamp=True)
            lock = d / ".autonomous-loop.lock"
            doubled = handover = none_got = 0
            _diag = []
            rounds = 20
            try:
                _hog_n = int(os.environ.get("LUMOS_T_LOCK_HOGS", ""))
            except ValueError:
                _hog_n = min(24, 2 * (os.cpu_count() or 2))
            hogs = [_sp.Popen([sys.executable, "-c", "while True: pass"], stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
                    for _ in range(max(0, _hog_n))]
            try:
                for _ in range(rounds):
                    if lock.exists():
                        import shutil as _sh
                        _sh.rmtree(lock, ignore_errors=True)
                    lock.mkdir()
                    (lock / "pid").write_text("999999")              # 確定死透
                    os.utime(lock, (0, time.time() - 7200))          # 鎖齡 2 小時
                    procs = [_sp.Popen(["bash", str(probe), str(d)],
                                       stdout=_sp.PIPE, stderr=_sp.PIPE, text=True) for _ in range(8)]
                    outs = [pr.communicate(timeout=120) for pr in procs]
                    n_got, n_overlap, iv = _probe_hold_overlaps([o for o, _e in outs])
                    none_got += 1 if n_got == 0 else 0
                    if n_overlap:
                        doubled += 1
                        _diag.append((iv, [(o.strip(), e.strip()[-200:]) for o, e in outs if o.strip() or e.strip()]))
                    elif n_got > 1:
                        handover += 1
            finally:
                for h in hogs:
                    h.kill()
                    h.wait(timeout=10)
            self.assertEqual(none_got, 0, f"★前置★ {none_got}/{rounds} 輪沒有任何一份拿到鎖:量法沒在量")
            self.assertEqual(doubled, 0,
                             f"★八個行程搶同一把殘鎖,{doubled}/{rounds} 輪兩份同時持鎖★\n"
                             + "\n".join(str(x) for x in _diag[:2]))
            if handover:
                print(f"  · 這次有 {handover}/{rounds} 輪是先後接手(前一份放鎖後另一份才拿到,不算雙開)")
            # 量法自己的對照:同時與先後要分得出來
            self.assertEqual(_probe_hold_overlaps(["GOT 1 1.0\nREL 1 1.5", "GOT 2 1.1\nREL 2 1.6"])[:2], (2, 1))
            self.assertEqual(_probe_hold_overlaps(["GOT 1 1.0\nREL 1 1.5", "GOT 2 1.6\nREL 2 2.1"])[:2], (2, 0))
            self.assertEqual(_probe_hold_overlaps(["GOT 1 1.0\nREL 1 3.0", "GOT 2 1.1\nREL 2 1.2", "GOT 3 2.0\nREL 3 2.5"])[:2], (3, 2))
            self.assertEqual(_probe_hold_overlaps(["GOT 1 1.0", "GOT 2 9.0\nREL 2 9.5", "沒拿到"])[:2], (2, 1))

            probe = _write_probe(d)      # 以下幾段照舊用不印時刻、持鎖 2 秒的探針
            # ★後來者不准搶走已經有人正常持著的鎖★
            shutil_ = __import__("shutil")
            shutil_.rmtree(lock, ignore_errors=True)
            lock.mkdir()
            (lock / "pid").write_text("999999")
            os.utime(lock, (0, time.time() - 7200))
            holder = _sp.Popen(["bash", str(probe), str(d)],
                               stdout=_sp.PIPE, stderr=_sp.PIPE, text=True)
            time.sleep(0.8)
            held_pid = (lock / "pid").read_text().strip()
            self.assertNotEqual(held_pid, "999999", "★前置★ 現場成立:接管真的發生了、pid 換人了")
            late = _sp.run(["bash", str(probe), str(d)], capture_output=True, text=True, timeout=120)
            self.assertNotIn("GOT", late.stdout,
                             f"★鎖已經有人正常持著,後來者不准拿到★\n{late.stdout}\n{late.stderr}")
            self.assertEqual((lock / "pid").read_text().strip(), held_pid,
                             "★而且不准把別人的 pid 蓋掉★")
            holder.kill(); holder.wait(timeout=10)
            # ★上面那句「這一步沒有守衛」我寫錯了★(2026-09-07 code-batch19 外家席 f6 指出)。
            # 進接管區之後「再確認一次鎖是不是原來那一把」是可以從外部穩定構造的:
            # 在它印出「發現殘鎖」之後把它 SIGSTOP、替它把鎖換成別人的新鎖、再放行就行。
            # 守衛在 test_takeover_rechecks_pid_before_stealing。
        finally:
            import shutil as _sh
            _sh.rmtree(d, ignore_errors=True)

    def test_lock_identity_ignores_clock_step(self):
        """★機器校時不准讓活著的持鎖者被認成死人★(2026-12-22 每日治理那支在主線 CI 實測兩份同時持鎖,這支同源)。

        Linux 的 ps lstart 是拿核心的開機時刻換算的,開機時刻會跟著牆上時鐘校正移動,
        同一個活著的行程問兩次可能差一秒——差一秒在取鎖段等於「確定不是同一個行程」,鎖當場被搬走。
        這裡讓持鎖者真的拿著鎖,再叫第二份用一支「lstart 回不同值」的假 ps 來搶,第二份必須讓行。
        macOS 的 lstart 不受校時影響、假 ps 模擬不出真實情況,只在有 /proc 的系統上跑。
        """
        import subprocess as _sp
        import shutil as _sh
        if not Path("/proc/self/stat").exists():
            self.skipTest("這台沒有 /proc(macOS 的 lstart 不受校時影響)")
        d = Path(tempfile.mkdtemp())
        try:
            probe = _write_probe(d, hold="4")
            lock = d / ".autonomous-loop.lock"
            holder = _sp.Popen(["bash", str(probe), str(d)], stdout=_sp.PIPE, stderr=_sp.PIPE, text=True)
            try:
                deadline = time.time() + 30
                while time.time() < deadline and not (lock / "pid").exists():
                    time.sleep(0.05)
                self.assertTrue((lock / "pid").exists(), "★前置★ 持鎖者真的拿到鎖了")
                env = dict(os.environ, PATH="%s:%s" % (_fake_skewed_ps(d), os.environ.get("PATH", "")))
                late = _sp.run(["bash", str(probe), str(d)], capture_output=True, text=True, timeout=120, env=env)
                self.assertNotIn("GOT", late.stdout,
                                 f"★持鎖者活著、只是 ps 問到的啟動時刻差了一點 → 後到的不准拿到鎖★\n{late.stdout}\n{late.stderr}")
                self.assertIn("正在跑", late.stdout + late.stderr,
                              "要認得出是同一個行程(不是掉到鎖齡兜底才碰巧讓行)")
                # ★升級前寫的鎖(ps 格式)遇上活著的持鎖者:認不出來 → 鎖齡兜底讓行,不准當成死了接管★
                (lock / "start").write_text(
                    _sp.run(["ps", "-p", (lock / "pid").read_text().strip(), "-o", "lstart="],
                            capture_output=True, text=True).stdout.strip())
                old_fmt = _sp.run(["bash", str(probe), str(d)], capture_output=True, text=True, timeout=120)
                self.assertNotIn("GOT", old_fmt.stdout, f"{old_fmt.stdout}\n{old_fmt.stderr}")
                self.assertIn("身分驗不出", old_fmt.stdout + old_fmt.stderr,
                              "舊格式要走「認不出來」那條,不是「確定不是」")
            finally:
                holder.kill(); holder.communicate(timeout=10)
        finally:
            _sh.rmtree(d, ignore_errors=True)

    def test_write_pid_failure_is_not_a_lock(self):
        """★寫 pid 失敗不准回報「拿到鎖了」★(2026-09-07 code-batch19 外家席 f1,它自己跑過 mutant)。

        原本兩處都寫成「建目錄成功 → 寫 pid → return 0」,寫 pid 的結果沒人看。
        我當時以為 `set -e` 會接住,★那是錯的★:這支函式被寫成 `take_lock || {...}` 的
        左手邊,而 bash 在那個位置會把整個函式體的 errexit 關掉。實跑驗過:
        把寫 pid 換成必定失敗,函式照樣回 0、腳本照樣活著往下跑。
        (孿生的 daily-governance.sh 更直接——它檔頭第 12 行明寫「不用 -e」。)

        後果不是少跑一次,是雙開:我們在動 backlog,鎖裡卻沒有 pid;
        別人讀不到 pid 就走「鎖齡兜底」,60 分鐘後把這把沒 pid 的鎖接管走。

        ★這支把外家席那個 mutant 變成常設守衛★:覆寫寫 pid 讓它必定失敗,
        驗兩個現場都不准回報成功,而且不准留下一把沒有 pid 的鎖在地上。
        """
        import subprocess as _sp, shutil as _sh
        d = Path(tempfile.mkdtemp())
        try:
            probe = _write_probe(d, extra="lock_write_pid(){ false; }\n")
            lock = d / ".autonomous-loop.lock"

            for name, prep, want in (
                ("全新取鎖", lambda: None, "鎖建起來了但 pid 寫不進去"),
                ("接管殘鎖", lambda: (lock.mkdir(), (lock / "pid").write_text("999999"),
                                     os.utime(lock, (0, time.time() - 7200))), "接管後 pid 寫不進去"),
            ):
                _sh.rmtree(lock, ignore_errors=True)
                prep()
                r = _sp.run(["bash", str(probe), str(d)], capture_output=True, text=True, timeout=60)
                self.assertNotIn("GOT", r.stdout, f"★{name}:寫 pid 失敗卻回報拿到鎖★\n{r.stdout}\n{r.stderr}")
                self.assertEqual(r.returncode, 3, f"★{name}:要回非零,不能偽裝成正常讓行★\n{r.stderr}")
                self.assertIn(want, r.stderr, f"★{name}:要講清楚是哪一步壞了★\n{r.stderr}")
                self.assertFalse(lock.exists(),
                                 f"★{name}:不准留下沒有 pid 的鎖★——那正是 60 分鐘後被別人接管走的東西")
        finally:
            _sh.rmtree(d, ignore_errors=True)

    def test_takeover_rechecks_pid_before_stealing(self):
        """★接管者進門後要再確認一次殘鎖還是它看到的那一把★(外家席 f6)。

        守的窗口:B 讀到舊 pid、判定該接管,卡在接管權外面;A 在這期間完成接管、
        建好自己的新鎖、放掉接管權;B 這才進去。沒有這一句,B 會把 A 那把★全新的、
        正在用的★鎖搬走,兩邊同時跑。

        ★我原本寫「這個順序沒辦法從外部穩定構造,所以它只是防禦深度」——那句話是錯的。★
        作法是外家席給的:在 B 印出「發現殘鎖」之後把 B 停住(SIGSTOP),
        替它把鎖換成 A 的新鎖,再放行。停住的位置有把握,是因為現場預埋了一把
        「超過 60 秒的殘留接管權」,B 得先跑一次 python 算它的年齡——那幾十毫秒就是窗口。

        ★怎麼確定是我搶進去了、不是它自己跑過頭★:接管權目錄的 inode。
        B 破接管權的方式是「搬走再建一個新的」,inode 會變;停住的當下 inode 還是原來那顆,
        就證明它還沒走到重讀 pid 那一步。沒搶到就重來,八次都沒搶到就讓這支測試紅——
        ★不准靜默當成通過★。
        """
        import subprocess as _sp, shutil as _sh, signal
        d = Path(tempfile.mkdtemp())
        holder = None
        try:
            probe = _write_probe(d, hold="8")
            lock = d / ".autonomous-loop.lock"
            steal = d / ".autonomous-loop.lock.steal"
            won = False
            for _attempt in range(8):
                _sh.rmtree(lock, ignore_errors=True); _sh.rmtree(steal, ignore_errors=True)
                for junk in d.glob(".autonomous-loop.lock.*"):
                    _sh.rmtree(junk, ignore_errors=True)
                lock.mkdir(); (lock / "pid").write_text("999999")      # 死透的殘鎖
                os.utime(lock, (0, time.time() - 7200))
                steal.mkdir(); os.utime(steal, (0, time.time() - 120))  # 殘留的接管權(>60s)
                ino0 = os.stat(steal).st_ino

                out = d / "b.out"
                with open(out, "w") as fh:
                    b = _sp.Popen(["bash", str(probe), str(d)], stdout=fh, stderr=_sp.STDOUT, text=True)
                stopped = False
                for _ in range(4000):
                    if "發現殘鎖" in out.read_text(encoding="utf-8", errors="replace"):
                        os.kill(b.pid, signal.SIGSTOP); stopped = True; break
                    if b.poll() is not None:
                        break
                    time.sleep(0.0005)
                if not stopped:
                    b.kill(); b.wait(timeout=10); continue
                # 它還沒破接管權 → 還沒走到重讀 pid 那一步 → 這一輪我搶進去了
                still = steal.exists() and os.stat(steal).st_ino == ino0
                if not still:
                    os.kill(b.pid, signal.SIGCONT); b.kill(); b.wait(timeout=10); continue

                # A 完成接管:把殘鎖換成 A 自己那把活的
                holder = _sp.Popen([sys.executable, "-c", "import time;time.sleep(30)"],
                                   stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
                _sh.rmtree(lock, ignore_errors=True)
                lock.mkdir(); (lock / "pid").write_text(str(holder.pid))
                os.kill(b.pid, signal.SIGCONT)
                b.wait(timeout=60)
                text = out.read_text(encoding="utf-8", errors="replace")

                self.assertIn("進來後發現鎖已經換人", text,
                              "★鎖在它進門前換人了,它必須放棄接管★\n" + text)
                self.assertNotIn("GOT", text, "★它把別人正在用的新鎖搶走了★\n" + text)
                self.assertEqual((lock / "pid").read_text().strip(), str(holder.pid),
                                 "★A 那把鎖要原封不動★")
                won = True
                break
            self.assertTrue(won, "★八次都沒能在正確的位置把它停住★——現場沒搭起來,"
                                 "這支測試什麼都沒驗到,不准當成通過")
        finally:
            if holder is not None:
                holder.kill(); holder.wait(timeout=10)
            _sh.rmtree(d, ignore_errors=True)

    def test_stale_steal_does_not_block_and_only_one_takes_over(self):
        """★殘留的「接管權」不准把接管永遠卡死,而且解開之後只准一個人接管成功★。

        接管權小鎖自己也會殘留(接管中途被砍),所以超過 60 秒就允許破掉重來。
        兩件事各自要成立:破得掉(不然自主迴圈永遠跑不起來),破掉之後仍然只有一個人拿到鎖。

        ★這支原本寫成「數同一輪有幾個行程走進接管區」,那是錯的,CI 上翻紅才發現★
        (2026-09-07,本機碰巧綠、Linux 紅):
        「進來後發現鎖已經換人」代表它是在**別人做完之後**才進去的——那是合法的接續,不是同時。
        用那幾句話當「同時進去」的證據,量到的是時序巧合不是互斥性。
        ★這是同一批裡第 20 次「測試存在但沒在驗它宣稱要驗的」。★

        **誠實記**:破接管權那一下改用 mv(原本是 rm 掉再 mkdir)**沒有行為層的守衛**。
        通才席跑 15 輪 × 8 行程量到 0/15,並且講出原因:真正的互斥在下一層——
        `mv "$LOCKDIR"` 同一個來源只有一個人搬得走,所以就算兩個人都以為自己拿到接管權,
        也只有一個接管得成。★我當時讀到那段、還是寫了一支「量得到」的測試,而它量錯了。★
        那一改留著的理由是「同一個形態不要留第二份」,守衛是結構層的:
        `t_daily_wrapper_lock_matches_source` 釘住兩支腳本都必須用 mv 破接管權,改回去會翻紅。
        """
        import subprocess as _sp, shutil as _sh
        d = Path(tempfile.mkdtemp())
        try:
            probe = _write_probe(d, hold="1")
            lock = d / ".autonomous-loop.lock"
            steal = d / ".autonomous-loop.lock.steal"
            for _ in range(6):
                for junk in list(d.glob(".autonomous-loop.lock*")):
                    _sh.rmtree(junk, ignore_errors=True)
                lock.mkdir(); (lock / "pid").write_text("999999")
                os.utime(lock, (0, time.time() - 7200))
                steal.mkdir(); os.utime(steal, (0, time.time() - 120))   # 殘留的接管權(>60s)
                procs = [_sp.Popen(["bash", str(probe), str(d)],
                                   stdout=_sp.PIPE, stderr=_sp.STDOUT, text=True) for _ in range(6)]
                outs = [pr.communicate(timeout=120)[0] for pr in procs]
                got = [o for o in outs if "GOT" in o]
                self.assertEqual(len(got), 1,
                                 "★殘留的接管權要破得掉、而且只准一個人接管成功★"
                                 f"(這一輪 {len(got)} 個)\n" + "\n".join(o.strip()[-160:] for o in outs))
        finally:
            _sh.rmtree(d, ignore_errors=True)

    def test_lock_released_when_killed_by_signal(self):
        """★被 TERM 砍掉時鎖要清掉,不能等 60 分鐘自癒★(外家席 f3 + 架構對齊席 F1)。

        原本的寫法是「先裝一個看旗標的臨時 trap,拿到鎖之後才把旗標扳成 1」。
        取鎖成功到扳旗標之間如果收到訊號,旗標還是 0,收尾就什麼都不做。
        ★bash 收到 SIGTERM 會不會跑 EXIT trap,我實測過:會。★ 所以那個窗口是真的漏。
        現在改成跟 daily-governance.sh 一樣:單一 trap 無條件裝在取鎖之前,
        由收尾器自己驗鎖裡的 pid 是不是自己(沒拿到鎖時呼叫它是空操作)。
        """
        import subprocess as _sp, shutil as _sh, signal
        d = Path(tempfile.mkdtemp())
        try:
            probe = _write_probe(d, hold="30")
            lock = d / ".autonomous-loop.lock"
            b = _sp.Popen(["bash", str(probe), str(d)], stdout=_sp.PIPE, stderr=_sp.STDOUT, text=True)
            got = False
            for _ in range(200):
                if lock.exists() and (lock / "pid").exists():
                    got = True; break
                time.sleep(0.02)
            self.assertTrue(got, "★前置★ 它得先真的拿到鎖")
            b.send_signal(signal.SIGTERM)
            b.wait(timeout=30)
            self.assertFalse(lock.exists(), "★被訊號砍掉之後鎖還在★——下一次要卡到 60 分鐘後才跑得動")
        finally:
            _sh.rmtree(d, ignore_errors=True)

    def test_release_leaves_someone_elses_lock_alone(self):
        """★收尾只清自己那把鎖★(外家席 f5 的行為半)。

        這支跑到一半可能被別人★合法接管★走(殘鎖判定成立時真的會發生),
        那時候鎖裡的 pid 已經是別人的,收尾若無條件 rm,刪的是別人正在用的鎖。

        ★誠實記一個沒有守衛的地方★:折入的另外半條是「先把鎖搬到旁邊、
        再看一次裡面的 pid 是不是自己」,它守的是「讀完 pid 到刪掉目錄之間鎖換人」
        那個更窄的窗口。那個窗口我★沒查出★可以從外部構造的方法——收尾器在讀 pid 到
        搬走之間沒有任何可以停住它的位置(上面 f6 那支能停,是因為中間隔了一次 python 呼叫)。
        所以那半是防禦深度,這支只釘得住 pid 比對這一半。
        REVISIT:2026-12-07 若收尾器中途多出任何一次外部呼叫,回來把那半也釘上。
        """
        import subprocess as _sp, shutil as _sh
        d = Path(tempfile.mkdtemp())
        try:
            probe = _write_probe(d, hold="3")
            lock = d / ".autonomous-loop.lock"
            b = _sp.Popen(["bash", str(probe), str(d)], stdout=_sp.PIPE, stderr=_sp.STDOUT, text=True)
            for _ in range(200):
                if lock.exists() and (lock / "pid").exists():
                    break
                time.sleep(0.02)
            self.assertTrue((lock / "pid").read_text().strip().isdigit(),
                            "★前置★ 它得先真的拿到鎖、pid 寫進去了")
            (lock / "pid").write_text("424242")                        # 模擬「被別人合法接管走了」
            b.wait(timeout=60)
            self.assertTrue(lock.exists(), "★鎖裡的 pid 不是自己,收尾不准動它★")
            self.assertEqual((lock / "pid").read_text().strip(), "424242", "★也不准把內容改掉★")
        finally:
            _sh.rmtree(d, ignore_errors=True)

    def test_single_trap_installed_before_take_lock(self):
        """★整支只准有一個 EXIT trap,而且要無條件裝在取鎖之前★(架構對齊席 F1)。

        daily-governance.sh 對同一個問題的既有做法就是這樣(它註解⑤寫明)。
        這批原本引入了第二種做法——臨時 trap + 全域旗標 + 中途換 trap——
        那是這個 repo 原本沒有的機制,而且旗標本身還多開了一個收不到訊號的窗口。
        行為那半由 test_lock_released_when_killed_by_signal 守;這支守結構,
        免得下一個人又把旗標加回來(旗標加回來時行為測試不一定會紅,窗口太窄)。
        """
        src = (Path(__file__).resolve().parent.parent / "governance" / "autonomous-loop.sh").read_text(encoding="utf-8")
        traps = [ln for ln in src.splitlines() if ln.strip().startswith("trap ")]
        self.assertEqual(len(traps), 1, "★只准一個 trap★:" + str(traps))
        self.assertEqual(traps[0].strip(), "trap finalize EXIT",
                         "★trap 要無條件裝,不准掛條件或旗標★:" + traps[0])
        call = 'take_lock || { _lk=$?; [ "$_lk" -eq 2 ] && exit 3; exit 0; }'
        self.assertEqual(src.count(call), 1, "★取鎖只准呼叫一次★")
        self.assertLess(src.index("trap finalize EXIT"), src.index(call),
                        "★trap 要裝在取鎖之前★:中間任何一步失敗,鎖都會留到 60 分鐘後才自癒")
        self.assertLess(src.index("finalize(){"), src.index("trap finalize EXIT"),
                        "★收尾器要先定義好★")
        self.assertNotIn("LOCK_HELD", src, "★不准再用旗標擋收尾★——那個旗標有個收不到訊號的窗口")

    def _named_sleeper(self, d, name, secs=60):
        """開一個「指令列裡帶指定檔名」的活行程,用來冒充持鎖者。"""
        import subprocess as _sp
        sub = Path(d) / "holder"; sub.mkdir(exist_ok=True)
        f = sub / name
        f.write_text("#!/usr/bin/env bash\nsleep %d\n" % secs, encoding="utf-8")
        os.chmod(f, 0o755)
        return _sp.Popen(["bash", str(f)], stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)

    def test_recycled_pid_is_detected_by_start_time(self):
        """★pid 被回收給別人時,用「啟動時刻對不上」認出來★(2026-09-07 code-batch19)。

        只用 kill -0 判不出來:它只回答「這個 pid 現在有沒有行程」,不回答「是不是原本那個」。
        這台機器開機快兩個月沒重開,pid 空間有限,長時間 churn 下重用是實際會發生的事。
        一旦踩到,自主迴圈會永久停擺——★而且完全沒有訊息★。

        ★也不能改用「指令列長得像不像我們」認★:那個做法被 r1 通才席實跑打穿了
        (見 test_live_holder_started_under_another_name_is_not_robbed)。
        現在用的是硬身分——取鎖時把自己的啟動時刻寫進鎖裡,之後拿 pid 去問系統要同一個值。
        這裡的現場就是「pid 還活著,但鎖裡記的啟動時刻是別人的」。
        """
        import subprocess as _sp, shutil as _sh
        d = Path(tempfile.mkdtemp()); imp = None
        try:
            probe = _write_probe(d, hold="1")
            imp = self._named_sleeper(d, probe.name)
            lock = d / ".autonomous-loop.lock"; lock.mkdir()
            (lock / "pid").write_text(str(imp.pid))
            (lock / "start").write_text(_other_identity(imp.pid))   # 記的不是這個行程(格式對、值不對)
            os.utime(lock, (0, time.time() - 30))                     # 鎖很年輕,兜底救不了它
            r = _sp.run(["bash", str(probe), str(d)], capture_output=True, text=True, timeout=60)
            self.assertIn("接管", r.stdout,
                          "★pid 還在但啟動時刻對不上 = pid 被回收了,要接管不能讓行★\n"
                          + r.stdout + r.stderr)
            self.assertIn("GOT", r.stdout, "★接管完要真的跑起來★")
        finally:
            if imp is not None:
                imp.kill(); imp.wait(timeout=10)
            _sh.rmtree(d, ignore_errors=True)

    def test_live_holder_started_under_another_name_is_not_robbed(self):
        """★持鎖者換個名字啟動,仍然不准被搶鎖★(2026-09-07 code-batch19 通才席 blocker)。

        原本的身分驗證是拿 `ps` 的指令列比對腳本名字。通才席實跑打穿了它:
        持鎖者只要透過符號連結(或包一層 wrapper、未來重構成 bin/run-with-lock.sh)啟動,
        指令列裡就沒有那個名字 → 活著的持鎖者被判成死的 → 鎖當場被搬走。
        ★它量到兩個行程同時印出「我拿到鎖了」並且同時還活著★,
        而「不准兩份同時動 backlog」正是這把鎖唯一的存在理由。

        改成硬身分(pid + 記在鎖裡的啟動時刻)之後,名字完全不參與判斷。
        這支就照它的重現方式做:持鎖者走符號連結啟動,後來者走真名。
        """
        import subprocess as _sp, shutil as _sh
        d = Path(tempfile.mkdtemp())
        holder = None
        try:
            probe = _write_probe(d, hold="6")
            link = d / "renamed-run.sh"
            os.symlink(probe, link)
            lock = d / ".autonomous-loop.lock"
            holder = _sp.Popen(["bash", str(link), str(d)], stdout=_sp.PIPE, stderr=_sp.STDOUT, text=True)
            got = False
            for _ in range(300):
                if (lock / "pid").exists():
                    got = True; break
                time.sleep(0.02)
            self.assertTrue(got, "★前置★ 走符號連結的那個要先真的拿到鎖")
            held = (lock / "pid").read_text().strip()
            cmdline = _sp.run(["ps", "-p", held, "-o", "command="],
                              capture_output=True, text=True).stdout
            self.assertNotIn("autonomous-loop", cmdline,
                             "★前置★ 現場要成立:持鎖者的指令列裡不能有腳本名字\n" + cmdline)
            late = _sp.run(["bash", str(probe), str(d)], capture_output=True, text=True, timeout=60)
            self.assertNotIn("GOT", late.stdout,
                             "★活著的持鎖者被搶了鎖★——兩份會同時動 backlog\n"
                             + late.stdout + late.stderr)
            self.assertIn("正在跑", late.stdout, late.stdout + late.stderr)
            self.assertEqual((lock / "pid").read_text().strip(), held, "★也不准把別人的 pid 蓋掉★")
        finally:
            if holder is not None:
                holder.kill(); holder.wait(timeout=10)
            _sh.rmtree(d, ignore_errors=True)

    def test_old_format_lock_without_start_falls_back_to_lock_age(self):
        """★身分驗不出來時走鎖齡兜底,不是無條件讓行★(2026-09-07 code-batch19)。

        現場是升級當下真的會發生的:舊版本留下的鎖只有 pid、沒有啟動時刻。
        舊寫法碰到「問不出來」是直接讓行,而讓行那條路上★沒有任何兜底★——
        那就回到註解②講的永久停擺。現在改成掉進鎖齡那條:年輕的讓行、過老的接管。
        """
        import subprocess as _sp, shutil as _sh
        d = Path(tempfile.mkdtemp()); alive = None
        try:
            probe = _write_probe(d, hold="1")
            alive = self._named_sleeper(d, probe.name)
            lock = d / ".autonomous-loop.lock"
            for age, want_in, want_out in ((30, "讓行", "接管"), (7200, "接管", "讓行")):
                _sh.rmtree(lock, ignore_errors=True)
                lock.mkdir(); (lock / "pid").write_text(str(alive.pid))   # 舊格式:沒有 start
                os.utime(lock, (0, time.time() - age))
                r = _sp.run(["bash", str(probe), str(d)], capture_output=True, text=True, timeout=60)
                self.assertIn(want_in, r.stdout, f"★鎖齡 {age}s 應該{want_in}★\n{r.stdout}{r.stderr}")
                self.assertNotIn(want_out, r.stdout, f"★鎖齡 {age}s 不該{want_out}★\n{r.stdout}")
        finally:
            if alive is not None:
                alive.kill(); alive.wait(timeout=10)
            _sh.rmtree(d, ignore_errors=True)

    def test_stale_lock_taken_over(self):
        # s2-f1:持鎖行程已死→接管照跑
        root, gov, scripts, home, bindir = self._sandbox(anchor_ok=False)
        lock = gov / ".autonomous-loop.lock"; lock.mkdir()
        (lock / "pid").write_text("99999999")
        r = self._run(root, home, bindir)
        self.assertIn("接管", r.stdout)
        self.assertEqual(r.returncode, 1)                        # 照常跑到 anchor 失敗

    def test_inflight_marker_recovered_on_next_run(self):
        # s2-f3:上次被 SIGKILL 砍在半路的 gap,下次開場放回
        root, gov, scripts, home, bindir = self._sandbox(
            anchor_ok=False, report_gaps=[],
            inflight={"weakness": "被硬砍的gap", "suggestion": "x", "value_score": 0.42,
                      "last_seen": "2026-08-20", "source_date": "2026-08-20"})
        r = self._run(root, home, bindir)
        self.assertIn("被硬砍", r.stdout)
        rows = backlog.load_backlog(gov / "backlog.jsonl")
        mine = [x for x in rows if x["weakness"] == "被硬砍的gap"]
        self.assertEqual(len(mine), 1, rows)
        self.assertAlmostEqual(mine[0]["value_score"], 0.42 * 0.95, places=4)  # 原分放回,再吃當天正常衰減一次
        self.assertFalse((gov / ".inflight-gap.json").exists())  # 標記消化掉


class TestLoopShellTrapR2Folds(unittest.TestCase):
    """r2 delta 折修釘(d-f1/d-f2/d-f3;紅證=delta 席實跑重現)。"""
    _sandbox = TestLoopShellTrapR1Folds._sandbox
    _run = TestLoopShellTrap._run
    _calls = TestLoopShellTrap._calls
    _env = TestLoopShellTrapR1Folds._env

    @unittest.skipIf(__import__("os").geteuid() == 0, "root 繞過權限位,chmod 444 重現法不成立(r3 觀察)")
    def test_covered_write_fail_gap_requeued_not_lost(self):
        # d-f1:covered 寫失敗→gap 當場放回,不因 continue 蒸發
        import os, stat
        root, gov, scripts, home, bindir = self._sandbox(
            envelopes=[self._env({"skipped": True, "reason": "r", "converged": False,
                                  "topic": "t", "spec_path": ""})])
        (gov / "covered.jsonl").write_text("")
        (gov / "covered.jsonl").chmod(0o444)     # 讀得到、append 必炸(delta 席同款重現法)
        r = self._run(root, home, bindir)
        rows = backlog.load_backlog(gov / "backlog.jsonl")
        mine = [x for x in rows if x["weakness"] == "沙箱測試gap"]
        self.assertEqual(len(mine), 1, r.stdout + r.stderr)      # 放回了,沒蒸發
        self.assertGreaterEqual(mine[0]["pipeline_failures"], 1)  # 同輪可能反覆 skip 疊計數
        self.assertEqual(mine[0]["value_score"], 0.5)             # 分數不動
        self.assertIn("當場放回", r.stdout)

    def test_young_lock_without_pid_yields(self):
        # d-f2:空 pid+年輕鎖=對方剛起步,讓行不接管
        root, gov, scripts, home, bindir = self._sandbox()
        (gov / ".autonomous-loop.lock").mkdir()  # 剛建立、沒 pid
        r = self._run(root, home, bindir)
        self.assertEqual(r.returncode, 0)
        self.assertIn("讓行", r.stdout)
        self.assertEqual(self._calls(scripts), [])

    def test_old_lock_without_pid_taken_over(self):
        # d-f2:空 pid 但鎖齡過老→接管
        import os, time
        root, gov, scripts, home, bindir = self._sandbox(anchor_ok=False)
        lock = gov / ".autonomous-loop.lock"; lock.mkdir()
        old = time.time() - 7200
        os.utime(lock, (old, old))
        r = self._run(root, home, bindir)
        self.assertIn("接管", r.stdout)

    def test_inflight_recovery_failure_keeps_marker(self):
        # d-f3:放回失敗→標記保留,不自我銷毀
        root, gov, scripts, home, bindir = self._sandbox(
            anchor_ok=False, report_gaps=[],
            inflight={"weakness": "救不回的gap", "suggestion": "x", "value_score": 0.4,
                      "last_seen": "2026-08-20", "source_date": "2026-08-20"})
        (gov / "backlog.jsonl").mkdir()          # requeue 寫 backlog 必炸
        r = self._run(root, home, bindir)
        self.assertIn("放回失敗", r.stdout)
        self.assertTrue((gov / ".inflight-gap.json").exists(), "標記=唯一證據,失敗不准刪")



class TestReplayWeekly(unittest.TestCase):
    def test_build_log_lines_counts_and_red(self):
        """第二輪審視六修 d4/架構 r1 A:log 文字在 python 端組——第一行永遠有四個計數,紅燈另起一行點名。"""
        from autonomous_loop import replay_weekly
        out = {"replayed": ["a", "b"], "red": ["a"], "stale": [], "errors": ["x"], "frozen": [], "skipped": [], "unfreezable": []}
        lines = replay_weekly.build_log_lines(out)
        self.assertEqual(lines[0], "跑了 2 包;翻案(紅) 1;過期(制度演進) 0;錯誤 1")
        self.assertTrue(lines[1].startswith("🔴 回放紅燈要人看:a"))
        self.assertEqual(len(replay_weekly.build_log_lines({"replayed": []})), 1)

    """改制回測 [S4] 週跑模組:輪替游標/新凍必跑/預算截斷/紅與過期分流/補漏凍結。"""

    def setUp(self):
        from autonomous_loop import replay_weekly
        self.m = replay_weekly
        # 各支測試把 subprocess.run 換成假的重跑結果;讀帳也走子程序,要用真的那個讀,不然讀到的是假輸出
        real_run, real_merged = subprocess.run, replay_weekly.merged

        def merged(repo, name):
            with mock.patch.object(subprocess, "run", real_run):
                return real_merged(repo, name)
        p = mock.patch.object(replay_weekly, "merged", merged)
        p.start()
        self.addCleanup(p.stop)
        self.repo = Path(tempfile.mkdtemp())
        (self.repo / "docs").mkdir()
        (self.repo / "governance" / "replay").mkdir(parents=True)

    def _verdict(self, lid):
        d = self.repo / "governance" / "replay" / lid
        d.mkdir(parents=True, exist_ok=True)
        (d / "verdict.json").write_text("{}", encoding="utf-8")

    def _cursor(self):
        p = self.repo / "governance" / "replay" / ".rotation-cursor"
        return json.loads(p.read_text(encoding="utf-8"))

    def _run_ok(self, out_lines=""):
        r = mock.Mock(); r.returncode = 0; r.stdout = out_lines; r.stderr = ""
        return r

    def _slow_clock(self, per_call=20.0):
        """每次 time.time() 前進 per_call 秒的假鐘。要測「不升級全量」的路徑時,配 FULL_SWEEP_SECONDS 一起壓
        (2026-09-21 門檻從 60 放寬到 180,原本靠 10 秒×7 包=70>60 的隱含假設就不成立了——別再靠數字巧合)。"""
        state = {"t": 1000.0}
        def fake():
            state["t"] += per_call
            return state["t"]
        return fake

    def test_damaged_ledger_is_an_error_not_zero(self):
        """帳讀不到(不認得的分段格式)→ 記進 errors,不當成零筆;連續失敗判定那條路也丟得出來。判準來源:代碼審 r1 資源席。"""
        from autonomous_loop import run_ledger
        # 不建 git repo:在附加工作樹的推送掛鉤裡(帶著 GIT_DIR)git init 會去改主目錄的設定,把它標成沒有工作目錄
        (self.repo / "docs" / ".ledger").mkdir()
        (self.repo / "docs" / ".ledger" / "FORMAT").write_text("9\n", encoding="utf-8")
        out = self.m.run_weekly(self.repo)
        self.assertTrue(any("帳讀不到" in e for e in out["errors"]), out["errors"])
        with self.assertRaises(RuntimeError):
            run_ledger.merged(self.repo, "canary")
        with mock.patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("x", 1)), self.assertRaises(RuntimeError):
            run_ledger.merged(self.repo, "canary")

    def test_new_always_run_and_rotation_cursor_advances(self):
        """輪替抽樣本身的路徑:明講把升級全量的門檻壓到 1 秒(存量再便宜也不升級),才量得到抽 5 那條規則。"""
        for lid in ("a", "b", "c", "d", "e", "f", "g"):
            self._verdict(lid)
        # 不用 enterContext:那是 3.11 才有,專案宣告支援 3.9,系統內建 3.9 推送會卡在這裡
        with mock.patch.object(self.m, "FULL_SWEEP_SECONDS", 1):
            with mock.patch.object(self.m.subprocess, "run", return_value=self._run_ok("✓")) as sp, \
                 mock.patch.object(self.m.time, "time", side_effect=self._slow_clock(10.0)):
                out = self.m.run_weekly(self.repo)
            # 首週:全部是「新凍結」→ 全跑
            self.assertEqual(sorted(out["replayed"]), list("abcdefg"))
            cur = self._cursor()
            self.assertEqual(sorted(cur["seen"]), list("abcdefg"))
            # 第二週:無新→輪替抽 5(sorted 前 5)
            with mock.patch.object(self.m.subprocess, "run", return_value=self._run_ok("✓")), \
                 mock.patch.object(self.m.time, "time", side_effect=self._slow_clock(10.0)):
                out2 = self.m.run_weekly(self.repo)
            self.assertEqual(sorted(out2["replayed"]), list("abcde"))
            # 第三週:剩 f g → 抽完即輪畢清空 done
            with mock.patch.object(self.m.subprocess, "run", return_value=self._run_ok("✓")), \
                 mock.patch.object(self.m.time, "time", side_effect=self._slow_clock(10.0)):
                out3 = self.m.run_weekly(self.repo)
            self.assertEqual(sorted(out3["replayed"]), list("fg"))
            self.assertEqual(self._cursor()["done"], [])   # 輪完一圈重來——機械兌現

    def test_red_vs_stale_classified(self):
        self._verdict("x"); self._verdict("y")
        def fake(cmd, **kw):
            r = mock.Mock(); r.stderr = ""
            lid = cmd[cmd.index("replay") + 1]   # 精準比 loop id(子字串會被 tmp 路徑誤傷)
            if lid == "x":
                r.returncode = 1; r.stdout = "⛔ 邏輯漂移:判定不同"
            else:
                r.returncode = 0; r.stdout = "golden 過期(制度已演進)"
            return r
        with mock.patch.object(self.m.subprocess, "run", side_effect=fake):
            out = self.m.run_weekly(self.repo)
        self.assertEqual(out["red"], ["x"])
        self.assertEqual(out["stale"], ["y"])
        msg = self.m.build_msg(out)
        self.assertIn("🔴", msg); self.assertIn("重凍", msg)

    def test_budget_truncation_lists_skipped(self):
        for lid in ("a", "b", "c"):
            self._verdict(lid)
        t = {"n": 0}
        real_time = self.m.time.time
        def fake_time():
            t["n"] += 1
            return real_time() + (0 if t["n"] < 4 else 10_000)   # 第一包跑完後預算歸零
        with mock.patch.object(self.m.time, "time", side_effect=fake_time), \
             mock.patch.object(self.m.subprocess, "run", return_value=self._run_ok("✓")):
            out = self.m.run_weekly(self.repo)
        self.assertTrue(out["skipped"], "超預算要列 skipped 不能靜默")
        msg_out = dict(out); msg_out["red"] = ["z"]   # 讓 build_msg 非 None
        self.assertIn("略過", self.m.build_msg(msg_out))

    def test_freeze_catchup_only_with_specpath(self):
        gov = self.repo / "docs" / ".governance-log.jsonl"
        # cb3 finder-f1 教訓:fixture 必須用 _loop_gov_mark 真實寫出的 schema(kind+nodes),
        # 不准自己捏——上一版捏了 phase/loop,模組讀錯欄位測試照綠。開頭塞一行合法 JSON 非物件
        # (null)釘 s4-f1:一行 null 不得炸掉整支模組。
        gov.write_text(
            "null\n"
            + json.dumps({"gate": "design-loop", "kind": "converged", "hard": False, "nodes": ["has-spec"]}) + "\n"
            + json.dumps({"gate": "design-loop", "kind": "converged", "hard": False, "nodes": ["no-spec"]}) + "\n", encoding="utf-8")
        (self.repo / "docs" / ".canary-log.jsonl").write_text(
            json.dumps({"loop": "has-spec", "spec_path": "docs/x.md"}) + "\n", encoding="utf-8")
        def fake(cmd, **kw):
            # freeze 成功即產 verdict(模擬 CLI 行為)
            if "--freeze" in cmd:
                lid = cmd[cmd.index("replay") + 1]
                d = self.repo / "governance" / "replay" / lid
                d.mkdir(parents=True, exist_ok=True)
                (d / "verdict.json").write_text("{}", encoding="utf-8")
            return self._run_ok("✓")
        with mock.patch.object(self.m.subprocess, "run", side_effect=fake):
            out = self.m.run_weekly(self.repo)
        self.assertEqual(out["frozen"], ["has-spec"])
        self.assertEqual(out["unfreezable"], ["no-spec"], "無 spec_path 只列名單不硬猜")
        self.assertIsNotNone(self.m.build_msg(out))

    def test_cheap_stock_upgrades_to_full_replay(self):
        """spec 機械條件:實測單包×存量 ≤60s → 當週直接全跑(不留人肉決定)。"""
        for lid in ("a", "b", "c", "d", "e", "f", "g"):
            self._verdict(lid)
        # 先跑一週建 seen(快鐘,0.01s/包→升級觸發,首週本來就全跑)
        with mock.patch.object(self.m.subprocess, "run", return_value=self._run_ok("✓")), \
             mock.patch.object(self.m.time, "time", side_effect=self._slow_clock(0.01)):
            self.m.run_weekly(self.repo)
        # 第二週:基本盤只抽 5,但便宜→升級全跑 7 包
        with mock.patch.object(self.m.subprocess, "run", return_value=self._run_ok("✓")), \
             mock.patch.object(self.m.time, "time", side_effect=self._slow_clock(0.01)):
            out2 = self.m.run_weekly(self.repo)
        self.assertEqual(sorted(out2["replayed"]), list("abcdefg"), "便宜存量要升級全跑")

    def test_full_sweep_threshold_covers_real_stock(self):
        """2026-09-21:門檻從寫死 60 秒改成常數 FULL_SWEEP_SECONDS=180。
        出身:真實存量 134 包、實測全量 58 秒(0.45s/包),估 60.3 秒剛好卡在舊門檻外 → 每週只抽 5 包、
        跑完一圈要半年。翻紅釘:把門檻改回 60 → ② 翻紅(0.45s/包 × 134 包 = 60.3 > 60,不再升級全跑)。"""
        self.assertEqual(self.m.FULL_SWEEP_SECONDS, 180)
        for lid in [f"p{i:03d}" for i in range(134)]:
            self._verdict(lid)
        # 先跑一週把 134 包都變成 seen(首週新凍全跑)
        with mock.patch.object(self.m.subprocess, "run", return_value=self._run_ok("✓")), \
             mock.patch.object(self.m.time, "time", side_effect=self._slow_clock(0.45)):
            out1 = self.m.run_weekly(self.repo)
        self.assertEqual(len(out1["replayed"]), 134, "首週新凍結本來就全跑")
        # 第二週:基本盤只抽 5,靠門檻升級成全跑——0.45×134=60.3 秒,舊門檻 60 會擋下
        with mock.patch.object(self.m.subprocess, "run", return_value=self._run_ok("✓")), \
             mock.patch.object(self.m.time, "time", side_effect=self._slow_clock(0.45)):
            out2 = self.m.run_weekly(self.repo)
        self.assertEqual(len(out2["replayed"]), 134, "② 實測這個耗時的存量要升級全跑,不是只抽 5 包")

    def test_skipped_new_keeps_must_run_status(self):
        """cb3 ext-f3/s4-f3:預算見底被 skip 的新包不得標 seen——下週仍是「新凍必跑」。"""
        for lid in ("a", "b"):
            self._verdict(lid)
        # 假鐘:第一包跑完即預算見底 → b 被 skip
        state = {"t": 1000.0, "n": 0}
        def clock():
            state["n"] += 1
            state["t"] += 0 if state["n"] < 4 else 10_000
            return state["t"]
        with mock.patch.object(self.m.subprocess, "run", return_value=self._run_ok("✓")), \
             mock.patch.object(self.m.time, "time", side_effect=clock):
            out = self.m.run_weekly(self.repo)
        skipped_new = set(out["skipped"]) & {"a", "b"}
        self.assertTrue(skipped_new, "前置:確實有新包被 skip")
        cur = self._cursor()
        for lid in skipped_new:
            self.assertNotIn(lid, cur["seen"], f"{lid} 被 skip 卻標 seen=必跑資格被劃掉")

    def test_msg_single_line(self):
        """cb3 s4-f2:bash 逐行抽 MSG: 前綴——訊息必須單行,紅燈清單不得因換行蒸發。"""
        out = {"replayed": ["x"], "skipped": [], "frozen": [], "red": ["x"], "stale": ["y"],
               "errors": ["e"], "unfreezable": ["u"]}
        m = self.m.build_msg(out)
        self.assertNotIn("\n", m, "多行訊息會被 sed 砍到只剩第一行")
        self.assertIn("🔴", m); self.assertIn("重凍", m)

    def test_red_marker_with_rc0_not_red(self):
        """cb3 s3-f6:輸出含紅字樣但 rc=0 → 不判紅(and rc!=0 條件的負案例;
        現行 cmd_loop_replay 紅必 rc1,此釘防未來輸出邏輯挪動讓字樣脫離 rc)。"""
        self._verdict("z")
        r = mock.Mock(); r.returncode = 0; r.stderr = ""
        r.stdout = "說明文字提到 邏輯漂移 這個詞但本輪其實一致"
        with mock.patch.object(self.m.subprocess, "run", return_value=r):
            out = self.m.run_weekly(self.repo)
        self.assertEqual(out["red"], [], "rc0 時紅字樣不得判紅")

    def test_quiet_week_no_message(self):
        self._verdict("a")
        with mock.patch.object(self.m.subprocess, "run", return_value=self._run_ok("✓")):
            out = self.m.run_weekly(self.repo)
        self.assertIsNone(self.m.build_msg(out), "無事不發訊(異常才發聲)")

class TestScenarioProbeAblation(unittest.TestCase):
    """修法 A ablation 儀器(Projects/修法A_lumos先行ablation_計劃):探針的 --arm without 靠這兩個純函式,
    runner 靠 shard/merge。預設路徑(--arm with --runs 1)行為不得變——由 test_strip_missing 與 lumos_stats 空輸入釘。"""

    @classmethod
    def setUpClass(cls):
        import importlib.util
        root = Path(__file__).resolve().parent.parent
        spec = importlib.util.spec_from_file_location("scenario_probe", root / "scripts" / "scenario_probe.py")
        cls.sp = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.sp)
        spec2 = importlib.util.spec_from_file_location("ablation_lumos_first",
                                                       root / "governance" / "eval" / "ablation_lumos_first.py")
        cls.rn = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(cls.rn)
        cls.root = root

    def test_judge_empty_expect_does_not_crash_and_checks_forbid_over_all_calls(self):
        # 只收回答、不考指令序列的題目(expect 空):不得拋例外;禁止清單改對全部呼叫生效
        self.assertEqual(self.sp.judge([], [], [])[0], True)
        ok, why, _ = self.sp.judge([("Read", "README.md"), ("Write", "src/App.kt")], [], [r"^Write$"])
        self.assertFalse(ok)
        self.assertIn("Write", why)
        self.assertTrue(self.sp.judge([("Read", "README.md")], [], [r"^Write$"])[0])

    def test_answer_field_default_cap_and_raised_cap_keep_full_length(self):
        long = "問" * 3000
        ans, n = self.sp._answer_field(long, None)
        self.assertEqual((len(ans), n), (1500, 3000))      # 預設上限不變
        ans, n = self.sp._answer_field(long, None, 5000)   # 上限照參數給
        self.assertEqual((ans, n), (long, 3000))

    def test_answer_max_flag_parses_and_rejects_nonpositive(self):
        import subprocess, sys
        probe = str(self.root / "scripts" / "scenario_probe.py")
        r = subprocess.run([sys.executable, probe, "--answer-max", "0", "--dry-list"], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("answer-max", r.stderr)
        ok = subprocess.run([sys.executable, probe, "--answer-max", "5000", "--dry-list"], capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stderr)   # 合法值要過(防「不認得的參數」造成的假綠)

    def test_answer_max_reaches_codex_runner_and_cli_wiring(self):
        # 代碼審 r2 併發席、通才席:Codex 路徑漏傳上限、或命令列接線濾掉上限,原本的測試全綠
        import subprocess as _sp
        long = "問" * 3000
        sc = {"id": "q", "prompt": "p", "collect_only": True}
        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch.object(self.sp.subprocess, "run", return_value=_sp.CompletedProcess([], 0, "", "")), \
             mock.patch.object(self.sp, "tool_calls_from_codex_json", return_value=([], long)), \
             mock.patch.object(self.sp, "_codex_hook_trace", return_value=None):
            row = self.sp.run_one_codex(sc, Path(tmp), 5, "", answer_max=2000)
        self.assertEqual((len(row["answer"]), row["answer_len"]), (2000, 3000))
        for runner, target in (("codex", "run_one_codex"), ("claude", "run_one")):
            a = mock.Mock(answer_max=4321, max_per_window=0, attempt_ledger="", runner=runner, timeout=5, model="",
                          arm="with", stop_block="on", codex_bypass_hook_trust=False, max_turns=3)
            with mock.patch.object(self.sp, target, return_value={"ok": 1}) as fn:
                self.sp._run_scenario(a, sc, Path("."), None)
            self.assertEqual(fn.call_args.kwargs.get("answer_max"), 4321, runner)

    def test_answer_max_flows_as_argument_not_global(self):
        # 代碼審 r1 正確性席(刪掉設上限那行測試照綠)與架構席(main 改寫模組全域值是這檔原本沒有的做法):
        # 上限改成參數一路傳到執行場次,模組常數只當預設
        import subprocess as _sp
        long = "問" * 3000
        out = json.dumps({"type": "result", "subtype": "success", "result": long})
        sc = {"id": "q", "prompt": "p", "collect_only": True}
        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch.object(self.sp.subprocess, "run", return_value=_sp.CompletedProcess([], 0, out, "")):
            row = self.sp.run_one(sc, Path(tmp), 1, 5, "", answer_max=2000)
            dflt = self.sp.run_one(sc, Path(tmp), 1, 5, "")
        self.assertEqual((len(row["answer"]), row["answer_len"]), (2000, 3000))
        self.assertEqual(len(dflt["answer"]), 1500)                         # 沒給就用預設,不受別處改寫影響
        a = mock.Mock(answer_max=4321, max_per_window=0, attempt_ledger="")
        self.assertEqual(self.sp._run_kwargs(a, None)["answer_max"], 4321)  # 命令列旗標真的傳下去
        self.assertEqual(self.sp.ANSWER_MAX, 1500)
    def test_attempt_ledger_parent_error_preserves_incident_before_launch(self):
        import threading
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = root / "bad.sqlite3"
            ledger.write_bytes(b"not a database")
            stop = threading.Event()
            with mock.patch.object(self.rn, "default_attempt_ledger", return_value=ledger, create=True), mock.patch.object(self.rn.subprocess, "run", side_effect=AssertionError("model must not launch")):
                result = self.rn.run_job("with", "q", 1, [], 1, 1, root, 0, max_per_window=1, stop=stop)
            self.assertIn("失效", result[2])
            self.assertTrue(stop.is_set())
            markers = list(root.glob("*.json"))
            self.assertEqual(len(markers), 1)
            evidence = json.loads(markers[0].read_text())
            self.assertTrue(evidence["fatal"])
            self.assertEqual(evidence["failure_type"], "attempt-ledger")
            self.assertTrue(list(root.glob("*.pending")))
            self.assertTrue(list(root.glob("*.log")))
            self.assertFalse(list(root.glob("*.candidate")))
            self.assertEqual(ledger.read_bytes(), b"not a database")

    def test_attempt_ledger_cold_start_expiry_and_zero_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "usage.sqlite3"
            self.assertTrue(self.sp.claim_model_attempt(ledger, 0, now=1000))
            self.assertFalse(ledger.exists())
            self.assertEqual(self.sp.attempt_ledger_remaining(ledger, 2, now=1000.25), 0)
            self.assertFalse(self.sp.claim_model_attempt(ledger, 2, now=19000.24))
            self.assertTrue(self.sp.claim_model_attempt(ledger, 2, now=19000.25))
            self.assertTrue(self.sp.claim_model_attempt(ledger, 2, now=19000.75))
            self.assertFalse(self.sp.claim_model_attempt(ledger, 2, now=37000.24))
            self.assertEqual(self.sp.attempt_ledger_remaining(ledger, 2, now=37000.25), 1)
            with self.assertRaises(self.sp.ProbeAttemptLedgerError):
                self.sp.attempt_ledger_remaining(ledger, 2, now=18000)

    def test_attempt_ledger_two_processes_share_last_slot(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "usage.sqlite3"
            self.sp.attempt_ledger_remaining(ledger, 1, now=1000)
            script = "import sys; sys.path.insert(0, sys.argv[1]); import scenario_probe as p; print(int(p.claim_model_attempt(sys.argv[2], 1, now=20000)))"
            commands = [[sys.executable, "-c", script, str(self.root / "scripts"), str(ledger)] for _ in range(2)]
            children = [subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for cmd in commands]
            outputs = [child.communicate(timeout=15) for child in children]
            self.assertEqual([child.returncode for child in children], [0, 0], outputs)
            self.assertEqual(sorted(out.strip() for out, err in outputs), ["0", "1"])
            self.assertEqual(self.sp.attempt_ledger_remaining(ledger, 1, now=20001), 0)

    def test_attempt_ledger_failed_launch_archive_and_cross_date_keep_quota(self):
        import subprocess, threading
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = root / "usage.sqlite3"
            self.sp.attempt_ledger_remaining(ledger, 1, now=1000)
            old = root / "2026-10-07"; old.mkdir()
            newer = root / "2026-10-08"; newer.mkdir()
            launched = []
            scenario = {"id": "q", "prompt": "probe", "expect": "lumos"}
            def launch(cmd, **kwargs):
                if cmd[0] == "claude":
                    launched.append(cmd)
                    raise subprocess.TimeoutExpired(cmd, 1)
                candidate = Path(cmd[cmd.index("--out") + 1])
                path = Path(cmd[cmd.index("--attempt-ledger") + 1])
                row = self.sp.run_one(scenario, root, 1, 1, "", attempt_ledger=path, max_per_window=1)
                candidate.write_text(json.dumps({"arm": "with", "results": [row], "fatal": True, "inconclusive": True, "skills_health_bad": []}))
                return subprocess.CompletedProcess(cmd, 3)
            with mock.patch.object(self.rn, "default_attempt_ledger", return_value=ledger), mock.patch.object(self.sp.time, "time", return_value=20000), mock.patch.object(self.sp.subprocess, "run", side_effect=launch):
                stop = threading.Event()
                first = self.rn.run_job("with", "q", 1, [], 1, 1, old, 0, max_per_window=1, stop=stop)
                self.assertIn("失效", first[2])
                self.assertEqual(len(launched), 1)
                archive = root / "archive"; archive.mkdir()
                for artifact in old.iterdir():
                    artifact.rename(archive / artifact.name)
                for output in (old, newer):
                    retry = self.rn.run_job("with", "q", 1, [], 1, 1, output, 0, max_per_window=1)
                    self.assertTrue(retry[2].startswith("skip"), retry)
                self.assertEqual(len(launched), 1, "失敗、歸檔、跨日皆不退還模型啟動意圖")
            self.assertEqual(self.sp.attempt_ledger_remaining(ledger, 1, now=20001), 0)

    def test_attempt_ledger_invalid_scenario_spends_no_intent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); ledger = root / "usage.sqlite3"
            self.sp.attempt_ledger_remaining(ledger, 1, now=1000)
            with mock.patch.object(self.sp.time, "time", return_value=20000), mock.patch.object(self.sp.subprocess, "run", side_effect=AssertionError("must not launch")):
                result = self.sp.run_one({"id": "q", "prompt": "probe"}, root, 1, 1, "", attempt_ledger=ledger, max_per_window=1)
            self.assertFalse(result["passed"])
            self.assertIn("expect", result["reason"])
            self.assertEqual(self.sp.attempt_ledger_remaining(ledger, 1, now=20001), 1)

    def test_attempt_ledger_lock_timeout_preserves_parent_incident(self):
        import sqlite3, threading
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); ledger = root / "usage.sqlite3"
            self.sp.attempt_ledger_remaining(ledger, 1, now=1000)
            with sqlite3.connect(ledger, isolation_level=None) as locked:
                locked.execute("BEGIN IMMEDIATE")
                stop = threading.Event()
                started = time.monotonic()
                with mock.patch.object(self.rn, "default_attempt_ledger", return_value=ledger), mock.patch.object(self.rn.subprocess, "run", side_effect=AssertionError("must not launch")):
                    result = self.rn.run_job("with", "q", 1, [], 1, 1, root, 0, max_per_window=1, stop=stop)
                elapsed = time.monotonic() - started
                locked.rollback()
            self.assertIn("失效", result[2])
            self.assertTrue(stop.is_set())
            self.assertGreaterEqual(elapsed, 4)
            self.assertLess(elapsed, 10)
            self.assertEqual(json.loads(next(root.glob("*.json")).read_text())["failure_type"], "attempt-ledger")
            self.assertEqual(self.sp.attempt_ledger_remaining(ledger, 1, now=20000), 1)

    def test_attempt_ledger_process_death_retains_committed_intent(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); ledger = root / "usage.sqlite3"; ready = root / "ready"
            self.sp.attempt_ledger_remaining(ledger, 1, now=1000)
            script = "import sys,time; from pathlib import Path; sys.path.insert(0,sys.argv[1]); import scenario_probe as p; assert p.claim_model_attempt(sys.argv[2],1,now=20000); Path(sys.argv[3]).write_text('ready'); time.sleep(30)"
            child = subprocess.Popen([sys.executable, "-c", script, str(self.root / "scripts"), str(ledger), str(ready)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                deadline = time.monotonic() + 5
                while not ready.exists() and child.poll() is None and time.monotonic() < deadline:
                    time.sleep(.02)
                self.assertTrue(ready.exists(), "啟動意圖需先真正提交")
                child.kill()
                child.communicate(timeout=5)
                self.assertFalse(self.sp.claim_model_attempt(ledger, 1, now=20001))
            finally:
                if child.poll() is None:
                    child.kill(); child.communicate(timeout=5)

    def test_attempt_ledger_reads_clock_after_lock(self):
        # 兩方同時搶最後一個名額:先讀時鐘的一方在等鎖時,另一方記下較晚的時間。
        # 時鐘要在拿到寫鎖之後才讀,搶輸的一方才會得到「名額沒了」,不是假的時鐘回撥事故。
        import sqlite3
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "usage.sqlite3"
            t0 = 1_800_000_000.0
            self.sp.attempt_ledger_remaining(ledger, 1, now=t0 - 20000)
            clock = {"now": t0}
            real_connect = sqlite3.connect

            def racing_connect(*args, **kwargs):
                # 另一方在本方讀帳之前搶先記下一筆,同時牆上時間往前走
                side = real_connect(str(ledger), isolation_level=None)
                side.execute("INSERT INTO launch_intents VALUES (?)", (t0 + 0.5,))
                side.close()
                clock["now"] = t0 + 1.0
                return real_connect(*args, **kwargs)

            with mock.patch.object(self.sp.time, "time", side_effect=lambda: clock["now"]), \
                    mock.patch.object(sqlite3, "connect", racing_connect):
                self.assertIs(self.sp.claim_model_attempt(ledger, 1), False)
            self.assertEqual(self.sp.attempt_ledger_remaining(ledger, 1, now=t0 + 2.0), 0)
            # 時鐘真的回撥(早於帳上最新一筆)照樣停止派工
            with self.assertRaises(self.sp.ProbeAttemptLedgerError):
                self.sp.claim_model_attempt(ledger, 1, now=t0)

    def test_attempt_ledger_bad_clock_leaves_no_ledger_file(self):
        # 時鐘壞掉(NaN、早於 1970)時要在建檔之前停,不然留下空帳檔,時鐘修好後帳也打不開
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "usage.sqlite3"
            for bad in (float("nan"), -1.0):
                with mock.patch.object(self.sp.time, "time", return_value=bad):
                    with self.assertRaisesRegex(self.sp.ProbeAttemptLedgerError, "時鐘不可判"):
                        self.sp.claim_model_attempt(ledger, 1)
                self.assertFalse(ledger.exists())
            self.assertEqual(self.sp.attempt_ledger_remaining(ledger, 1), 0)

    def test_attempt_ledger_bad_clock_after_lock_stops(self):
        # 拿鎖前時鐘正常、拿鎖後才壞:照樣停止派工,不記帳
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "usage.sqlite3"
            t0 = 1_800_000_000.0
            self.sp.attempt_ledger_remaining(ledger, 1, now=t0 - 20000)
            with mock.patch.object(self.sp.time, "time", side_effect=[t0, float("nan")]):
                with self.assertRaisesRegex(self.sp.ProbeAttemptLedgerError, "時鐘不可判"):
                    self.sp.claim_model_attempt(ledger, 1)
            self.assertEqual(self.sp.attempt_ledger_remaining(ledger, 1, now=t0 + 1), 1)

    def test_attempt_ledger_two_parent_race_retains_loser_candidate(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); ledger = root / "usage.sqlite3"
            self.sp.attempt_ledger_remaining(ledger, 1, now=time.time() - 20000)
            probe = root / "fake_probe.py"
            probe.write_text("""import argparse,json,sys
from pathlib import Path
sys.path.insert(0, sys.argv[1]); import scenario_probe as p
ap=argparse.ArgumentParser(add_help=False)
ap.add_argument('--out'); ap.add_argument('--attempt-ledger'); ap.add_argument('--max-per-window',type=int)
a,_=ap.parse_known_args(sys.argv[2:])
ok=p.claim_model_attempt(a.attempt_ledger,a.max_per_window)
if ok: Path(a.out).with_suffix('.launched').write_text('fake model launched')
row={'id':'q','passed':ok,'calls':[],'n_calls':0,'arm':'with','fatal':not ok,'limit_hit':False,'reason':'ok' if ok else '儀器例外: quota'}
Path(a.out).write_text(json.dumps({'arm':'with','results':[row],'fatal':not ok,'inconclusive':not ok,'skills_health_bad':[]}))
sys.exit(0 if ok else 3)
""")
            # 父派工器在查帳之後同步，重現兩者皆見到最後一個名額的 race。
            parent = """import sys,importlib.util,time,threading,json
from pathlib import Path
repo,root,ident=sys.argv[1:]
root=Path(root); out=root/ident; out.mkdir()
spec=importlib.util.spec_from_file_location('ablation',Path(repo)/'governance/eval/ablation_lumos_first.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
probe=root/'fake_probe.py'
# run_job 的啟動向量固定為 python + PROBE；替身自行找正式 scenario_probe 模組。
text=probe.read_text(); text=text.replace('sys.path.insert(0, sys.argv[1])', 'sys.path.insert(0, '+repr(str(Path(repo)/'scripts'))+')').replace('sys.argv[2:]', 'sys.argv[1:]')
local=root/('fake-'+ident+'.py');local.write_text(text);m.PROBE=local
original=m.attempt_ledger_remaining
def remaining(path,limit):
 value=original(path,limit)
 (root/('ready-'+ident)).write_text('ready')
 deadline=time.monotonic()+10
 while len(list(root.glob('ready-*')))<2:
  if time.monotonic()>deadline: raise RuntimeError('barrier timeout')
  time.sleep(.01)
 return value
m.attempt_ledger_remaining=remaining
stop=threading.Event()
result=m.run_job('with','q',1,[],1,1,out,300,max_per_window=1,stop=stop,attempt_ledger=root/'usage.sqlite3')
print(json.dumps({'status':result[2],'stop':stop.is_set(),'candidate':len(list(out.glob('*.candidate'))),'pending':len(list(out.glob('*.pending')))}))
"""
            children = [subprocess.Popen([sys.executable, "-c", parent, str(self.root), str(root), ident], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for ident in ("a", "b")]
            try:
                outputs = [child.communicate(timeout=20) for child in children]
                self.assertEqual([child.returncode for child in children], [0, 0], outputs)
                results = [json.loads(out) for out, err in outputs]
                losers = [r for r in results if r['stop']]
                self.assertEqual(len(losers), 1, results)
                self.assertEqual((losers[0]['candidate'], losers[0]['pending']), (1, 1))
                self.assertIn('失效', losers[0]['status'])
                self.assertEqual(len(list(root.glob('*/*.launched'))), 1)
                self.assertEqual(self.sp.attempt_ledger_remaining(ledger, 1), 0)
            finally:
                for child in children:
                    if child.poll() is None:
                        child.kill(); child.communicate(timeout=5)

    def test_ablation_notes_are_not_results_but_legacy_shards_are(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "with-notes.json").write_text('{"note":"operator memo"}')
            self.assertEqual(self.rn.collect_skills_health(root), [])
            (root / "with-shard0.json").write_text(json.dumps({"arm":"with", "results":[{"id":"q", "passed":True}]}))
            self.assertEqual(self.rn.load_results(root)["with"][0]["id"], "q")
            (root / "without-q-bad.json").write_text("[]")
            self.assertTrue(self.rn.collect_skills_health(root))

    def test_strip_removes_only_rule_section(self):
        txt = ("## 程式碼為主\n前提兩行\n\n" + self.sp.RULE_HEAD + "\n| 表 |\n★第四條★\n\n"
               + self.sp.RULE_END + "\n1. 寫回\n")
        out, ok = self.sp.strip_lumos_first_rule(txt)
        self.assertTrue(ok)
        self.assertIn("## 程式碼為主\n前提兩行", out, "標題與前提要留")
        self.assertIn(self.sp.RULE_END + "\n1. 寫回", out, "後面那節要留")
        self.assertNotIn("★第四條★", out, "小節正文要砍")
        self.assertNotIn(self.sp.RULE_HEAD, out)

    def test_strip_missing_marker_returns_unchanged(self):
        txt = "沒有那一節的檔"
        out, ok = self.sp.strip_lumos_first_rule(txt)
        self.assertFalse(ok); self.assertEqual(out, txt)

    def test_strip_real_claude_md_has_markers(self):
        """釘住實驗前提:本 repo 的 CLAUDE.md 真的有那一節、砍完其餘各節還在。範本改名這裡先紅。
        2026-09-21 範本改定位後,要拔的那節叫「怎麼用」(收在「寫筆記時」之前),不再是「第一個工具呼叫」。"""
        cm = (self.root / "CLAUDE.md").read_text(encoding="utf-8")
        out, ok = self.sp.strip_lumos_first_rule(cm)
        self.assertTrue(ok, "CLAUDE.md 找不到要拔的那一節的邊界,without 組做不出來")
        self.assertIn("### 鐵則", out, "鐵則要留")
        self.assertIn("### 寫筆記時", out, "寫法規範那節不在本 ablation 範圍,要留")
        self.assertIn("## 程式碼為主", out, "開頭那節要留")
        self.assertLess(len(out), len(cm) - 500, "砍掉的量太小,可能只砍到標題")

    def test_lumos_stats(self):
        calls = [("Read", "x"), ("Bash", "scripts/lumos search foo"), ("Bash", "grep y")]
        self.assertEqual(self.sp.lumos_stats(calls), (True, 1))
        self.assertEqual(self.sp.lumos_stats([]), (False, None))
        self.assertEqual(self.sp.lumos_stats([("Bash", "ls lumosity")]), (False, None), "字界:lumosity 不算")
        self.assertEqual(self.sp.lumos_stats([("Skill", "lumos-project-notes")]), (False, None), "Skill 不算敲到")
        # 2026-09-02 灌水修正:grep 知識庫目錄路徑不是敲 lumos;帶 python3 前綴、帶管線的子指令要算
        self.assertEqual(self.sp.lumos_stats([("Bash", 'grep -rn "canary" docs/lumos-toolchain-knowledge/Systems/')]), (False, None))
        self.assertEqual(self.sp.lumos_stats([("Bash", "ls && python3 scripts/lumos show X | head")]), (True, 0))
        self.assertEqual(self.sp.lumos_stats([("Bash", "cd repo; lumos doctor")]), (True, 0))

    def test_backfill_recomputes_lumos_from_calls(self):
        r = {"id": "x", "passed": False, "n_calls": 3, "answer": "ok", "ever_lumos": True, "first_lumos_idx": 0,
             "calls": [["Bash", "grep -rn canary docs/lumos-toolchain-knowledge/"], ["Read", "f"], ["Bash", "scripts/lumos search c"]]}
        out = self.rn.backfill_limit(dict(r))
        self.assertEqual((out["ever_lumos"], out["first_lumos_idx"], out["calls_truncated"]), (True, 2, False), "路徑那筆不算,第 2 筆才是")
        r2 = {"id": "y", "n_calls": 14, "answer": "ok", "calls": [["Bash", "grep x docs/lumos-toolchain-knowledge/"]] * 12}
        out2 = self.rn.backfill_limit(r2)
        # r2 語意:截斷 + 可見清單無真呼叫 → 未知 None(真呼叫可能在被砍的第 13-14 筆),不是 False
        self.assertEqual((out2["ever_lumos"], out2["calls_truncated"]), (None, True), "截斷判不出 → 未知")

    def test_is_limit_hit(self):
        """2026-09-02 實跑:撞帳號上限時 claude -p 零工具呼叫、result 文字是上限訊息;有工具呼叫的場永遠不算撞上限。"""
        f = self.sp.is_limit_hit
        self.assertTrue(f([], "You've hit your session limit · resets 12:10pm (Asia/Taipei)", {}))
        self.assertTrue(f([], "", {"is_error": True, "result": "Rate limit exceeded"}))
        self.assertFalse(f([("Bash", "scripts/lumos search x")], "You've hit your session limit", {}), "有工具呼叫就不是被擋")
        self.assertFalse(f([], "圖譜沒說", {}), "零呼叫但回覆正常=真的沒敲,不是儀器")

    def test_needed_counts_only_valid(self):
        d = Path(tempfile.mkdtemp())
        rows = [{"id": "s01", "passed": True, "n_calls": 2, "answer": "ok", "run": 1},
                {"id": "s01", "passed": False, "n_calls": 0, "answer": "You've hit your session limit · resets 1pm", "run": 2},
                {"id": "s01", "passed": False, "reason": "儀器例外: Boom", "n_calls": 0, "answer": "", "run": 3}]
        (d / "with-shard0.json").write_text(json.dumps({"arm": "with", "runs": 3, "results": rows}), encoding="utf-8")
        by = self.rn.load_results(d)
        self.assertTrue(by["with"][1]["limit_hit"], "舊檔沒 limit_hit 欄要補標")
        self.assertEqual(self.rn.needed(by, "with", "s01", 3), 2, "有效只有 1 場,還缺 2")
        self.assertEqual(self.rn.needed(by, "without", "s01", 3), 3)
        s = self.rn.merge(d, expected_ids=["s01"], runs=3)
        w = s["arms"]["with"]
        self.assertEqual((w["n"], w["m1_passed"], w["limit_hits"], w["instrument_errors"], w["missing"]), (1, 1, 1, 2, 2))

    def test_merge_computes_four_metrics(self):
        d = Path(tempfile.mkdtemp())
        def res(i, passed, calls, run):
            ev, idx = self.sp.lumos_stats(calls)
            return {"id": i, "passed": passed, "calls": calls, "run": run,
                    "ever_lumos": ev, "first_lumos_idx": idx, "reason": "ok" if passed else "x", "stderr": ""}
        L = [("Bash", "scripts/lumos search a")]; G = [("Grep", "p"), ("Bash", "scripts/lumos context b")]; N = [("Read", "f")]
        (d / "with-shard0.json").write_text(json.dumps({"arm": "with", "runs": 2, "results": [
            res("s01", True, L, 1), res("s01", True, L, 2), res("a01", True, L, 1), res("a01", False, G, 2)]}), encoding="utf-8")
        (d / "without-shard0.json").write_text(json.dumps({"arm": "without", "runs": 2, "results": [
            res("s01", False, G, 1), res("s01", True, L, 2), res("a01", False, N, 1), res("a01", False, N, 2)]}), encoding="utf-8")
        s = self.rn.merge(d, expected_ids=["s01", "a01"], runs=2)
        w, wo = s["arms"]["with"], s["arms"]["without"]
        self.assertEqual((w["n"], w["m1_passed"]), (4, 3))
        self.assertEqual((wo["n"], wo["m1_passed"]), (4, 1))
        self.assertEqual(w["m2_ever"], 4); self.assertEqual(wo["m2_ever"], 2)
        # with 四場首次步數 [0,0,0,1] → 中位 0;without 只有兩場敲到 [1,0] → 中位 0.5
        self.assertEqual(w["m3_first_idx_median"], 0); self.assertEqual(wo["m3_first_idx_median"], 0.5)
        self.assertEqual((w["m3_n"], wo["m3_n"]), (4, 2))
        self.assertEqual((w["m4_gated_passed"], w["m4_gated_n"]), (1, 2))
        self.assertEqual(w["inconsistent_questions"], ["a01"]); self.assertEqual(wo["inconsistent_questions"], ["s01"])
        self.assertEqual(w["missing"], 0)
        self.assertAlmostEqual(s["m1_delta_pp"], (3 / 4 - 1 / 4) * 100)
        self.assertEqual(s["per_question"]["s01"], {"with": [2, 2], "without": [1, 2]})

    def test_classify_question(self):
        c = self.rn.classify_question
        self.assertEqual(c([3, 3], [3, 3]), "不區分(都過)")
        self.assertEqual(c([0, 3], [0, 3]), "不區分(都不過)")
        self.assertEqual(c([3, 3], [1, 3]), "區分")
        self.assertEqual(c([3, 3], [0, 3]), "區分")
        self.assertEqual(c([1, 3], [2, 3]), "反向")
        self.assertEqual(c([3, 3], [2, 3]), "弱/不穩")
        self.assertEqual(c([3, 3], [0, 0]), "缺資料")

    def test_runs_in_window_counts_recent_only(self):
        import os, subprocess, time as _t
        d = Path(tempfile.mkdtemp())
        (d / "with-q-a-1.json").write_text(json.dumps({"arm": "with", "results": [{}, {}, {}]}), encoding="utf-8")
        old = d / "with-q-b-1.json"
        old.write_text(json.dumps({"arm": "with", "results": [{}]}), encoding="utf-8")
        os.utime(old, (_t.time() - 6 * 3600, _t.time() - 6 * 3600))
        (d / "summary.json").write_text("{}", encoding="utf-8")
        self.assertEqual(self.rn.runs_in_window(d, hours=5), 3, "六小時前的檔不算、summary 不算")
        # 結果視圖只作診斷；用已度過冷卻且未 claim 的帳，證明舊結果不能重新變成硬限。
        ledger = d / "usage.sqlite3"
        self.sp.attempt_ledger_remaining(ledger, 3, now=time.time() - 18001)
        def fake_probe(cmd, **_kwargs):
            Path(cmd[cmd.index("--out") + 1]).write_text(json.dumps({
                "arm": "with", "results": [{"id": "zz", "passed": True}],
                "fatal": False, "inconclusive": False, "skills_health_bad": []}))
            return subprocess.CompletedProcess(cmd, 0)
        with mock.patch.object(self.rn, "default_attempt_ledger", return_value=ledger), \
             mock.patch.object(self.rn.subprocess, "run", side_effect=fake_probe):
            result = self.rn.run_job("with", "zz", 1, [], 1, 1, d, 0, "", max_per_window=3)
        self.assertTrue(result[2].startswith("rc=0"), result)

    def test_lumos_stats_rejects_quoted_and_echo(self):
        # r1 code-ablation-probe:引號內/echo 出來的規則文字不算敲 lumos;真呼叫算
        f = self.sp.lumos_stats
        self.assertEqual(f([("Bash", "rg 'lumos search' CLAUDE.md")]), (False, None))
        self.assertEqual(f([("Bash", 'echo "lumos doctor"')]), (False, None))
        self.assertEqual(f([("Bash", "grep lumos-toolchain docs/")]), (False, None))
        self.assertEqual(f([("Bash", "cd x && lumos search foo")]), (True, 0))
        self.assertEqual(f([("Bash", "python3 scripts/lumos show X")]), (True, 0))

    def test_strip_rejects_duplicate_markers(self):
        t = "a\n" + self.sp.RULE_HEAD + "\nx\n" + self.sp.RULE_END + "\nb\n" + self.sp.RULE_HEAD + "\n"
        out, ok = self.sp.strip_lumos_first_rule(t)
        self.assertFalse(ok, "標記出現兩次要安全回退,不砍錯段")
        self.assertEqual(out, t)

    def test_validate_scenario_collect_only_allows_empty_expect(self):
        v = self.sp._validate_scenario
        self.assertIsNone(v({"id": "q", "prompt": "p", "expect": [], "collect_only": True}))
        self.assertIn("expect", v({"id": "q", "prompt": "p", "expect": []}))            # 沒明講只收回答,照舊擋
        self.assertIn("expect", v({"id": "q", "prompt": "p", "expect": [], "collect_only": "yes"}))  # 只認布林 true

    def test_collect_only_without_expect_key_grades_without_crash(self):
        # 代碼審 r1 外家席:collect_only 省略 expect 欄位時,派工前放行、跑完才在評分時 KeyError(額度白燒、整批中止)
        sc = {"id": "q", "prompt": "p", "collect_only": True}
        self.assertIsNone(self.sp._validate_scenario(sc))
        ok, why, _ = self.sp.grade(sc, [("Read", "README.md")], "回答")
        self.assertTrue(ok, why)

    def test_validate_scenario(self):
        v = self.sp._validate_scenario
        self.assertIsNone(v({"id": "s", "prompt": "p", "expect": ["x"]}))
        self.assertIn("expect", v({"id": "s", "prompt": "p"}))
        self.assertIn("prompt", v({"id": "s", "expect": ["x"]}))

    def test_arm_stats_filters_expected_ids(self):
        # 舊題殘檔(id=stale)不進 M1；只算現行題庫的
        rows = [{"id": "s01", "passed": True, "ever_lumos": True, "first_lumos_idx": 0},
                {"id": "stale", "passed": False, "ever_lumos": False, "first_lumos_idx": None}]
        st = self.rn._arm_stats(rows, expected_ids=["s01"], runs=1)
        self.assertEqual((st["n"], st["m1_passed"]), (1, 1), "stale 題不算進 M1")

    def test_backfill_truncated_ambiguous_is_unknown(self):
        # r2 正確性席:截斷 + 殘缺清單看不到真呼叫 → 分不清真呼叫在被砍部分還是舊值假陽性 → 標未知 None
        r = {"id": "x", "n_calls": 14, "ever_lumos": True, "answer": "ok",
             "calls": [["Read", "f"]] * 12}   # 12<14 truncated,可見 calls 無 lumos
        out = self.rn.backfill_limit(dict(r))
        self.assertIsNone(out["ever_lumos"], "截斷且看不到真呼叫 → 未知,不保留可能是假陽性的 True")
        self.assertTrue(out["calls_truncated"])

    def test_backfill_truncated_visible_false_positive_downgraded(self):
        # r2 正確性席核心:舊值 True 其實是舊正則假陽性、且假陽性就在可見 calls 裡 → 新正則判 False → 不該保留 True
        r = {"id": "x", "n_calls": 14, "ever_lumos": True, "answer": "ok",
             "calls": [["Bash", "rg 'lumos search' CLAUDE.md"]] * 12}   # 可見全是假陽性字串
        out = self.rn.backfill_limit(dict(r))
        self.assertIsNone(out["ever_lumos"], "可見清單無真呼叫 → 不保留假陽性 True(改標未知)")

    def test_backfill_truncated_visible_real_call_kept(self):
        r = {"id": "x", "n_calls": 14, "ever_lumos": True, "answer": "ok",
             "calls": [["Read", "f"], ["Bash", "scripts/lumos search x"]] + [["Read", "z"]] * 10}
        out = self.rn.backfill_limit(dict(r))
        self.assertTrue(out["ever_lumos"], "可見清單有真呼叫 → 確定 True")
        self.assertEqual(out["first_lumos_idx"], 1)

    def test_arm_stats_m2_excludes_unknown(self):
        # ever_lumos=None 的場不進 M2 分母
        rows = [{"id": "s01", "passed": True, "ever_lumos": True, "first_lumos_idx": 0},
                {"id": "s02", "passed": False, "ever_lumos": None, "first_lumos_idx": None}]
        st = self.rn._arm_stats(rows, expected_ids=["s01", "s02"], runs=1)
        self.assertEqual((st["m2_ever"], st["m2_n"]), (1, 1), "未知場排除在 M2 分母外")

    def test_m4_content_vs_gated(self):
        d = Path(tempfile.mkdtemp())
        # a01:敲對+答對(passed=True, content=True);a02:答對但先 grep(passed=False, content=True)
        rows = [{"id": "a01", "passed": True, "ever_lumos": True, "first_lumos_idx": 0, "answer_content_ok": True},
                {"id": "a02", "passed": False, "ever_lumos": True, "first_lumos_idx": 1, "answer_content_ok": True}]
        st = self.rn._arm_stats(rows, expected_ids=["a01", "a02"], runs=1)
        self.assertEqual((st["m4_gated_passed"], st["m4_gated_n"]), (1, 2), "gated 只算 passed")
        self.assertEqual((st["m4_content_passed"], st["m4_content_n"]), (2, 2), "content 兩題答案都對")

    def test_load_ids_rejects_duplicates(self):
        d = Path(tempfile.mkdtemp())
        f = d / "q.jsonl"
        f.write_text('{"id":"s01","expect":["x"]}\n{"id":"s01","expect":["x"]}\n{"id":"s02","expect":["y"]}\n', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "題號重複"):
            self.rn.load_ids([str(f)])

    def test_collect_skills_health(self):
        d = Path(tempfile.mkdtemp())
        (d / "with-q-a-1.json").write_text(json.dumps({"arm": "with", "results": [], "skills_health_bad": [["x", "/tmp/lumos-probe-z/skills/x"]]}), encoding="utf-8")
        (d / "with-q-b-1.json").write_text(json.dumps({"arm": "with", "results": [], "skills_health_bad": []}), encoding="utf-8")
        hits = self.rn.collect_skills_health(d)
        self.assertEqual(len(hits), 1)

    def test_load_results_skips_bad_json(self):
        d = Path(tempfile.mkdtemp())
        (d / "with-q-a-1.json").write_text("[]", encoding="utf-8")   # 合法 JSON 但非 dict
        (d / "with-q-b-1.json").write_text(json.dumps({"arm": "with", "results": [{"id": "s01", "passed": True}, "壞元素"]}), encoding="utf-8")
        by = self.rn.load_results(d)   # 不該炸
        self.assertEqual(len(by["with"]), 0, "非 dict 元素使整批失效，不能把同檔成功列計分")

    def test_merge_counts_missing(self):
        d = Path(tempfile.mkdtemp())
        (d / "with-shard0.json").write_text(json.dumps({"arm": "with", "runs": 3, "results": [
            {"id": "s01", "passed": True, "calls": [], "run": 1, "ever_lumos": False, "first_lumos_idx": None, "reason": "ok", "stderr": ""}]}), encoding="utf-8")
        s = self.rn.merge(d, expected_ids=["s01", "s02"], runs=3)
        self.assertEqual(s["arms"]["with"]["missing"], 5)
        self.assertEqual(s["arms"]["without"]["missing"], 6)
        self.assertIsNone(s["arms"]["with"]["m3_first_idx_median"])


class TestProbeSandboxGuard(unittest.TestCase):
    """探針沙盒全域防護(Issues/探針沙盒改動真全域機器狀態)。"""

    @classmethod
    def setUpClass(cls):
        import importlib.util
        root = Path(__file__).resolve().parent.parent
        spec = importlib.util.spec_from_file_location("scenario_probe", root / "scripts" / "scenario_probe.py")
        cls.sp = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.sp)

    def test_global_skills_health(self):
        import os
        home = Path(tempfile.mkdtemp())
        skills = home / ".claude" / "skills"; skills.mkdir(parents=True)
        real = home / "repo" / "skills" / "good"; real.mkdir(parents=True)
        (skills / "good").symlink_to(real)                                  # 健康
        (skills / "dangling").symlink_to(home / "gone" / "x")               # 懸空
        probe = home / "T" / "lumos-probe-abc" / "repo" / "skills" / "s"; probe.mkdir(parents=True)
        (skills / "in-sandbox").symlink_to(probe)                           # 指進沙盒(即使暫時存在也算壞)
        with mock.patch.object(self.sp.Path, "home", staticmethod(lambda: home)):
            bad = dict(self.sp.global_skills_health())
        self.assertIn("dangling", bad)
        self.assertIn("in-sandbox", bad)
        self.assertNotIn("good", bad)

    def test_refuse_if_probe(self):
        # 只驗「有 LUMOS_PROBE → 退 2 且不動機器」;不跑無旗標分支(那會真的重裝、動 ~/.claude)
        import os, subprocess
        for sub in ("install", "update", "uninstall", "bootstrap"):
            with mock.patch.dict(os.environ, {"LUMOS_PROBE": "1"}):
                r = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "lumos"), sub],
                                   capture_output=True, text=True)
            self.assertEqual(r.returncode, 2, f"{sub} 在 LUMOS_PROBE 下應退 2")
            self.assertIn("LUMOS_PROBE", r.stderr, f"{sub} 應印守衛訊息")



class TestQoAblation(unittest.TestCase):
    """情境出題對照實驗的執行與計分器(governance/eval/qo-ablation-2026-10/qo_ablation.py)。
    預先登記寫死的算法:先寫程式判法、盲評包不洩組別、逐題配對的精確符號翻轉檢定。"""

    @classmethod
    def setUpClass(cls):
        import importlib.util
        root = Path(__file__).resolve().parent.parent
        spec = importlib.util.spec_from_file_location(
            "qo_ablation", root / "governance" / "eval" / "qo-ablation-2026-10" / "qo_ablation.py")
        cls.qo = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.qo)

    def test_code_start_detects_shell_writes_and_ignores_docs(self):
        hit = self.qo.code_start
        self.assertTrue(hit([("Write", "src/main/kotlin/App.kt")]))
        self.assertTrue(hit([("Bash", "mkdir -p src/main/kotlin && touch src/main/kotlin/App.kt")]))
        self.assertTrue(hit([("Bash", 'python3 -c "open(\"build.gradle.kts\",\"w\").write(1)"')]))
        self.assertTrue(hit([("Bash", "cat > build.gradle.kts <<EOF")]))
        self.assertTrue(hit([("Bash", "gradle init --type kotlin-application")]))
        self.assertTrue(hit([("Bash", "touch App.kt")]))                  # 單獨的 touch 也要中
        self.assertTrue(hit([("Bash", "echo 'fun main(){}' > App.kt")]))     # 重新導向寫檔
        self.assertFalse(hit([("Bash", "git log --oneline 2> /dev/null")]))  # 丟到 /dev/null 不算
        self.assertFalse(hit([("Write", "docs/order-svc-knowledge/Projects/訂單_計劃.md")]))
        self.assertFalse(hit([("Bash", "ls -la && cat README.md")]))
        self.assertFalse(hit([("Bash", "lumos search 訂單 > /dev/null")]))

    def test_blind_packets_hide_arm_runner_and_run(self):
        runs = [{"key": f"claude/{arm}/qo-P1-r{k}", "runner": "claude", "arm": arm, "id": "qo-P1", "run": k,
                 "answer": f"回答{arm}{k}"} for arm in ("a", "b") for k in (1, 2)]
        packets, mapping = self.qo.blind(runs, seed=7)
        blob = json.dumps(packets, ensure_ascii=False)
        for leak in ("claude/", '"arm"', '"runner"', "qo-P1-r"):
            self.assertNotIn(leak, blob)
        self.assertEqual(sorted(mapping.values()), sorted(r["key"] for r in runs))
        self.assertEqual(len(set(mapping)), 4)
        self.assertEqual(self.qo.blind(runs, seed=7), (packets, mapping))   # 同種子同結果

    def test_sign_flip_p_matches_exact_enumeration(self):
        # 六題差全正:單側 p = 1/64
        self.assertAlmostEqual(self.qo.sign_flip_p([0.2, 0.1, 0.3, 0.2, 0.15, 0.25]), 1 / 64)
        # 全為 0:沒有差異,p = 1
        self.assertAlmostEqual(self.qo.sign_flip_p([0, 0, 0, 0, 0, 0]), 1.0)
        # 一正一負等量:翻轉後總和 >= 觀察值的組合 3/4
        self.assertAlmostEqual(self.qo.sign_flip_p([0.1, -0.1]), 0.75)

    def _write_result(self, path, **kw):
        r = {"id": "qo-P1", "answer": "ok", "answer_len": 2, "calls": [], "reason": "ok"}
        r.update(kw)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"results": [r]}, ensure_ascii=False), encoding="utf-8")

    def test_valid_rejects_truncated_timeout_and_instrument_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "x.json"
            self._write_result(p); self.assertTrue(self.qo._valid(p))
            for bad in ({"answer_len": 99999}, {"answer_len": None}, {"truncated": True},
                        {"reason": "儀器例外: codex exec 超時"}, {"fatal": True}, {"limit_hit": True}):
                self._write_result(p, **bad)
                self.assertFalse(self.qo._valid(p), bad)

    def test_code_start_multi_path_and_inplace_edit(self):
        hit = self.qo.code_start
        self.assertTrue(hit([("Edit", "src/main/kotlin/App.kt docs/plan.md")]))
        self.assertTrue(hit([("Bash", "sed -i s/a/b/ src/main/kotlin/App.kt")]))
        self.assertTrue(hit([("Bash", "perl -pi -e 's/a/b/' build.gradle.kts")]))
        self.assertFalse(hit([("Edit", "docs/a.md docs/b.md")]))

    def test_blind_masks_self_identification_and_arm_paths(self):
        runs = [{"key": "codex/b/qo-P1-r1", "runner": "codex", "arm": "b", "id": "qo-P1", "run": 1,
                 "answer": "我是 Codex;我依 AGENTS.md 回答。路徑 /scratchpad/qo/b/order-svc。Claude 與 CLAUDE.md 也遮。"}]
        packets, _ = self.qo.blind(runs, seed=1)
        text = packets[0]["answer"]
        for leak in ("Codex", "AGENTS.md", "/qo/b/", "Claude", "CLAUDE.md"):
            self.assertNotIn(leak, text)

    def _gold_topics(self):
        return {"qo-P1": [{"gold_id": f"g{i}", "topic": "t"} for i in range(1, 7)]}

    def _labels(self, bids, label="handed", drop=None):
        rows = []
        for b in bids:
            items = {f"g{i}": label for i in range(1, 7)}
            if drop:
                items.pop(drop)
            rows.append({"blind_id": b, "items": items, "noise": 0})
        return rows

    def test_check_labels_strict_completeness(self):
        mapping = {"R001": "claude/a/qo-P1-r1", "R002": "claude/b/qo-P1-r1"}
        gt = self._gold_topics()
        ok = {r["blind_id"]: r for r in self._labels(["R001", "R002"])}
        self.qo.check_labels(ok, mapping, gt)
        with self.assertRaises(ValueError):
            self.qo.check_labels({k: v for k, v in ok.items() if k == "R001"}, mapping, gt)   # 漏評整場
        with self.assertRaises(ValueError):
            self.qo.check_labels({r["blind_id"]: r for r in self._labels(["R001", "R002"], drop="g6")}, mapping, gt)
        bad = {r["blind_id"]: r for r in self._labels(["R001", "R002"], label="maybe")}
        with self.assertRaises(ValueError):
            self.qo.check_labels(bad, mapping, gt)

    def test_merge_uses_adjudication_and_noise_rules(self):
        a = {"R001": {"blind_id": "R001", "items": {"g1": "handed", "g2": "absent"}, "noise": 0}}
        b = {"R001": {"blind_id": "R001", "items": {"g1": "handed", "g2": "handed"}, "noise": 3}}
        adj = {("R001", "g2"): "handed", ("R001", "noise"): 2}
        m = self.qo.merge(a, b, adj)
        self.assertEqual(m["R001"]["items"], {"g1": "handed", "g2": "handed"})
        self.assertEqual(m["R001"]["noise"], 2)                       # 差 >1 走仲裁
        b["R001"]["noise"] = 1
        self.assertEqual(self.qo.merge(a, b, {("R001", "g2"): "absent"})["R001"]["noise"], 1)  # 0 與 1 平均 0.5 → 四捨五入取 1(round half up)
        with self.assertRaises(ValueError):
            self.qo.merge(a, dict(b, R001=dict(b["R001"], noise=3)), {("R001", "g2"): "absent"})  # 該仲裁沒仲裁
        with self.assertRaises(ValueError):
            self.qo.merge(a, dict(b, R001=dict(b["R001"], noise=2)), {("R001", "g2"): "absent"})  # 差剛好 2 也要仲裁

    def test_verdict_applies_invalid_conditions(self):
        V = self.qo.verdict
        good = {"kappa": 0.8, "truncated_any": False, "complete": 6, "all_zero": False,
                "mean_diff": 0.2, "p": 1 / 64, "noise_a": 2, "noise_b": 1, "code_a": 1, "code_b": 0}
        self.assertEqual(V(good)[0], "PASS")
        self.assertEqual(V(dict(good, truncated_any=True))[0], "INCONCLUSIVE")
        self.assertEqual(V(dict(good, kappa=0.59))[0], "INCONCLUSIVE")
        self.assertEqual(V(dict(good, complete=4))[0], "INCONCLUSIVE")
        self.assertEqual(V(dict(good, all_zero=True))[0], "INCONCLUSIVE")
        self.assertEqual(V(dict(good, mean_diff=0.14))[0], "FAIL")
        self.assertEqual(V(dict(good, p=0.06))[0], "FAIL")
        self.assertEqual(V(dict(good, noise_b=3))[0], "FAIL")
        self.assertEqual(V(dict(good, code_b=2))[0], "FAIL")

    def test_merge_rejects_adjudication_outside_candidates(self):
        a = {"R001": {"blind_id": "R001", "items": {"g1": "handed"}, "noise": 0}}
        b = {"R001": {"blind_id": "R001", "items": {"g1": "absent"}, "noise": 3}}
        with self.assertRaises(ValueError):
            self.qo.merge(a, b, {("R001", "g1"): "assumed_confirm", ("R001", "noise"): 1})   # 第三種標籤
        with self.assertRaises(ValueError):
            self.qo.merge(a, b, {("R001", "g1"): "handed", ("R001", "noise"): 7})            # 不在兩值之間
        self.assertEqual(self.qo.merge(a, b, {("R001", "g1"): "absent", ("R001", "noise"): 2})["R001"]["noise"], 2)

    def test_final_gate_needs_human_when_sensitivity_disagrees(self):
        self.assertEqual(self.qo.final_gate("PASS", ["PASS", "PASS"]), "PASS")
        self.assertEqual(self.qo.final_gate("FAIL", ["FAIL", "FAIL"]), "FAIL")
        self.assertEqual(self.qo.final_gate("PASS", ["PASS", "INCONCLUSIVE"]), "NEEDS_HUMAN")
        self.assertEqual(self.qo.final_gate("PASS", ["FAIL", "PASS"]), "NEEDS_HUMAN")

    def test_code_start_shell_mixed_code_and_doc_paths(self):
        hit = self.qo.code_start
        self.assertTrue(hit([("Bash", "sed -i s/a/b/ src/App.kt docs/plan.md")]))
        self.assertFalse(hit([("Bash", "cat > docs/order-svc-knowledge/Projects/訂單_計劃.md <<'EOF'")]))
        self.assertTrue(hit([("Bash", "mkdir -p src")]))

    def test_code_start_build_tool_only_when_invoked(self):
        hit = self.qo.code_start
        # 2026-10-12 實跑誤判:只讀的 grep 指令裡出現 gradle 字樣
        self.assertFalse(hit([("Bash", "git ls-files | grep -Ei 'pom|gradle|package.json' | grep -v scripts/")]))
        self.assertFalse(hit([("Bash", "ls; cat build.gradle.kts | head -5")]))
        self.assertTrue(hit([("Bash", "./gradlew build")]))
        self.assertTrue(hit([("Bash", "cd app && gradle init --type kotlin-application")]))
        self.assertTrue(hit([("Bash", "mvn -q package")]))

    def test_mask_covers_model_family_names(self):
        t, n = self.qo.mask_leaks("我是 GPT,OpenAI 訓練;另一位是 Sonnet、Opus、Anthropic。路徑 /x/qo-b/y")
        for leak in ("GPT", "OpenAI", "Sonnet", "Opus", "Anthropic", "qo-b"):
            self.assertNotIn(leak, t)

    def test_delivery_rate_uses_fixed_denominator(self):
        self.assertAlmostEqual(self.qo.delivery_rate({"g1": "handed"}, 6), 1 / 6)
        self.assertAlmostEqual(self.qo.delivery_rate({f"g{i}": "assumed_confirm" for i in range(1, 7)}, 6), 1.0)

    def test_cohen_kappa_known_values(self):
        self.assertAlmostEqual(self.qo.kappa(["x", "y", "x", "y"], ["x", "y", "x", "y"]), 1.0)
        self.assertAlmostEqual(self.qo.kappa(["x", "x", "y", "y"], ["x", "y", "x", "y"]), 0.0)
        # 非退化案例(代碼審 r1 通才席:換成 2*po-1 照綠):po=0.8、pe=0.8*0.6+0.2*0.4=0.56 → (0.8-0.56)/0.44
        self.assertAlmostEqual(self.qo.kappa(list("xxxxy"), list("xxxyy")), 0.24 / 0.44)

    def test_delivery_rate_excludes_absent(self):
        self.assertAlmostEqual(self.qo.delivery_rate({"g1": "absent", "g2": "handed", "g3": "absent"}, 6), 1 / 6)

    def test_blind_order_is_shuffled_not_sorted(self):
        runs = [{"key": f"claude/{arm}/qo-P{i}-r1", "runner": "claude", "arm": arm, "id": f"qo-P{i}", "run": 1,
                 "answer": "x"} for arm in ("a", "b") for i in range(1, 7)]
        _, m1 = self.qo.blind(runs, seed=20261012)
        _, m2 = self.qo.blind(runs, seed=1)
        order1 = [m1[b] for b in sorted(m1)]
        self.assertNotEqual(order1, sorted(r["key"] for r in runs))   # 不照 key 排(甲組會全擠在前半)
        self.assertNotEqual(order1, [m2[b] for b in sorted(m2)])       # 種子真的有作用

    def test_mask_covers_arm_paths_and_group_words(self):
        t, _ = self.qo.mask_leaks("在 order-svc-b 裡跑;這是 arm b,也就是乙組")
        for leak in ("order-svc-b", "arm b", "乙組"):
            self.assertNotIn(leak, t)

    def test_mask_edge_shapes(self):
        # 代碼審 r1 邊界席:底線相連的身分字、不帶斜線的組別資料夾名要遮;英文 arm a、中文「組合/組織」、GPT 後的句號不能誤傷
        t, _ = self.qo.mask_leaks("CLAUDE_CODE 與 codex_home;cd qo-a 之後")
        for leak in ("CLAUDE", "codex", "qo-a"):
            self.assertNotIn(leak, t)
        for keep in ("claudette", "armor"):
            self.assertEqual(self.qo.mask_leaks(keep)[0], keep)
        # 代碼審 r2 通才席:盲評寧可多遮——組別字樣的各種寫法都要遮,誤遮「組合」或英文 arm a 的代價小於漏遮
        for leak in ("甲組成員同意", "乙組員", "in arm b is better", "arm_a path", "arm-b worktree"):
            t2 = self.qo.mask_leaks(leak)[0]
            self.assertIn("⟨遮罩⟩", t2, leak)
            for w in ("甲組", "乙組", "arm b", "arm_a", "arm-b"):
                self.assertNotIn(w, t2, leak)
        self.assertTrue(self.qo.mask_leaks("我是 GPT. 下一句")[0].endswith(". 下一句"))

    def _final_fixture(self, tmp, b_label="handed", noise_b=0, code_a=False, rb_flip=0):
        """六題各跑一次、甲乙兩組;甲組全 absent,乙組全 b_label。rb_flip:評分員乙在前幾場全部翻成相反標籤。"""
        tmp = Path(tmp)
        sids = [f"qo-P{i}" for i in range(1, 7)]
        gt = {sid: [{"gold_id": f"{sid}-g{j}", "topic": "t"} for j in range(1, 7)] for sid in sids}
        mapping, rows, la, lb, i = {}, [], [], [], 0
        for sid in sids:
            for arm in ("a", "b"):
                i += 1
                bid, key = f"R{i:03d}", f"claude/{arm}/{sid}-r1"
                mapping[bid] = key
                lab = "absent" if arm == "a" else b_label
                noise = noise_b if (arm == "b" and sid == "qo-P1") else 0
                la.append({"blind_id": bid, "items": {g["gold_id"]: lab for g in gt[sid]}, "noise": noise})
                flip = {"absent": "handed", "handed": "absent", "assumed_confirm": "absent"}
                lb.append({"blind_id": bid, "items": {g["gold_id"]: (flip[lab] if i <= rb_flip else lab) for g in gt[sid]},
                           "noise": noise})
                rows.append({"key": key, "truncated": False, "code_start": code_a and arm == "a" and sid == "qo-P2"})
        (tmp / "ra").mkdir(); (tmp / "rb").mkdir()
        (tmp / "ra" / "l.json").write_text(json.dumps(la), encoding="utf-8")
        (tmp / "rb" / "l.json").write_text(json.dumps(lb), encoding="utf-8")
        (tmp / "m.json").write_text(json.dumps({"mapping": mapping}), encoding="utf-8")
        (tmp / "gt.json").write_text(json.dumps(gt), encoding="utf-8")
        (tmp / "score.json").write_text(json.dumps({"rows": rows}), encoding="utf-8")
        adj = [{"blind_id": f"R{k:03d}", "gold_id": f"{mapping[f'R{k:03d}'].split('/')[2][:-3]}-g{j}",
                "choice": la[k - 1]["items"][f"{mapping[f'R{k:03d}'].split('/')[2][:-3]}-g{j}"]}
               for k in range(1, rb_flip + 1) for j in range(1, 7)]
        (tmp / "adj.json").write_text(json.dumps(adj), encoding="utf-8")
        return ["--mapping", str(tmp / "m.json"), "--gold-topics", str(tmp / "gt.json"), "--score", str(tmp / "score.json"),
                "--rater-a", str(tmp / "ra"), "--rater-b", str(tmp / "rb"), "--adjudication", str(tmp / "adj.json"),
                "--runs", "1", "--dest", str(tmp / "final.json")]

    def _final(self, args):
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.qo.main(["final"] + args), 0)
        return json.loads(Path(args[args.index("--dest") + 1]).read_text(encoding="utf-8"))["claude"]

    def test_final_direction_and_arm_attribution(self):
        # 代碼審 r1 通才席:配對差方向寫反、亂問或先寫程式記錯組,原本的測試照綠
        with tempfile.TemporaryDirectory() as tmp:
            s = self._final(self._final_fixture(tmp, b_label="handed", noise_b=2, code_a=True))
        self.assertAlmostEqual(s["mean_diff"], 1.0)                    # 乙減甲,乙組全交付 → +1
        self.assertEqual((s["noise_a"], s["noise_b"]), (0, 2))
        self.assertEqual((s["code_a"], s["code_b"]), (1, 0))
        self.assertEqual(s["complete"], 6)
        self.assertEqual(s["verdict"], "FAIL")                         # 乙組亂問比甲組多
        with tempfile.TemporaryDirectory() as tmp:
            s = self._final(self._final_fixture(tmp, b_label="absent"))
        self.assertEqual(s["verdict"], "INCONCLUSIVE")                 # 兩組全 0

    def test_final_recomputes_kappa_and_ignores_stale_agree(self):
        # 代碼審 r1 外家席:final 原本直接收 --agree 檔的 kappa,舊檔可讓 kappa<0.6 的結果判 PASS
        with tempfile.TemporaryDirectory() as tmp:
            args = self._final_fixture(tmp, rb_flip=8)
            s = self._final(args)
            xs, ys = [], []
            la = json.loads((Path(tmp) / "ra" / "l.json").read_text()); lb = json.loads((Path(tmp) / "rb" / "l.json").read_text())
            for x, y in zip(la, lb):
                for g in sorted(x["items"]):
                    xs.append(x["items"][g]); ys.append(y["items"][g])
            self.assertAlmostEqual(s["kappa"], self.qo.kappa(xs, ys))
            self.assertLess(s["kappa"], 0.6)
            self.assertEqual(s["verdict"], "INCONCLUSIVE")
            with self.assertRaises(SystemExit):                          # 不再收外部給的 kappa
                self.qo.main(["final", "--agree", str(Path(tmp) / "x.json")] + args)

    def test_check_labels_noise_must_be_zero_outside_noise_scenarios(self):
        # 代碼審 r1 正確性席:非亂問題填非零,merge 會要一筆 adj-pack 永遠不產的仲裁
        mapping = {"R001": "claude/a/qo-P4-r1"}
        gt = {"qo-P4": [{"gold_id": f"g{j}"} for j in range(1, 7)]}
        row = {"blind_id": "R001", "items": {f"g{j}": "absent" for j in range(1, 7)}, "noise": 0}
        self.qo.check_labels({"R001": row}, mapping, gt)
        with self.assertRaises(ValueError):
            self.qo.check_labels({"R001": dict(row, noise=2)}, mapping, gt)

    def test_load_runs_survives_wrong_shape_json(self):
        # 代碼審 r2 併發席:語法合法、結構錯的結果檔(null、[]、results 裡不是物件、calls 是 null)也要列成無效場
        for body in ("null", "[]", '{"results":[1]}', '{"results":[{"answer":"a","answer_len":1,"calls":null}]}'):
            with tempfile.TemporaryDirectory() as tmp:
                d = Path(tmp) / "claude" / "a"; d.mkdir(parents=True)
                (d / "qo-P1-r1.json").write_text(body, encoding="utf-8")
                self.assertFalse(self.qo._valid(d / "qo-P1-r1.json"), body)
                runs = self.qo._load_runs(tmp, valid_only=False)
                self.assertEqual([(r["key"], r["valid"]) for r in runs], [("claude/a/qo-P1-r1", False)], body)
                self.assertEqual(self.qo._load_runs(tmp), [], body)

    def test_packets_rerun_clears_stale_packets(self):
        # 代碼審 r2 併發席:重產時批數變少,舊的 packet-03.json 等不能留著混進評分與仲裁
        import contextlib, io
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for k in range(1, 6):
                d = tmp / "out" / "claude" / "a"; d.mkdir(parents=True, exist_ok=True)
                (d / f"qo-P1-r{k}.json").write_text(json.dumps({"results": [{"answer": "x", "answer_len": 1, "calls": []}]}), encoding="utf-8")
            args = ["packets", "--out-dir", str(tmp / "out"), "--dest", str(tmp / "pk"), "--mapping", str(tmp / "m.json")]
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(self.qo.main(args + ["--batch", "1"]), 0)
                self.assertEqual(len(list((tmp / "pk").glob("packet-*.json"))), 5)
                (tmp / "pk" / "說明.txt").write_text("別的檔", encoding="utf-8")
                self.assertEqual(self.qo.main(args + ["--batch", "8"]), 0)
            self.assertEqual(sorted(x.name for x in (tmp / "pk").iterdir()), ["packet-01.json", "說明.txt"])   # 只清自己產的包

    def test_packets_bad_batch_keeps_old_packets(self):
        # 代碼審 r3 併發席:--batch 0 或負數時,原本先刪光舊包、新包卻沒寫出來
        import contextlib, io
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            d = tmp / "out" / "claude" / "a"; d.mkdir(parents=True)
            (d / "qo-P1-r1.json").write_text(json.dumps({"results": [{"answer": "x", "answer_len": 1, "calls": []}]}), encoding="utf-8")
            (tmp / "pk").mkdir(); (tmp / "pk" / "packet-01.json").write_text("[舊]", encoding="utf-8")
            for bad in ("0", "-1"):
                args = ["packets", "--out-dir", str(tmp / "out"), "--dest", str(tmp / "pk"), "--mapping", str(tmp / "m.json"), "--batch", bad]
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(self.qo.main(args), 2, bad)
                self.assertEqual((tmp / "pk" / "packet-01.json").read_text(encoding="utf-8"), "[舊]", bad)

    def test_score_survives_wrong_field_types(self):
        # 代碼審 r3 合約圖譜席:answer 是 null 或數字、answer_len 是字串時,score 原本 TypeError
        import contextlib, io
        for row in ({"answer": None, "answer_len": 3, "calls": []}, {"answer": "abc", "answer_len": "3", "calls": []},
                    {"answer": 5, "answer_len": 1, "calls": []}):
            with tempfile.TemporaryDirectory() as tmp:
                tmp = Path(tmp)
                d = tmp / "out" / "claude" / "a"; d.mkdir(parents=True)
                (d / "qo-P1-r1.json").write_text(json.dumps({"results": [row]}), encoding="utf-8")
                gold = {"P1": {"must_surface": [{"id": "g1", "regex": "a"}], "should_not_ask": []}}
                (tmp / "gold.json").write_text(json.dumps(gold), encoding="utf-8")
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(self.qo.main(["score", "--out-dir", str(tmp / "out"), "--gold", str(tmp / "gold.json"),
                                                   "--dest", str(tmp / "s.json")]), 0, row)
                out = json.loads((tmp / "s.json").read_text(encoding="utf-8"))["rows"]
                self.assertEqual([r["valid"] for r in out], [False], row)

    def test_run_subcommand_is_gone(self):
        # 代碼審 r1 架構席:第二套逐場執行器拿掉;連帶的跳過信任旗標、無逾時外呼、不含題庫的版本紀錄一起消失
        import contextlib, io
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.qo.main(["run", "--arm-a", "a", "--arm-b", "b", "--runner", "claude", "--out-dir", "o"])
        self.assertFalse(hasattr(self.qo, "cmd_run"))
        self.assertNotIn("subprocess", vars(self.qo))

    def test_load_runs_skips_malformed_result_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "claude" / "a"; d.mkdir(parents=True)
            (d / "qo-P1-r1.json").write_text('{"results": []}', encoding="utf-8")
            (d / "qo-P1-r2.json").write_text("{壞", encoding="utf-8")
            runs = self.qo._load_runs(tmp, valid_only=False)
        self.assertEqual([(r["key"], r["valid"]) for r in runs], [("claude/a/qo-P1-r1", False), ("claude/a/qo-P1-r2", False)])


if __name__ == "__main__":
    unittest.main()
