severity: minor

我逐 hunk 讀完整份 diff,也追了呼叫端。大部分機制我沒找到會做出錯行為的洞,只有下面四條 minor。

**1. `--out` 檔名超長時失敗訊息變得誤導,spec-freeze 還會先建出懸空提交**
severity: minor
blocking: 否
引句:「        except OSError as e:
            if e.errno == errno.ENAMETOOLONG:
                return True, None」
- 位置:`scripts/lumos` 的 `_repo_walk_lstat`,下游是 `_evidence_pack_out_check` 和 `_spec_freeze_out_ok`。
- 輸入:`--out governance/review-reports/x/<300 個 a>.json`。
- 走法:ENAMETOOLONG 現在被當成「不存在」,所以 `_spec_freeze_out_path` 回傳路徑,不再回 None。
- evidence-pack:接著 `os.lstat(outp)` 又丟 ENAMETOOLONG。`_evidence_pack_out_check` 只接 FileNotFoundError,例外一路冒到 `cmd_evidence_pack`。
- spec-freeze:先建出懸空提交,最後才說「寫不進去」。
- 重現(我在臨時 clone 實跑):
  - 修補後的 evidence-pack 印「內部錯誤(OSError)」,`{"pack_fail": "internal"}`。
  - 修補前(56bc14706)印 `out_outside_repo`,雖然原因句本身不準,但是在掃描前就擋掉。
  - spec-freeze 修補後印 `out_conflict`「寫不進去」,修補前是 `out_outside_repo`。
- 兩邊都是 fail-safe,沒有寫壞資料,所以只是 minor。修法:`_evidence_pack_out_check` 的 try 改接 `OSError` 並回 `out_conflict` 或 `out_outside_repo`。

**2. 證據包把「部分沒掃」記成「有檢查」,跟「沒掃不寫成乾淨」衝突(⚠ 規格內的取捨)**
severity: minor
blocking: 否
引句:「    detail = "沒有要掃的提交" if status == "nothing" else f"掃完,{len(items)} 筆命中"」
- 位置:`_evidence_secret_source`。
- 輸入:範圍內只有合併提交,或有 UTF-16、含 NUL、太大的檔。
- 走法:人讀輸出會另外印出這些沒掃到的內容(`merge_line`、`tails`)。`--json` 只給 `scanned` 或 `nothing`,證據包一律記 `checked`。
- 結果:審查員看到「沒有要掃的提交」或「掃完,0 筆命中」,其實合併解衝突的內容和那幾種檔都沒掃。程式碼註解承認 `--json` 只有狀態。
- 規格 S18 只要求其餘六種狀態記沒檢查,所以這是缺口而不是違規。

**3. 計劃文件沒跟上程式,內部矛盾**
severity: minor
blocking: 否
引句:「   - ②密鑰掃描:呼叫 `secret-scan --json`(〈範圍〉6,另開分支接;第一個分支的證據包沒有這個來源)。」
- 位置:`Projects/證據包產生與派工注入_計劃.md` 的〈範圍〉3。
- 這一項沒改,範圍 6 卻已改成「實作完成」。
- 同一節的 ① 還寫「用 `_lint_wt_begin(handler=False)`/`_lint_wt_end` 借登記表」,但程式已改成 `_choice_shard_hold_lint_reg`。
- 範圍 7 還寫「讀法照 `_note_lint_config` 的形狀」,沒提改讀分岔點。
- 都是接手的人讀了會被誤導,不會讓程式出錯。

**4. 開關說明「合進主線才生效」不精確**
severity: minor
blocking: 否
引句:「開關讀的是派工範圍起點(跟主線的分岔點)那一版,要先合進主線才生效;被審分支自己改不算。」
- 位置:`Systems/證據包.md` 的「怎麼用」第 3 點。
- 輸入:分支在主線把 `evidence_pack.gate` 改成 off 之前就分出去,而且沒有合進主線的新提交。
- 走法:`_dispatch_lens_evidence` 讀的是 `parts[0]`,也就是舊的 merge-base,那一版沒有 off。
- 結果:主線已經是 off,這個分支仍會附證據包段,直到分支合進主線、merge-base 往前移。
- 另外:`_evidence_pack_config` 的 docstring 和 `Issues` 第 8 項寫「行為差異:`.lumos` 是捷徑時改成當 on 不警告」,這點有記。

**pitfalls manifest(1 條,併發 / `global _SS_QUIET`):誤報,而且併發在這個 repo 判範圍外**
- `_ss_json_run` 進入時先存舊值、`finally` 一定還原,重入也安全。
- 證據包在同一個程序裡循序呼叫,`_ss_touched` 的 Timer 執行緒只呼叫 `_kill_proc_group`,不碰這個旗標。
- 我也找了 `_gate_event_or_warn` 的呼叫點:`_ss_record`、`_ss_record_unchecked`、`_ss_record_passed` 三個出口都有看旗標,沒有漏掉的寫帳路徑。

**圖譜固定席:這次沒附固定席節點(鏡頭計算超時)。我改為對照 diff 裡牽連到的節點,逐條判:**
- `Systems/secret-scan`:新增的兩條 WHY 和程式一致。`_SS_QUIET` 在 `_ss_say`、`_ss_say_head`、`_ss_record*`、`_ss_state_save` 都有檢查。用法錯回 2 且不印物件,我看過 `_ss_json_run` 和 `_ss_main` 的 2 出口,對得上。八種狀態我逐一對過程式的拋出點。
  - `_SsUnchecked.kind` 預設 error。
  - `_SsNotScanned` 的 timed_out 或 slow 對映 timeout。
  - off 與 skipped-env 的設定點也都在。
  - 不影響既有行為。
- `Systems/證據包`:
  - 去重鍵加指紋,同六欄的兩筆編號會得到 `-2`。讀端正規式 `-[0-9]{1,6}` 容得下。
  - 二分搜尋:我用 10 萬筆和 30 萬筆 lint 加 2000 筆密鑰量過,留下 1,048,463 與 1,048,496 位元組(≤ 1 MiB)、約 2 秒與 5 秒,密鑰 2001 筆都在,無過刪。
  - `_evidence_cut_tail` 在「放得進」之後 `st` 停在最後一次試的狀態,但呼叫端因 `len(data) <= cap` 立刻跳出,不會再讀 `st`,所以不是 bug。
  - 開關讀 base 版本:除了第 4 條,沒有其他呼叫端被弄壞(`_evidence_pack_config` 在測試檔裡沒有一參數的舊呼叫)。
- `Systems/派工鏡頭` 與 `Systems/codex-harness`:`_lens_evidence_fail_text` 現在沒登記的代碼會丟 ValueError。三個呼叫點都在 `except Exception` 內,碼表是 frozenset,「internal」有登記,所以不影響派工照常。
- `Systems/hook逾時預算` 與 `_lint_spawn`:
  - `_lint_spawn_preexec` 在子程序解除遮罩,`sigs` 是空集合且沒有 extra 時回 None,行為跟原本一樣。
  - shell 路徑現在多了 `preexec_fn`,放棄 vfork 快路徑,是效能微差。
  - 目前沒有其他執行緒在 `Popen` 當下存活,不是新的風險。
- `templates.md`:範本整行佔位,跟命令速查、`lumos-code-loop` 說明同一句,我實際搜過這三處文字一致。

最高 severity:minor
