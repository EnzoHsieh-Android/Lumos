severity: minor

邊界席(sonnet)第五輪報告。我沒找到 blocking 級的洞,只交三條 minor。

已真跑並確認沒壞的部分:
- **seat-check 三個寫出點**:我在 `round`、`seat`、`lens`、`auditor`、`id` 和未知欄位各餵 15 種值,seats 形狀也各跑一次,每種都跑文字、`--json`、`--ledger` 三種輸出。
  - 值包括 NaN、Infinity、-Infinity、1e999、超大整數、孤立代理字元、U+2028、U+0085、U+202E、ESC、NUL、空字串鍵、鍵含危險字元的物件、巢狀容器和 5 萬字長字串。
  - 結果沒有 traceback,rc 只有 0 或 2。
  - 輸出沒有裸控制字元,`--json` 是單行,帳檔每行都讀得回。
  - 文字輸出(含 stderr 擋下訊息)的危險字元都成了 `\uXXXX`。
- **深度與整數邊界**:
  - 整數 4300 位照過,4301 位成 rc2。
  - 巢狀 100 萬層成 rc2,10 萬層照過,深度掃描沒有一處爆。
- **材料**:FIFO、指向 FIFO 的符號連結、目錄、`/dev/zero`、權限 000、不存在、含換行或結尾換行的路徑,都不卡住,也不崩。
- **效能**:
  - 5MB 的 `round`:0.08 秒。
  - 5 萬份材料:文字輸出 1.8 秒、`--json` 0.6 秒。
  - 200 萬個危險字元:1.7 秒。
  - 3 萬條越界引句寫進帳檔:0.9 秒。
- **`_sc_changed_files`**:檔名含 TAB、換行、`\r`、前後空白、`1\t2\t3.py`、`-\t-\tz.py`、U+2028、中文、改名和刪除、二進位,逐項都跟 git 的實際改動一致。
  - macOS 建不出非 UTF-8 檔名,所以那一項改用 git plumbing 另測,見 E2。
- **roster 派工單形狀**:seats 為 null、`[]`、`{}`、字串,頂層陣列含雜項,auditor 為數字、陣列、物件、孤立代理字元,BOM、空檔、5000 層巢狀、目錄、符號連結、檔名含 ESC 或換行,都被安全跳過或歸入 unknown 桶。檔名經 `_kill_esc` 後才印出。
- **`_range_start_sha`**:`4b825dc` 的大寫、結尾換行、空白、`--help`、孤立代理字元、NUL、`None`、數字,都得到預期結果。

## E1 報告檔、派工單檔、`--ledger` 與 roster 派工快照若是沒有寫端的 FIFO,會永久卡住
severity: minor
blocking: 否
`seat-check` 只對材料做了 `is_file()` 判斷(r4 E1)。同一族的另外幾個讀寫點沒掃到:報告用 `read_text`、派工單用 `read_text`、`--ledger` 用 `open(...,"a")`,roster 的 `_roster_dispatch_entries` 對 glob 到的檔也是 `read_text`。
重現(都 8 秒逾時,在複本 `scripts/lumos` 上跑):
```
mkfifo ff; echo '{"round":"r5","materials":["mat.txt"]}' > dd.json; echo x > rr.md
python3.14 scripts/lumos seat-check ff --dispatch dd.json      # 卡住
python3.14 scripts/lumos seat-check rr.md --dispatch ff        # 卡住
echo '引句:「不在材料的句子很長很長」' > rr.md
python3.14 scripts/lumos seat-check rr.md --dispatch dd.json --ledger ff   # 卡住
mkdir ld2; mkfifo ld2/r5-dispatch-fifo.json   # _roster_dispatch_entries(Path("ld2"),"r5") 卡住
```
這條不是本輪修補造成的,是補得不完整。燒的是自動化流程,不損壞資料,所以只算 minor。
引句:「if not c.is_file():      # FIFO、裝置檔、目錄當成讀不到,不卡住(代碼審 r4 E1)」

## E2 `_sc_changed_files` 對非 UTF-8 檔名仍然會改寫,下游 `git show` 取不到舊檔
severity: minor
blocking: 否
改動清單改成讀位元組,但解碼用 `errors="replace"`,非 UTF-8 位元組變成 U+FFFD,註解宣稱的「路徑原樣」不成立。實際後果是 `_sc_churn` 用改寫後的舊路徑做 `git show base:old` 查不到,把原本是 `lt=0` 的那一分支當成「原本 0 行」,對合法的小改動誤報超標,結果偏嚴不偏鬆。
重現:用 `git update-index --cacheinfo` 在索引裡建 `scripts/hooks/bad\xff.py`,第一版 5000 行,第二版多 400 行,改動比例約 8%。
```
m._sc_churn(R, f"{c1}..{c2}", files)
→ ['相對量:scripts/hooks/bad�.py 改了 400 行(原本 0 行),超過 20% 也超過 300 行']
```
macOS 上建不出這種檔名,只在 Linux 建出的提交或 CI 會踩到。可以讓檔名的 `--numstat -z` 輸出改用 `os.fsdecode`(surrogateescape)解碼。
引句:「files, toks, i = [], r.stdout.decode("utf-8", errors="replace").split("\0"), 0」

## E3 材料寫成 `.`、`/`、`./` 時,`unreported` 恆判為已涵蓋
severity: minor
blocking: 否
這是既有行為,本輪沒改它。`Path(".").name` 和 `Path("/").name` 都是空字串,而 `"" in rtext` 恆為真,所以這類材料永遠不進 unreported。對照 `x/` 就會正確進 unreported。
重現:
```
printf '審查報告完全沒碰材料\n' > rep.md
echo '{"round":"r5","materials":["."]}' > d.json
python3.14 scripts/lumos seat-check rep.md --dispatch d.json
→ unreported 0(材料 1 份;同時讀不到材料,不判出界)
```
`"/"` 的結果一樣。
引句:「if mp not in rtext and name not in rtext:」

## 圖譜鏡頭
這輪我沒讀固定席檔,圖譜鏡頭的逐條判定沒做,請主審另派或自行補。

## 其他
派工詞裡的暖鏡頭鎖檔(`.json.warming`)不存在,不需處理。我的暫存目錄已用字面絕對路徑刪除,沒有背景程序殘留。

最嚴重 severity:minor;blocking 共 0 條
