severity: major

新測試用虛擬環境的 Python(或設了 `PYTHONNOUSERSITE=1`)跑時,整個測試執行器會中途死掉。其他安裝與接線問題沒找到,剩下 4 條是 minor。

## 發現

### F1 虛擬環境或停用使用者目錄時,新測試讓整個執行器中途結束
severity: major
blocking: 是
依據: repro: `python3.14 -m venv --without-pip <暫存>/venv && <暫存>/venv/bin/python scripts/test_lumos.py -k t_shared_build`

```
== venv
lumos 測試(7 案例)
這個 Python 不載入使用者的啟動檔(虛擬環境,或停用了使用者目錄)
rc=1
== NOUSERSITE(PYTHONNOUSERSITE=1 python3.14,同一條指令)
lumos 測試(7 案例)
這個 Python 不載入使用者的啟動檔(虛擬環境,或停用了使用者目錄)
rc=1
```

引句:「self.where = Path(self.mod._build(str(self.dir), str(self.prog)))」

- **路徑:** `scripts/lumos_tests/test_shared_build.py:49` 在測試程序裡直接呼叫 `_build`。`scripts/shared_build.py:124-125` 丟 `SystemExit`。執行器只接 `_SrcOnly` 與 `Exception`(`scripts/test_lumos.py:1329`、`:1338`),接不到它。
- **守門漏了一項:** `_SbBox` 只擋 Windows 與 3.14 以下(第 41 行),沒擋「不載入啟動檔」。
- **後果:** 一支測試都沒跑完,沒有過紅總數。整套、分片或推送前掛鉤的 `$PY` 只要是這種 Python,那一片排在後面的測試全部沒跑,也寫不出機讀摘要,推送會被擋。
- **違反:** S4 說這種 Python 要照平常跑完。執行器本身做到了,是新測試把它弄死的。GitHub 上的正式檢查用一般 Python,所以看不到。
- **修法提醒:** 只改成略過的話,來源 repo 的略過上限是 0,仍會判紅。要讓這幾支在這種環境下能正常跑完,或明確放寬上限。

### F2 計劃說要寫進執行器筆記的查紅燈做法,沒寫進去
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Systems/測試執行器.md:51`

引句:「帶關鍵字單獨跑不算,因為測試的組合與順序也變了。這一句寫進 [[Systems/測試執行器]]。」

- 這句只寫進了新筆記 `Systems/測試共用主程式`。
- 執行器筆記只多一行 `WHY:`,沒有查法,也沒有連到 `[[Systems/測試共用主程式]]`(grep 零筆)。在執行器上查紅燈的人看不到。
- 同一行寫「結尾與機讀摘要講有沒有共用」,但帶關鍵字、只列名字、Windows、非本體、缺檔時其實什麼都不講。計劃〈執行器〉一節寫得才準。

### F3 「剛好 10 支要共用」沒有測試守
severity: minor
blocking: 否
依據: rule:Projects/測試共用編好的主程式_計劃#S5

引句:「check("S5 只挑到 9 支:不共用、講原因", r.returncode == 0」

- 測試用到的支數只有 9、12、24。
- 把 `count < _SHARE_MIN` 改成 `count <= _SHARE_MIN`,或把門檻改成 12,照讀程式推斷全部仍綠(沒有實跑這個改壞)。
- 後果只是少加速,不會跑錯程式。

### F4 S7 的逐支相同,正式實作還沒量
severity: minor
blocking: 否
依據: rule:Projects/測試共用編好的主程式_計劃#S7

引句:「量的是原型,編譯還在執行器程序內」

- 卷證裡兩次 8 份對照量的都是原型。正式實作只量了拿掉鎖那支(執行編號 51980516440)。
- 計劃寫「要重量一次確認」。合併前要靠合併請求的正式檢查逐支跟主線比,條數不同的逐支解釋,目前還沒有這份紀錄。
- 〈怎麼量〉說的暫時差異與比對腳本,我在卷證資料夾裡只看到結果檔。

### F5 啟動次數兩處寫法不一
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/測試共用編好的主程式_計劃.md:56`

