severity: major

### F1 讀主線版平台設定失敗時的擋下,沒有任何考題
severity: major
blocking: 是
file: `scripts/lumos:118135`
引句:「S18 清單那次 git 逾時 → 擋(算環境問題)」
依據: repro: 行程內把 `_ChoicePushRun.declared` 的 `if failed or tst == "git-failed":` 與 `if st == "git-failed":` 改成 `if False:`,第三行拿掉 `or ref is None`,再直接呼叫考題函式(沒有走 `-k`)
```
t_choice_declaration_removed_blocks PASS 4 FAIL 0
t_choice_environment_problem_blocks PASS 27 FAIL 0
t_choice_tiny_timeouts_still_block PASS 4 FAIL 0
t_choice_pass_precheck_same_verdict PASS 3 FAIL 0
```
- **輸入與路徑:** 被推版本拿掉了平台宣告,而讀主線版設定時 git 失敗或逾時。
- **壞在哪:** 第 118135 行的擋下一旦被改壞,`told` 是空集合,`gone` 也就是空的,那些檔記成「不用查」並放行。這正是 S7 要擋的情形。
- **考題缺口:** S18 的考題在更早的「列清單」那一步就擋下了,走不到這裡。被推版本讀不懂、又沒有主線(`ref is None`)的分支同樣沒有案例。

### F2 掛鉤「連問都問不成就看檔名擋」的後備分支沒有考題
severity: major
blocking: 是
file: `scripts/hooks/pre-push:774`
引句:「"if a[0].startswith(('hook-', 'python-')) or '--choice-only' in a:\n"   # 握手、找 Python、選擇點那一問交給真的 lumos」
依據: `rule:Projects/選擇點沒查成就不放行_計劃#S11`
- **輸入與路徑:** 規格閘離開碼 2,而 `code-loop check --choice-only` 自己也壞了(離開碼不是 0、1),改到了 `.cs`。
- **壞在哪:** 把第 774 行的 `_ck_block=1` 拿掉就變成放行,考題照綠。S11 的考題一律把 `--choice-only` 轉給真的 lumos,只走得到 0 與 1。
- **查證方式:** 讀碼推演。`scripts/lumos_tests/` 裡沒有考題斷言「重裝或更新 Lumos」。`test_055_prepush_summary.py` 用到 `choice-only` 的地方只驗被訊號中斷。
- **缺的案例:** 「改到 `.cs` 要擋」與「只改文件要放行」兩面都沒有。

### F3 「略過或靠放行時不印 light」只測了沒有東西可擋的情況
severity: major
blocking: 是
file: `scripts/lumos:118421`
引句:「check(f"S15 LUMOS_SKIP_CHOICE={val} → {'印' if want else '不印'} light", rc == 0 and ("改動風險分級:light" in out) is want, f"rc={rc}\n{out}")」
依據: repro: 在 `_ChoicePushRun.close` 把末行的 `no_light=True` 改成 `no_light=False`,並把 `no_light=bool(self.waive_rows) or ` 改成 `no_light=`
```
t_choice_single_skip PASS 8 FAIL 0
t_choice_file_waiver_listed PASS 3 FAIL 0
t_choice_file_waiver_bound_to_content PASS 2 FAIL 0
t_choice_ledger_per_language PASS 5 FAIL 0
```
- **輸入與路徑:** 低風險、全靠人驗的計劃,改到程式檔。一種是本來會擋、用 `LUMOS_SKIP_CHOICE=1` 略過(第 118421 行);另一種是有檔靠逐檔放行(第 118417 行)。
- **壞在哪:** 改壞後會印 light,掛鉤跟著把本機測試範圍降小。
- **考題缺口:** S15 的 light 案例用只改 README 的 repo,`self.bad` 一定是空的,只驗到環境變數那一個條件。

