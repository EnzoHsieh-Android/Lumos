severity: minor

先用白話講結論:這輪修補確實修好了。空窗期收到 SIGINT 或 SIGHUP 時,檢查工具程序不再變孤兒,正常路徑也沒壞。但修補本身帶進一個新副作用:被擋住的訊號遮罩現在會傳給檢查工具,連 SIGINT、SIGHUP 也一起傳。另外有三處測試守不住。

## 三問

1. **原問題的修復效果:有行為證據。** 我把測試裡的子程序腳本(`_SPAWN_WINDOW_CHILD`)拿出來,分別對修前版本 1a5a96ad 和修後版本 0cdf553f 的 `scripts/lumos` 跑。
   - 修前:SIGINT 的結果是 `RESULT ki 1 alive`,SIGHUP 是 `RESULT ki 1 alive`,SIGTERM 是 `gone`。
   - 修後:三個訊號都是 `gone`。
   - 修前版本沒有 `t_evidence_pack_spawn_window_signals` 這支測試(選到 0 個),所以修前只能用腳本直接跑。修後版本跑該測試是 6 passed。
2. **修補處的正常路徑與相鄰呼叫端:仍成立。**
   - `t_evidence_pack_sigterm_reaps`、`t_lint_new_worktree_sigterm`、`t_secret_scan_interrupt_kills_tool` 在修前、修後都全綠(24、8、3 個斷言)。
   - 相鄰路徑有一個新問題,見下面 F1。
3. **新發現的案例在修前、修後各是什麼結果:** 只有 F1 是修補造成的,修前後結果見該條。F2、F3、F4 在修前後都存在,屬於原有漏查。

## 新發現

### F1 修補讓檢查工具繼承被擋的 SIGINT、SIGHUP,工具自己的子程序收不到 SIGINT
severity: minor
blocking: 否
引句:「    for s in (signal.SIGINT, signal.SIGHUP):
        if callable(signal.getsignal(s)):
            sigs.add(s)」
- 位置:`scripts/lumos` 的 `_lint_spawn_mask`,以及 `_lint_spawn` 開程序那段。
- 失敗場景:`_lint_spawn` 的說明只寫「被擋的訊號遮罩會被子程序繼承,檢查工具因此收不到 SIGTERM」。現在擋的是 SIGINT、SIGHUP、SIGTERM 三個,而且 `_lint_spawn` 沒有在子程序開頭解除遮罩。檢查工具在內部用 SIGINT 結束自己的子程序(逾時包裝、測試執行器的中斷)時,對方收不到,會一直卡到 lumos 預算到期後用 SIGKILL 收。`_lint_spawn` 的說明沒有更新,仍只寫 SIGTERM。
- 重現:我寫了一支腳本,在工作樹模式、三個訊號處理器都是 Python 函式的情況下,用 `_lint_spawn` 開一條 shell 命令。命令內容是印出自己的遮罩,再開 `sleep 5` 並送 SIGINT。
  - 修前版本的輸出:`childmask ['SIGTERM']`、`sleep-after-SIGINT-rc -2`,sleep 被 SIGINT 結束。
  - 修後版本的輸出:`childmask ['SIGHUP', 'SIGINT', 'SIGTERM']`、`sleep-after-SIGINT-rc None`,sleep 沒死。
- 測試缺口:沒有任何測試驗開出來的工具程序遮罩是乾淨的。
- 歸因:有證據的修復回歸,兩版查證命令與結果如上。影響面只限工具自己對子程序送 SIGINT、SIGHUP 的情況,所以標 minor。

### F2 標記行缺 `#` 或 sha256 格式不對這條守衛,拿掉後測試照綠
severity: minor
blocking: 否
引句:「    if not sep or not re.fullmatch(r"[0-9a-fA-F]{64}", sha):
        return "sha_mismatch", None」
- 位置:`scripts/lumos` 的 `_lens_evidence_read`。
- 失敗場景:原因句特別寫了「少了 #<64 碼 sha256>」,但 S14 的案例只有「sha 改一碼」(長度仍是 64 碼),沒有「標記行沒有 `#`」。
- 重現:我把這兩行整段拿掉後跑 `-k t_lens_evidence_pack_missing_note`,結果 `39 passed, 0 failed`。
- 實際行為差異:拿掉守衛後,沒有 `#` 的標記行會得到 `outside`,不是 `sha_mismatch`。我另外在修後版本用真的 `dispatch-lens` 驗證,守衛在時是 `sha_mismatch`。
- 補充:63 碼 sha 的情況,即使沒有這道守衛,之後的 hexdigest 比對也會得到 `sha_mismatch`,結果相同,所以不用另外測。
- 歸因:有證據的原有漏查。修前 1a5a96ad 的 `_lens_evidence_read` 同樣沒有對應案例。

