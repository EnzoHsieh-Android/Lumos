severity: major

**F1　部分簽出時,寫入沒有照設計先確認分段是否缺漏:照樣寫成功,寫前讀到的紀錄是空的**

severity: major
blocking: 是
引句:「idx = self._index_names(fresh=True)」
依據: repro: `python3.14 t4.py`(在臨時 repo 把 `scripts/lumos` 當模組載入;步驟與輸出如下)

```
# 啟用分段帳,提交一個含 {"loop":"l","token":"old"} 的審查分段
# git sparse-checkout set --cone docs/k-knowledge   (docs/.ledger 不在磁碟,舊帳仍在)
# 依序呼叫 _loop_records、_ledger_append_verified、_loop_records
before: [{'loop': 'l', 'token': 'old'}]
sparse read: []                       ← 已提交的紀錄讀不到,沒有任何告警
write rc 0                            ← 寫入照樣成功
after write: _LedgerDamaged           ← 寫完、資料夾出現後才發現帳是缺的
# 另一次實跑:對寫出來的那個檔做 git add
git add rc 1  The following paths and/or pathspecs matched paths that exist
outside of your sparse-checkout definition, so will not be updated in the index
```

- **位置:**`scripts/lumos` 的 `_LedgerBook.target()`,以及 `segments()` 的 `ask_git = os.path.lexists(self.base)`。
- **原因:**`target()` 拿到索引裡的分段名後只用來決定續寫或開新檔,沒有比對「索引有、磁碟沒有」。
- **與設計不符:**計劃〈做法〉第 4 點寫「會放行的入口與寫入一律問」。
- **後果:**
  - `canary record` 這類不走 `_ledger_gate_blocked` 的寫入,寫前檢查拿到的是空歷史。我只實跑了上面那三支函式,沒跑整個 `canary record` 指令。
  - 寫出的分段落在簽出範圍外,`git add` 會拒絕。
- **不會造成的事:**處置閘等放行入口仍會擋下,我沒有找到因此誤放行的路徑。

**F2　分段裡有壞列時,訊息教的 `git diff HEAD` 看不到還沒追蹤的分段**

severity: minor
blocking: 否
引句:「print("    對照 git 上一版找出壞列:git diff HEAD -- " + _ledger(env.vault.parent, "canary").git_paths() +」
依據: repro: `python3.14 t3.py`(在最新的未追蹤審查分段寫入一行 `{broken`,再照訊息下指令)

```
bad lines [3] docs/.ledger/canary/20261223T092937767961Z-69276a72.jsonl 第 1 行
advice: git diff HEAD -- docs/.canary-log.jsonl docs/.ledger/canary
diff output: '' 0
```

- **情境:**剛寫的紀錄通常就在未追蹤的新分段裡,照指令做會得到空白輸出。
- **影響範圍:**同一句也出現在「帳壞在哪」與「findings 欄不是整數」兩處訊息。處置閘的「壞行」訊息另外附了實際檔名與行號,那條救得回。

## 本席實跑過、沒發現問題的邊界

| 情境 | 結果 |
|---|---|
| 沒有任何提交的 repo | 啟用、讀、開分段都正常 |
| 空分段 | 讀出來正確,之後續寫同一檔 |
| CRLF 舊帳 | 內容保留,行號定位正確 |
| 舊帳沒有結尾換行、只有說明行 | 接縫有補換行;只有說明行時算「帳不存在」 |
| 分段資料夾唯讀 | 回 None 並印原因,沒有堆疊 |
| 啟用後才把分段資料夾加進忽略 | 照寫分段,符合計劃寫的行為 |

壞位元組、分段檔名的時刻上限、非 `docs/` 佈局只讀了程式,沒有建 repo 實跑。

## 證據包逐筆

- 誤報: E0512dcdfffa6 理由:`os.open` 的結果當場 `os.close`。
- 誤報: Eb879d621c299, E31547009a962 理由:指到的是說明文字與函式定義行,沒有開資源。
- 誤報: E33e6a9e98722 理由:檔案代號交給 `_LedgerChain`,呼叫端用 `with` 關;只有 `_seg_bytes` 丟例外時靠回收關閉,講不出失敗場景。
- 誤報: E60fd1d1222b4, Efeac98c6dede, E1a43da7547e8, Ef1e18ed50222 理由:都有 `with` 收尾,`kill` 那處開檔失敗也有接。
- Efd5da2dd1c6e(事件迴圈):改動裡沒有看到 asyncio,不適用。
- E876b46d7022a(對外呼叫):只有子程序呼叫。`_lens_git` 有逾時並吞錯;`merged()` 有 120 秒逾時,逾時例外沒接,但 `autonomous-loop.sh` 那個呼叫端有 `|| echo ''` 兜住。

## 圖譜鏡頭

這次沒有附固定席節點(鏡頭計算超時),也沒有附殘留段,所以沒有逐條可答的合約。

## 讀了哪些(沒有讀完整份 diff)

- **細讀:**`scripts/lumos` 的分段帳區(直接讀原始碼);`governance/` 底下的腳本差異。
- **抽查:**帳本的呼叫端(治理帳讀者、逃逸帳、殺傷力帳、審查帳寫入、簿記檔判斷、壞列訊息);計劃筆記的條款、天花板與依據來源。
- **沒讀:**`scripts/test_lumos.py`、`scripts/test_autonomous_loop.py`、其他圖譜筆記、手冊、凍結判定檔與帳本資料。測試品質這一項本席沒有審。

臨時目錄已刪除。

最高等級是 major

模型 ID:claude-sonnet-5-6
