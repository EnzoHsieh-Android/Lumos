severity: major

## F1 推送掛鉤把 git status 的警告當成「簽章沒提交」
severity: major
blocking: 是
依據: repro: 抽出掛鉤的「簽名檔要跟著推」段,樁掉兩支記帳函式,在乾淨的複本上分別跑修前、修後
```
== before clean + GIT_TRACE=1
GATE anchor-baseline passed :: 簽名檔跟提交的一樣
== before clean + unreadable excludesfile
GATE anchor-baseline passed :: 簽名檔跟提交的一樣
== after clean + GIT_TRACE=1
擋下:簽名檔改過了但沒提交,這樣推上去 CI 一定紅。
BLOCK anchor-baseline :: 簽名檔改過了但沒提交
== after clean + unreadable excludesfile
擋下:簽名檔改過了但沒提交,這樣推上去 CI 一定紅。
BLOCK anchor-baseline :: 簽名檔改過了但沒提交
```
引句:「status --porcelain --untracked-files=all -- $_BASELINE 2>&1)"; then」

位置是 `scripts/hooks/pre-push:502`。

- **輸入**:工作目錄完全乾淨,但 `git status` 成功時在 stderr 印了字。例如使用者帶 `GIT_TRACE=1` 推送,或 `core.excludesFile` 指到讀不了的檔。
- **結果**:修補把 `2>/dev/null` 改成 `2>&1`,這些字進了 `_BASELINE_DIRTY`。非空就判成「改過沒提交」並擋下推送。
- **照提示做也解不開**:它叫人 `git add` 加 `git commit`,但根本沒有東西可提交。
- **影響範圍**:這段單檔模式也走,裝了掛鉤的消費專案一樣中。
- **修法**:stderr 另外收,只在離開碼非 0 時拿出來印。
- **測試缺口**:`t_tsplit_prepush_unsaved_signature` 只做了「status 失敗」的樁,沒有「成功但 stderr 有字」這一格,修後 5 過 0 紅。
- **歸因**:有證據的修復回歸。同一輸入修前通過、修後擋下,指令與輸出見上。

## F2 git status 失敗時,同一道閘同時記「擋下」與「通過」
severity: minor
blocking: 否
依據: repro: 同 F1 的抽段腳本,設定 `status.showUntrackedFiles=bogus` 讓 git status 失敗(修後)
```
BLOCK anchor-baseline :: 查不出簽名檔有沒有提交,git status 失敗
GATE anchor-baseline passed :: 簽名檔跟提交的一樣
```
引句:「pp_record_block anchor-baseline "" "查不出簽名檔有沒有提交,git status 失敗"」

位置是 `scripts/hooks/pre-push:505` 到 `:521`。失敗分支把 `_BASELINE_DIRTY` 清空,接著落進 `elif`,又記一筆 `passed`。彙總裡同一道閘會自相矛盾。推送照樣被擋。現有測試只查離開碼與「查不出簽名檔」字樣,抓不到這筆多出來的通過。

歸因:未判定。這筆雙重記錄出在修補新增的分支上;修前同一輸入我的抽段腳本帶了 `-e`,跟真掛鉤的選項不同,不能當修前證據。

## F3 掛鉤的簽章撞衝突時,多印「掛鉤是自己加的」的錯誤指示
severity: minor
blocking: 否
依據: repro: 臨時工具鏈 repo 換成一檔一份後,在 pre-push 的簽章開頭插衝突標記再跑 anchor verify
```
# 修前
  簽章 governance/anchors/scripts/hooks/pre-push 讀不懂(可能還有合併衝突標記)
# 修後
  簽章 governance/anchors/scripts/hooks/pre-push 讀不懂(可能還有合併衝突標記)
  scripts/hooks 底下多了 1 支沒登記的檔:scripts/hooks/pre-push
  掛鉤是自己加的 → 先寫進 scripts/lumos 的 ANCHOR_FILES 再核可
```
引句:「(["掛鉤是自己加的 → 先寫進 scripts/lumos 的 ANCHOR_FILES 再核可"] if extra else [])」

位置是 `scripts/lumos:48019` 附近。`live` 只收簽章讀得懂的檔,所以簽章壞掉或缺簽的既有掛鉤會被報成「沒登記」。`pre-push` 本來就在 `ANCHOR_FILES` 裡,照指示做是白做。兩條分支都改掛鉤時,簽章衝突正是預期情境。健檢那邊的「N 個不符」也會把這兩行一起算進去。修法是名冊比對改用「已列在 `_anchor_files_for` 或有簽章」。

歸因:有證據的修復回歸。兩版輸出如上。

## F4 舊清單裡沒正規化的檔名與單獨代理字元,修補仍沒擋到
severity: minor
blocking: 否
依據: repro: 在單檔清單的 anchors 塞一個怪名字並提交,接著跑 approve --per-file、verify、approve、verify(修前、修後各一次)
```
--name 'scripts//old.py' approve 0 verify 1 again 0 1
  簽章不見了:scripts//old.py(以前簽過,刪檔也要核可)
--name './scripts/old.py' approve 0 verify 1 again 0 1
  簽章不見了:./scripts/old.py(以前簽過,刪檔也要核可)
--name '\ud800' approve 1 verify 1 again 1 1
UnicodeEncodeError: 'utf-8' codec can't encode character '\ud800' in position 81: surrogates not allowed
```
引句:「gone |= {k for k in old["anchors"] if k not in present and not _anchor_name_unsafe(k)}」

位置是 `scripts/lumos:47954`。