### F3 撞號尾碼只驗到 `-2`,沒驗 `-3`
severity: minor
blocking: 否
引句:「        item["id"] = base if n == 1 else f"{base}-{n}"」
- 位置:`scripts/lumos` 的 `_evidence_pack_items`。
- 失敗場景:計劃〈範圍〉1 寫「加 `-2`、`-3`」。測試只用三筆中的兩筆撞號,所以三筆以上撞號時的編號沒被驗到。
- 重現:我把這行改成 `f"{base}-2"`,跑 `-k t_evidence_pack_stable_ids` 得到 `21 passed, 0 failed`。三筆撞成同一個編號,編號會重複,後面的證據編號引用就會對錯筆。
- 歸因:有證據的原有漏查。

### F4 強制結束訊息的新字樣沒有測試守
severity: minor
blocking: 否
引句:「_EVIDENCE_PACK_FORCE = "證據包:強制結束(檢查工具群組已收掉;.lumos/lintbase-* 暫存目錄與系統暫存區的 lumos-lint-*.sarif 留給一天後的清殘骸),沒寫證據包"」
- 位置:`_EVIDENCE_PACK_FORCE` 與 `t_evidence_pack_sigterm_reaps`。
- 失敗場景:測試只驗輸出含 `強制結束`。
- 重現:我把新增的 `與系統暫存區的 lumos-lint-*.sarif` 改回舊字樣,跑 `-k t_evidence_pack` 得到 `134 passed, 0 failed`。這是 f49 修的內容,等於修補本身沒有守衛。
- 歸因:有證據的修復缺口,修前也沒有這支測試。

## 守衛類改壞驗證

下面是我在臨時 clone 裡各改壞一次的結果。

| 條款 | 改壞處 | 結果 |
|---|---|---|
| S8 空窗 | 擋訊號集合清空 SIGTERM | 紅 |
| S8 空窗 | 迴圈拿掉 SIGINT | 紅 |
| S8 空窗 | 迴圈拿掉 SIGHUP | 紅 |
| S8 強制結束 | `_evidence_pack_on_force` 改成空操作 | 紅 |
| S10 | `_evidence_arg_ok` 的 NUL 檢查拿掉 | 紅 |
| S11 | 重叫時不拿掉 `--evidence=` | 紅 |
| S14 | 檔案大小上限加 1 | 紅 |
| S14 | sha 格式守衛拿掉 | 綠(見 F2) |
| S4 | `_spec_freeze_out_ok` 守衛改成永遠過 | 紅 |
| S3 | 空範圍判斷拿掉 | 紅 |
| S1 | 撞號尾碼固定成 `-2` | 綠(見 F3) |

另外有兩個改壞是等價改法,我沒有計入。一個是把 S14 的 `st_size` 預檢拿掉,因為 `_read_nofollow_capped` 本來就另有 cap+1 判斷,結果一樣。另一個是我把 S19 的 off 判斷移到讀檔之後,但實際上它還是在 `_lens_evidence_read` 之前就回傳,行為沒變。

S16、S19、S5 的邊界案例,我是逐條讀測試與計劃預期值表對照,沒有逐條改壞。

## 其他邊界

我用真的 CLI 驗過路徑含空白、含 `#`、含中文加空白的 `--out`,`evidence-pack` 寫出後再用 `dispatch-lens --evidence=` 都讀得到、`evidence_fail` 為 None。空的 `--evidence=` 得到 `sha_mismatch`。

## manifest 判定

`scripts/lumos:82503` 是 `_read_nofollow_capped` 裡的 `os.open`,判誤報。fd 後面有 `os.fdopen`,`fdopen` 失敗時會 `os.close(fd)`,正常路徑有 `with fh` 關閉。

## 圖譜固定席

- **`lumos-cli-read.md`、`guard-kill.md`、`測試假綠形態.md`、`bound-tests-gate.md`、`design-loop.md`、`lumos-cli-lifecycle.md`:** 這份差異沒有改到它們宣稱的行為。
  - 這些節點分別是 search 預設排除 superseded、guard kill 的 rc 優先序與 JSON 純度、還原翻紅釘要有前置斷言、固定席合約綁的測試逐支真跑、處置閘第五步、re-inject 只覆蓋 sentinel 之間的內容。
  - 本差異沒有動它們的程式路徑。
- **`測試假綠形態.md` 的前置斷言要求:** 修補測試符合。`t_evidence_pack_spawn_window_signals` 有 `★前置★ S8 空窗 …:真的開了程序、訊號送到`,我改壞後確實翻紅。F2、F3 屬於「沒有案例」,不是前置斷言缺失。
- **`bound-tests-gate.md`、`design-loop.md` 的掛鉤連動:** 掛鉤 `dispatch-lens-hook.py` 新增的 `--evidence=` 轉參數與舊版退路不影響這兩個節點宣稱的行為。
- **`pitfalls-code-loop.md`、`loop-convergence-recording.md`:** 這份差異不影響它們。
- **超過上限只列名的節點:** 我沒有逐篇讀。

## 本席沒有驗的範圍

- 沒有逐條改壞 S2、S6、S7、S9、S12、S13、S15 的實作。
- 沒有在對話裡跑不帶 `-k` 的全套測試。
- 沒有驗殘骸清理宣稱,也就是系統暫存區的 `lumos-lint-*.sarif` 是否真的一天後被清掉。

最高嚴重度:minor
