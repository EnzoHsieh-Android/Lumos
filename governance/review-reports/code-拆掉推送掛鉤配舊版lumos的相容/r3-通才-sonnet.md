severity: minor

我在臨時 clone(修後版本 2451f454)逐條改壞再跑對應測試,第三輪新增與改動的測試都抓得住該抓的錯。只找到一條 minor(新增的反向旗標守衛,它自己的靈敏度沒有被任何測試釘住)。

## Findings

1. 反向旗標守衛的檢查器自己沒有測試,且有一個沒用到的參數
severity: minor
blocking: 否
依據: repro: 在臨時 clone 把 `scripts/lumos` 的 doctor `--capped` 改名成 `--capd`,同時把測試總檔 `_hook_flags_missing_in_lumos` 的 usage 切法改成「整份 --help 輸出」,再跑 `python3.14 -B scripts/test_lumos.py -k t_prepush_hook_api_flags_pinned`
```
5 passed, 0 failed
```
doctor 的 `--ci` 說明寫了「除非帶 --capped」,整份輸出裡仍搜得到 `--capped`,所以改名被當成沒事。同樣改名、用原本的 usage 段切法則 ⑤ 紅(`doctor: --capped`)。
引句:「usage = r.stdout.split("\n\n", 1)[0]」
file: `scripts/test_lumos.py:98531`
說明:
- ⑤ 只斷言 `not miss`,沒有任何測試餵「缺旗標的假 lumos」給 `_hook_flags_missing_in_lumos`,所以只靠「切到用法段」這個細節擋住誤放行。
- 函式簽名多了 `lumos=None` 參數,全檔只有 `miss = _hook_flags_missing_in_lumos(calls)` 一處呼叫,沒人傳它。看起來是為了餵假 lumos 留的,卻沒補那支測試。
- 歸因:有證據的修復回歸(這個函式是這一輪新增的)。這一條只能對修後版本查證,函式修前不存在,所以沒有修前結果。
- 補法:加一支小測試,造一份缺旗標、但說明文字提到該旗標的假 lumos 給它跑。

## 改壞驗證(臨時 clone,TMPDIR 設在臨時目錄底下,全部在驗完後還原)
- 這一輪新增的守衛,全部翻紅:
  - S5 握手不看離開碼 → `t_prepush_hook_api_mismatch_blocks` ⑦b 紅
  - S1 `have_vault` 不要求 MOC/ → ⑤⑥ 紅(2 條)
  - S1 `have_vault` 不認 docs/knowledge → ⑦ 紅
  - S10 doctor `--capped` 改名 → ⑤ 紅,並指出 `doctor: --capped`
- 對 S1–S12 另外挑的合理改壞,全部翻紅:
  - S5 握手回 2 誤判成跑壞 → 紅
  - S1 secret-scan 的 skipped 改記成 passed → 紅
  - S1/S2 彙總把 passed 也數成擋下 → 多支測試紅
  - S3 `_CL_KIND_SAY` 改句子 → 紅
  - S6 彙總失敗那句改字 → 紅
  - S8 掛鉤多記一道表外的閘 → 紅
- 沒跑的:S4、S7、S9、S11、S12 這五條沒有自己改壞。
- 修前版本沒有另跑,所以「修前跑紅」維持未判定。

## 其他逐項核對
- 修補處相鄰路徑:修前、修後兩版的相關測試子集都是綠的(`hook_api_flags_pinned` 5 條、`standalone_vault_runs_gates` 8 條、`hook_api_mismatch_blocks` 14 條、`prepush_contract_diff` 25 條)。
- 別名函式 `_cd_ppc_repo` 刪除後,`scripts/` 底下沒有其他呼叫端,只剩舊卷證 patch 裡的字樣。兩個原呼叫端改叫 `_ss_ppc_repo()`,行為同(只是轉呼叫)。
- 被刪掉的行為:被刪的只有那支別名,沒有守衛被放寬。
- 效率與慣例:⑤ 用 8 條執行緒並行跑 `--help`(約 6.7 秒,串行約 27 秒);`t_prepush_standalone_vault_runs_gates` 多了三次掛鉤實跑,我跑約 34–37 秒(耗時表顯示餘裕 5 倍),沒發現違反 CLAUDE.md 條文。
- 殘留必答題:我這包(測試包)沒有改 `governance/residual-index.json`,`docs/.governance-log.jsonl` 在修前到修後之間也沒有新增含 residual 的列,與編排者補註一致。所以沒有殘留的問答換編號或改字重問,也沒有「第二個代理是不是另一個代理」的問題。
- 固定席節點(bound-tests-gate、guard-kill、lumos-cli-read、測試假綠形態等)的合約:我這包只動測試總檔的測試與一支輔助函式,沒有碰這些合約的行為,判不影響。`_vault_in` 與掛鉤 `have_vault` 的候選規則,我讀原文對過,兩邊一致。

總結:整份最高嚴重度為 minor