### F4 「推送時印出設定已無效」的接線沒有考題
severity: major
blocking: 是
file: `scripts/lumos:20489`
引句:「check("推送時逐個點名已無效", len(notice) == len(names) and all(any(n + ":" in x and "已無效" in x for x in notice) for n in names), str(notice[:3]))」
依據: repro: 把 `_spec_gate_push_check` 開頭的 `for ln in _env_test_only_notice(P): print(ln)` 整段刪掉
```
t_test_only_env_ignored_outside_runner PASS 6 FAIL 0
```
- **輸入與路徑:** 使用者環境裡留著 `LUMOS_CHOICE_SINCE`,然後推送。
- **壞在哪:** S16 要求推送時印出它已無效和新的出路。考題只直接呼叫 `_env_test_only_notice`,沒有經過推送入口。刪掉接線後使用者什麼都看不到,`scripts/lumos_tests/` 裡也沒有別的考題斷言這句。

### F5 掃原始碼的登記表考題看不到多種常見的讀環境寫法
severity: major
blocking: 是
file: `scripts/lumos_tests/test_choice_checked.py:83`
引句:「return isinstance(n, ast.Attribute) and n.attr == "environ" or isinstance(n, ast.Name) and n.id == "environ"」
依據: repro: 把下列每一行種進主程式開頭那一段的函式裡,呼叫 `_ckd_env_scan`;最後一列是以 `where="pre-push"` 掃 bash 文字
```
e = os.environ; e.get("LUMOS_TTY")       -> []
"LUMOS_TTY" in os.environ                -> []
os.environ.pop("LUMOS_TTY", None)        -> []
dict(os.environ).get("LUMOS_TTY")        -> []
os.environ.copy()["LUMOS_TTY"]           -> []
{**os.environ}.get(n)                    -> []
掛鉤裡 "${LUMOS_TTY:-}"、$LUMOS_CHOICE_SINCE -> []
```
- **壞在哪:** S21 要求「直接讀一個測試用設定」或「在列名以外用變數名讀環境」要紅。上面這些寫法,只要名字已經登記,就全部照綠。
- **掛鉤那一半:** 掛鉤只查名字有沒有登記,bash 直接讀測試用設定也不會紅。
- **後果:** 之後任何人用這幾種寫法讀生效日,等於重開一個沒有留帳的出口。

### F6 S20 的舊說法檢查沒掃主程式,檔名含引號的分支也沒有案例
severity: minor
blocking: 否
file: `scripts/lumos_tests/test_choice_checked.py:933`
引句:「hit = [ln.strip()[:200] for ln in text.split("\n") if "選擇點" in ln and old.search(ln) and "推送" in ln]」
依據: `rule:Projects/選擇點沒查成就不放行_計劃#S20`
- **S20:** 考題說明寫「主程式的提示字串與四份技能說明」,但「只提醒」舊說法的迴圈只跑四份文件。它還要求同一行同時有「選擇點」和「推送」,換行寫的舊說法抓不到。
- **S10:** 條款寫「檔名、換行、指標有問題」,考題只有大小寫、單獨 CR、大檔指標,沒有檔名含引號或控制字元的案例。

### 固定席與證據包
- **`code-loop守衛main-direct盲區`、`bound-tests-gate`、`lumos-cli-lifecycle`、`lumos-cli-read`、`guard-kill`:** 我這包是考題和簽章檔,沒看到它改動這些節點宣稱的行為。掛鉤相關的缺口只有 F2,屬於考題沒蓋到,不是合約被改壞。
- **`測試假綠形態`:** F1 與 F3 正是它說的「現場走不到被測分支」。S18 和 S15 各有一條沒有走到要守的那一支。
- **`測試執行器`、`pitfalls-code-loop` 與其餘只列名的節點:** 從考題包看沒有影響。考題依賴執行器的隔離(`gctl-run-`),S16 有正反兩面。
- **新增殘留:** 沒有新增。`git diff` 對 `governance/residual-index.json` 與 `docs/.governance-log.jsonl` 在這個範圍是空的,所以也沒有換編號或改字重問的問答。
- **證據 `Ecb762a4d1c3a`(`scripts/lumos:49069`,資源):** `os.open` 的 fd 交給呼叫端,這次只改了讀環境的方式,判不影響。S17 有執行器內外兩面的案例。

實驗是在行程內改壞函式、直接呼叫考題函式,沒有跑 `-k` 或整套測試,所以舊考題裡只靠讀碼和搜尋確認。臨時目錄 `/tmp/lumos-seat-work/code-選擇點沒查成就不放行/考題-sonnet` 已刪。

最高等級:major