引句:「一次整套測試會把主程式啟動上萬次」

計劃寫「重複編譯幾千次」,程式檔頭與執行器筆記寫「上萬次」。兩個數字我都沒有驗。

## ① 條款與預期值表逐列

| 條款 | 對程式與測試的結果 |
|---|---|
| S1 | 列出的叫法都有測,含 SIGINT、SIGTERM、`runpy.run_path` 與執行器自身程序。預期值表兩列都有對應,相符。 |
| S2 | 複本直接執行、複本匯入、原地改,大小與修改時間相同,都有測,相符。 |
| S3 | 九種壞法、`-O`、`-I`、別的版本字串都有測。權限 0 那格只比輸出,沒驗「照平常編」,影響可忽略。 |
| S4 | 五種做不出來都有測,執行器端到端只測警告那一種。條款本身在虛擬環境被 F1 打破。 |
| S5 | 分片、`--serial`、`--suite keys`、預設切片、各種不開、全綠後刪除都有測。`--suite docs` 走同一段碼,沒單獨測。10 支邊界見 F3。 |
| S6 | 掛鉤、流程檔、主程式原文掃描,與三種繼承值都有測,相符。`.github/actions/` 不在掃描範圍。 |
| S7 | 人工條款,見 F4。搶寫驗鎖那列有結果:不共用紅 16/20,共用紅 20/20。 |
| S8 | 人工條款。原型兩次對照有牆鐘數字,`t_codeloop_check_tension_warns` 也在第二次結果裡。正式實作沒量。 |

## ② 裝到別的專案

我用 `_suite_bundle` 打出單檔包,配只有主程式的沙盒跑 `-k t_shared_build`:7 支全部略過,0 紅。`_share_build` 找不到檔會回空字串。簽章清單在消費專案會被交集濾掉。沒發現問題。

## ③ 叫執行器或讀摘要的地方

- **推送前掛鉤:** 只看離開碼與 `✗ ` 行,新輸出行不影響。
- **`ci.yml`:** 文件子集與分片會開始共用。撈紅的樣式不會誤中新的那一行。
- **`cloud_run.py`:** 只取 `per_test` 與 `skipped_names`,多的欄位不影響。`--test` 走 `-k` 不共用,`--shard` 會共用。
- **`suite_split.py`:** 沒看到相依。
- **耗時表:** 新測試不在表裡,用預設估值。合併後重刷是計劃裡的待辦。
- **環境變數:** 除 F1 外沒發現問題。

## ④ 新筆記與程式是否一致

- 「遞迴深度少 4 層」我實測為 998 對 994,相符。
- 「帶 `-I`、`-s`、虛擬環境照平常」對一般 Python 成立,例外是 F1 的測試。
- `WHY:`、`PITFALL:` 綁的測試名都存在。
- 不一致處只有 F2、F5。

## 證據包與固定席

- **誤報: E63b4c91edd13, E6a59efe0b6cc, E50e31e9bc517, E0e09c4ecbf07** 理由:第 40、95、126、135 行的開檔都在 `with` 區塊裡,會自動關閉。
- **Efd5da2dd1c6e、E876b46d7022a、Eec3e726527a6:** 表態答不適用,我讀程式沒有找到反例。
- **固定席:**
  - `測試執行器`:受影響,見 F1、F2。
  - `測試假綠形態`:新測試有前置與對照斷言,沒看到破壞合約。
  - `bound-tests-gate`、`guard-kill`:走 `-k`,不共用。
  - `lumos-cli-read`、`lumos-cli-lifecycle`、`design-loop`:主程式只多一行簽章清單,不影響。
  - `arch-alignment-lens`:不相關。
  - 只列名的節點沒有逐篇打開。

## 驗證紀錄
- `-k t_shared_build`:67 passed, 0 failed。
- 三支程式檔的 sha256 與簽章檔相符。
- 沒跑整套,沒改 repo 任何檔,暫存目錄已刪。
