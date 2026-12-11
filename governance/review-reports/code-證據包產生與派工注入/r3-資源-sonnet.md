severity: minor

## Findings

### F1 ⚠ 第一個 SIGINT 或 SIGHUP 理論上可能落在 Popen 的 fork 到 exec 之間，讓檢查工具變成沒登記的孤兒
severity: minor
blocking: 否
引句:「        _lint_wt_begin(handler=False)   # 借子程序登記表:檢查工具群組與 lintbase 暫存目錄都登記,中斷時 _lint_wt_end 收」
- 位置:`scripts/lumos:48328`（`_lint_spawn`）、`scripts/lumos:48350`（`_lint_spawn_mask`）。
- 機制:`_lint_spawn_mask` 只擋 SIGTERM。SIGHUP 只在 `hup_prev` 有值時才一起擋，而 `handler=False` 時 `hup_prev` 是 None。SIGINT 完全不擋。
- evidence-pack 的 `_situation_rule_signals` 會把 SIGINT 和 SIGHUP 轉成 KeyboardInterrupt。
  - 如果例外落在 `Popen._execute_child` 讀 errpipe 的 `os.read` 時，子程序已經 exec，但 `_lint_wt_register` 沒機會跑。
  - 我讀了 Python 3.14 的 `Popen` 原始碼，這條路不會殺子程序。
  - 結果是檢查工具留在自己的 session 裡，直到它自己跑完或逾時。
- 重現:未能重現。我在行程內對 `_lint_spawn` 隨機延遲送 SIGINT 或 SIGHUP，共跑約 750 輪，其中約 300 輪例外落在 Popen 回傳之前。
  - 事後用 `ps -axo pid,ppid,command` 找 `sleep 77` 孤兒，一個都沒有。窗口大約只有 fork 到 exec 的 1 到 3 毫秒。
  - 所以我只能說程式碼上有這個空窗，實際命中機率很低。
- 歸因:未判定。這兩個函式不在修補差異裡，本輪修補沒有碰它們。修前修後的行為相同（見下方修補鏡頭）。

## 對照鏡頭 1 的各條提問

**① 子程序與暫存**
- 實測:對真的跑宣告命令（`sh -c` 加 `python time.sleep(120)`，自己的 session）的 evidence-pack 送 SIGTERM 一次，以及 SIGHUP 兩次。
  - 兩次都是 rc130，`ps` 裡看不到 sleep，`.lumos` 底下只剩 `lint.json`（`lintbase-*` 已刪）。
  - 也沒有寫出證據包。
- 第二個訊號的路徑:`_evidence_pack_on_force` 會殺登記的程序群組，然後 `os._exit`。
  - 這條路會留下 `.lumos/lintbase-*` 和系統暫存區的 `lumos-lint-*.sarif`，要等一天後的 `_lint_new_clean_stale` 清。
  - 這是 `_EVIDENCE_PACK_FORCE` 的字樣明講的設計，我判定不算缺陷。
- 其他留下 `lintbase-*` 的路徑:`mkdtemp` 回傳到 `_LINT_WT_REG["work"]=work` 之間，是同類的極小空窗。
- 例外路徑:`_lint_new_tools` 的 finally 會 `rmtree`，所以例外路徑不留。
- 測試:`t_evidence_pack_sigterm_reaps` 確實驗到程序群組消失（`killpg(pg,0)`）、`lintbase-*` 消失、沒寫證據包、rc130，符合〈實作測試品質〉。
  - 它對 SIGTERM、SIGINT、SIGHUP 各跑一次，另外跑連送兩個 SIGTERM。
  - 兩次訊號那輪不驗 lintbase，因為設計上會留。

**② 時間預算**
- evidence-pack 沒有外層時限，上限是新增告警閘自己的 `budget_sec`（預設 300 秒），再加 pitfalls。文件說要放背景跑。
- 派工掛鉤的舊版退路只在「rc2 加空輸出」時重叫。
  - 新版 lumos 不會在長時間運算後才回 rc2 加空輸出（`gate=off` 時 `ev_text` 為空，直接走原路徑）。
  - 所以 `ev_at` 這個新觸發條件不會讓總時間疊加到超過 `_cap`。
  - 第一次逾時時 `r=None`，不會重叫。
- 掛鉤的退路重叫沿用原本的 `_run_tmo`，不扣已用時間。這在修補前就是如此，也不是這次新增的。
- `_cmd_dispatch_lens_impl` 在讀證據包前先設 `_t0`，讀包的耗時有從 deadline 扣掉，下限 0.5 秒。

**③ 大輸入**
- 我造了 2 萬筆 lint、2 萬筆 pitfalls、3000 筆 secret-scan 去跑 `_evidence_pack_build`:

| 輸入 | 結果大小 | 時間 | 記憶體 |
|---|---|---|---|
| ASCII 檔名 | 862 KB | 3.7 秒 | RSS 約 134 MB |
| 密鑰檔名 300 個中文字 | 1,039,244 位元組 | 約 2 到 4 秒 | 約 140 MB |
| 6 萬加 6 萬加 3000 | 412 KB | 約 8 到 13 秒 | 約 215 到 250 MB |

  - 兩萬筆那組在 1,048,576 位元組內。