- **`//` 或 `./` 開頭**:寫檔時路徑被收掉多餘部分,讀回來的名字對不上。核可回報成功,驗簽一直紅,重簽也一樣,要等舊版本移出比對範圍。
- **單獨代理字元**:核可直接噴 traceback,因為 `_anchor_approve_split_cmd` 只接 `SuitePartsError` 與 `OSError`。

這兩種都要有人手改清單檔才會出現。歸因:有證據的原有漏查,修前、修後結果相同。

## F5 歷史重演在分檔模式下,把入口的改動算到某個分檔頭上
severity: minor
blocking: 否
依據: repro: 在臨時複本跑 split 並提交,呼叫 `owners("HEAD")`,再對搬前總檔的 `main()` 加一行後用 `cut` 比對
```
✓ 8412 個頂層單位的原文與語法樹都相同,測試 5261 支、先後相同,分在 142 個分檔
entry names 80 missing from owners 80
main() 改動算到: ['scripts/lumos_tests/test_032_enforcement_vendored.py']
```
引句:「pairs = [(u, f) for f in files for u in s.units(must("show", f"{tip}:{f}"))]」

位置是 `governance/eval/merge_replay.py:53` 到 `:55`。主線拆過之後,`owners` 只讀分檔,入口裡的 80 個名字全部查不到。`cut` 就讓它們跟著前面那個分檔,重演出的「撞在哪個分檔」會偏。下一個合併請求落地後,預設的 `--tip HEAD` 就走這條路。修法是把 `ENTRY` 一併放進 `files`。

歸因:未判定。讀修補差異,修前同樣只讀分檔,但我沒在修前版本跑這個案例。

## 修補三問

**① 原問題有沒有行為證據**。我把修後的測試檔拿去跑修前程式:

| 測試 | 修後 | 修前程式 |
|---|---|---|
| `t_tsplit_old_list_bad_names` | 5 過 0 紅 | 例外:`embedded null character in path` |
| `t_tsplit_tamper_each_blocked` | 35 過 0 紅 | 31 過 4 紅 |
| `t_tsplit_parts_force_split` | 3 過 0 紅 | 2 過 1 紅 |

壞檔名只修好測試列到的那幾型,F4 那幾型還在。

**② 正常、錯誤、相鄰路徑**。下列只在修後跑,全綠:

| 測試 | 結果 |
|---|---|
| `t_tsplit_carry_writes_checked` | 8 過 0 紅 |
| `t_tsplit_carry_leftover_markers` | 7 過 0 紅 |
| `t_tsplit_prepush_unsaved_signature` | 5 過 0 紅 |
| `t_tsplit_retired_file_has_exit` | 6 過 0 紅 |

相鄰路徑有 F1、F2、F3 三處問題。

**③ 新發現在修前、修後**。F1、F3 是修補帶進來的。F4 兩版相同。F2、F5 未判定。

**未驗範圍**:沒跑整套測試與 CI;沒完整跑一次 `merge_replay` 主程式;沒跑 `_keys_suite_select`;`_sc_judge` 在消費專案的情形只讀碼;併發類照派工不審。不能保證整體無回歸。

**要編排者處理**:我跑修前程式那三次紅測試,留下三個暫存現場。派工限定我只能刪自己那一層,所以沒動:
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-83wx_wrg`
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-6bbi64r4`
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-kp8gvuid`

我自己的 `/tmp/lumos-seat-work/code-拆測試總檔/邊界-sonnet` 已刪。

## 棧別表態

| 題目 | 判定 |
|---|---|
| py-eventloop | 不適用,認可。 |
| py-parallel | 併發類不審。 |
| py-external | 只叫本機 git,認可。 |
| py-memory | 沒找到反例。 |
| py-hotpath | 指名的 `t_tsplit_big_file_in_pieces` 存在,我只讀了它的斷言,沒跑。 |

證據包那五筆都是棧別題,沒有要判誤報的。

## 固定席

| 節點 | 判定 |
|---|---|
| Issues/code-loop守衛main-direct盲區 | 不影響。修補沒動推主線的代碼審守衛段。 |
| Systems/anchor-integrity | 有影響。F1 會誤擋乾淨的推送,F3 給錯指示,F4 是舊清單處理的缺口。防竄改本身:分檔資料夾觸發一檔一份、掛鉤名冊兩項比修前嚴,有上表的紅綠證據。 |
| Systems/lumos-cli-lifecycle | 不影響。修補沒碰 re-inject 與 sentinel 那段。 |
| Systems/測試執行器 | 不影響。`_keys_suite_select` 改用主程式的收檔規則,遇到不認得的檔會丟例外,載入器本來也會停。這條只讀碼。 |
| Systems/bound-tests-gate | 不影響。修補沒動 `code-loop check` 的合約測試判定。 |
| Systems/guard-kill | 不影響。兩條合約講離開碼優先序與 `--json` 輸出,修補沒碰 guard kill。 |
| Systems/lumos-cli-read | 不影響。修補沒碰 search 的濾網。 |
| Systems/pitfalls-code-loop | 不影響。分級規則沒改;`_sc_judge` 把分檔算成裁判檔,只會更嚴。 |
| 只列名的其餘節點 | 不影響。修補的程式改動集中在簽章、掛鉤簽章段、切檔與重演工具,沒改到它們描述的行為。這一組是依改動範圍判的,沒逐篇讀。 |

**殘留**:沒有新增。`governance/residual-index.json` 在 `837ae93..646ff807` 之間沒有變動。快照裡新增的帳本列,閘名只有 anchor、anchor-approve、code-loop、design-loop、spec-gate,沒有 residual-ask。因此沒有「換編號重問」或「第二個代理」要核對。

最高嚴重度:major(F1)。
