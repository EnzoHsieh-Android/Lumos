severity: major

## F1
severity: major
blocking: 是
引句:「elif not self.host.is_code(f) and ("big" in kinds or "text" not in kinds):」
依據: repro: 臨時 repo 的分支只加一支 40MB 隨機位元組的 `seg.ts`(模擬 MPEG-TS 影片樣本),再跑 `/usr/bin/time -l python3.14 <複本>/scripts/lumos code-loop freeze --out governance/review-reports/code-x/r1.patch`

```
git diff 手打: 116 bytes
材料寫好了:governance/review-reports/code-x/r1.patch(163924 行,…)
  材料超過 1800 行:加 --split 1800 切成幾包,每包派給不同席
        6.80 real         4.86 user         0.63 sys
          1376436224  maximum resident set size
-rw-r--r--@ 1 enzo  wheel  96634740 Dec 27 06:42 r1.patch
```

- **原因**:`BLOB_MAX` 只保護非程式檔。副檔名算程式檔的二進位檔(`.ts` 影片、帶空字元的 `.sql` 匯出、超過 1MB 的 UTF-16 `.sql`),不論多大都用 `--text` 整份印出。
- **放大**:內容經 `backslashreplace` 膨脹,再經 `join`、`decode`、`encode`、`replace` 多次複製。40MB 輸入變成 96MB 材料、1.3GB 峰值記憶體。原本手打的 `git diff` 只有 116 bytes。
- **不只凍結一次**:記帳、`loop next`、處置閘、記通過時,`_stands` 會呼叫 `tree.material` 重新產生來比對,每次都付同樣的代價(這點是讀程式得出,沒有另外量)。
- **後果**:材料約 16 萬行,切成 1800 行一包要約 90 包,每包都得派席,實際上審不完。96MB 的材料還要進版控;輸入再大一點就超過 GitHub 單檔 100MB 上限。
- **沒有正常出路**:代碼審必須用這份材料,只剩 `skip`。
- **表態反駁**:`py-memory satisfied — review_cover.py:19` 不成立,那個上限不涵蓋程式檔。
- **建議**:程式副檔名但超過上限、且去掉空字元後仍不是 UTF-8 的檔,也只列檔名;或整份材料設總量上限,超過就拒絕並點名是哪支檔。

## F2
severity: major
blocking: 是
引句:「check("S28 八輪最多重新產生八次", c.j.regenerated == 8, str(c.j.regenerated))」
依據: repro: 在複本把 `if i not in self._regen:` 改成 `if True:`(同步更新 `_REVIEW_COVER_DIGEST`),再跑 `python3.14 scripts/test_lumos.py -k t_cover_judge_segments`

```
  ✓ S28 八輪相接 → 都看過
  ✓ S28 八輪最多重新產生八次
5 passed, 0 failed
```

- **問題**:條款 [S28] 寫明「八輪時每一輪的材料最多重新產生一次」。守它的是 `_regen` 快取,整個拿掉測試照綠。
- **為什麼守不到**:測試用的是標準級,只有一種席位分類,`memo` 本來就讓每一輪只走一次。快取真正起作用的是高風險級的兩種分類(一般席與資安席);拿掉後重新產生次數會加倍,每次都是整份 `git diff`,大分支會更快撞到 180 秒預算。
- **建議**:改用高風險級、兩種席都派齊的八輪,斷言仍是 8。

## F3
severity: minor
blocking: 否
引句:「cur = [] if new_file else head + ([hunk] if hunk is not None and not x.startswith(b"@@") else [])」
依據: repro: 第一行之後剛好 200 行的材料,呼叫 `review_cover.split(m, 200)`

```
200 [b'+l191', b'+l192', b'+l193', b'+l194']
6 [b'--- a/x', b'+++ b/x', b'@@ -1,195 +1,195 @@', b'']
```

(左欄是各包的換行數,右欄是各包最後四行。)

- **原因**:`material.split(b"\n")` 最後有一個空元素。本文行數剛好落在切包邊界時,這個空元素會另開一包。
- **後果**:第二包只有分包行、重複的檔頭與 `@@`,沒有任何改動。`complete()` 要求每一包都派給算人數的席,所以得白派一席;不派就判 `partial`,記通過被擋。
- **建議**:切之前先去掉尾端的空元素,最後再補回換行。改了切法會影響 `_regen` 與包指紋的比對,要在這版發出去之前改。

## F4
severity: minor
blocking: 否
引句:「return [f for f in every if f not in loose], loose」
依據: repro: `python3.14 -c` 以 4 萬個檔名跑同一個運算式 `[f for f in every if f not in loose]`(`loose` 是 list)

```
40000 11.30434513092041
```

(這句在第 1 包的 `scripts/lumos` `_review_dirty`,不在我負責的第 3 包。)

- **情境**:工作目錄有一個沒加進忽略清單的資料夾,裡面是大量 `.txt` 或 `.log`(資料集、除錯輸出)。
- **代價**:`loose` 是清單,成員查找是二次方,4 萬支約 11 秒。`_review_loose` 另外對每支檔最多讀 1MB,只為看開頭是不是 `#!`。
- **頻率**:記通過、`loop next`、問閘每次都重付。
- **建議**:`loose` 與 `tracked` 轉成 set;看開頭只讀幾百位元組。

## 證據包逐筆
- **Eb209a73e24f0**(資源,`scripts/lumos:102278`)— 誤報: Eb209a73e24f0 理由:那裡是最多 99 次的找檔名迴圈,`open` 用 `with` 包住,只讀 4096 bytes。
- **Efd5da2dd1c6e**(py-eventloop)— 誤報: Efd5da2dd1c6e 理由:沒有 async 程式。
- **Ec13ee3166176**(py-parallel)— 誤報: Ec13ee3166176 理由:沒有執行緒或 asyncio;併發類本 repo 判範圍外。
- **E876b46d7022a**(py-external):新的判定路徑經 `Tree.git`,帶截止時間與單次 60 秒上限,子程序走 `subprocess.run` 逾時會收掉。兩處不受 180 秒總預算約束:`git_version`,以及 `skipped` 裡讀簿記資料夾首行(單次 60 秒)。沒看到具體會出事的情境,不另列。
- **Ef346573f6e5f**(py-hotpath):表態提到的索引式迴圈,輪數很少,不影響。真正的熱路徑問題是 F4。
- **Eec3e726527a6**(py-memory):表態 `satisfied` 不成立,見 F1。

## 固定席節點
- **`lumos-cli-read`**(search 預設排除 superseded):這次改動沒有碰 search,我讀到的部分不影響。
- **`design-loop`**(處置閘第五步):第 3 包的 `t_cover_templates` 斷言設計審照舊收斂、照舊寫記號;`_review_cover_decide` 對非代碼審迴圈直接回原結論。我沒有逐項重驗該條款全文。
- **`測試假綠形態`**(還原翻紅要配前置斷言):多數案例有「前置」或先記得過再改壞的步驟;S28 的快取守衛是一個假綠,見 F2。
- **其餘固定席**(`pitfalls-code-loop`、`loop-convergence-recording`、兩篇事故與只列名的節點):就我看的範圍(判定模組、測試、凍結與判定的資源面)沒看到破壞其宣稱的行為;這幾篇我沒有逐篇開全文。

## 其他
- **驗證範圍**:沒有跑整套測試,只在自己的複本跑了 `t_cover_judge_segments` 一支。第 3 包其餘測試是讀過,沒有逐一做變異。
- **清理**:我的 `資源-sonnet` 目錄已刪除;主工作目錄沒有改任何檔。

最高嚴重度:major