- cProfile 顯示 `dump` 只被呼叫 3 次。`_evidence_cut_tail` 每次估算夠抵 `over+32` 位元組才停，估算用的是獨立序列化長度，比內嵌時小，所以不會多刪也不會迭代過多。
- 耗時隨筆數線性成長，沒看到二次方。
- 讀端最多讀 1 MB 加 1 位元組，`_lens_evidence_text` 的 other 區受 `_LENS_TEXT_MAX//2` 限制，`sec` 最多 50 筆。
- 唯一沒上限的是來源狀態列，但那份由工具自己寫，只有 4 列。

## 本案特定鏡頭:evidence-pack 開了哪些子程序

| 子程序 | 誰收 | 第一個訊號 | 第二個訊號 |
|---|---|---|---|
| 宣告的檢查命令（`_lint_spawn`，新 session） | `_lint_wt_end` 的 `_lint_wt_reap` | 例外一路往上、`_lint_wait` 等處的 `BaseException` 收掉群組、finally 收掉。實測收乾淨。 | `_evidence_pack_on_force` 殺登記表裡的群組後 `os._exit(130)`。實測 sleep 沒了。 |
| git（`_lens_git`、`subprocess.run`） | `subprocess.run` 在例外時 kill | 隨 KeyboardInterrupt 收掉 | 隨強制結束斷掉。 |
| pitfalls | 同進程呼叫，沒有子程序 | 例外往上走 | 同上。 |

## manifest 判定
- `scripts/lumos:81627` 的 `open(` 型樣其實命中 `_read_nofollow_capped` 裡的 `os.open`。判定:**誤報**。
- 理由:`os.fdopen` 失敗時有 `except BaseException: os.close(fd); raise` 收 fd，成功後由 `with fh:` 確定關閉。lstat 預先擋掉非一般檔，所以 FIFO 這類能卡住的檔進不來。
- 對應提問「檔案 handle 有沒有 with/確定 close」:有。

## 圖譜固定席（8 篇逐條答）
- `Systems/lumos-cli-read.md`（★INVARIANT★ search 濾網插在命中確認後、三路分岔前）:不影響。diff 沒有碰 search。
- `Systems/pitfalls-code-loop.md`（★RISK★）:不影響合約字面。evidence-pack 只用 `pitfalls --no-lint` 的 JSON 輸出，沒有改分級邏輯。
- `Systems/design-loop.md`（★INVARIANT★ 處置閘第五步）:不影響。diff 沒碰處置閘。`--spec` 另加一句提醒「不附證據包」，不改行為。
- `Systems/bound-tests-gate.md`:不影響。diff 沒碰 bound-tests 閘。
- `Systems/guard-kill.md`（rc 優先序、`--json` 純度）:不影響。`_situation_rule_force_exit` 只多一個選用回呼，不設時行為不變。
  - 其他呼叫端不設 `st.on_force`，用 `getattr(st,"on_force",None)` 判斷。
  - 回呼內的例外被吞掉，不擋強制結束。
- `Systems/lumos-cli-lifecycle.md`（★INVARIANT★ re-inject 只覆蓋 sentinel 之間）:不影響。diff 沒碰 re-inject。
- `Systems/測試假綠形態.md`（還原翻紅釘要配前置斷言）:不影響。S8 測試有 `★前置★` 斷言證明命令真的開起來、`lintbase` 真的存在。
- `Systems/loop-convergence-recording.md`（★RISK★）:不影響。diff 沒碰帳本。
- 「這次新增的殘留算不出來」那段:我沒有翻 `governance/residual-index.json` 與治理帳。diff 的程式包沒有改它們，所以判定未判定。

## 修補鏡頭（531d1bb → f7dc8fa）
- **修補內容**:`git diff 531d1bb..f7dc8fa -- scripts` 只改了 `scripts/lumos` 一行註解（密鑰掃描 `--json` 那句），沒有行為改動。
- **主線合併**:f7dc8fa → 1509b6b 的程式差異另有 `git diff --stat -- scripts` 結果，我只讀到前面檔案範圍，沒有逐 hunk 重審。主線那段依派工詞說明只含文件。
- **三問的答案**:
  1. 修復效果的行為證據:無。這輪沒有行為要修，所以只能答「無行為變化」。
  2. 修補處相鄰路徑:註解行不會影響任何路徑，仍成立。我在 1509b6b 實跑了 SIGTERM、SIGHUP 兩次與上述大輸入，都符合預期。
  3. 新發現（F1）的同一案例在修前修後:兩版相同，歸因「有證據的原有漏查」不成立，也沒有證據是回歸，列為未判定。
- **案例證據**:
  - claim:evidence-pack 收到 SIGTERM 時收掉檢查工具與暫存。input:測試倉宣告一條 `sleep 120` 的命令。expected:rc130、sleep 不在、`lintbase-*` 已刪、沒寫證據包。after 實測全符合。
  - before 命令:未跑。修補差異只改一行註解，不改行為，沒有修前行為可比。
  - case_source:`r3-behavior-cases.json` 列的是 G16 與 G17，那些屬於文件包，我沒有跑它們。
- **未驗範圍**:`r3-behavior-cases.json` 的 G16、G17 等案例（drift check、doctor、spec-trace）不在資源鏡頭內，未判定。

## 我這邊的失誤
- 我在實驗中用了 `pkill -x sleep`，可能順便殺掉同機其他席位的 `sleep`。
- 已用字面指令 `rm -rf /tmp/lumos-seat-work/code-證據包產生與派工注入/資源-sonnet` 刪掉自己那一層，並確認沒有 `sleep 77` 殘留。

最高嚴重度:minor
