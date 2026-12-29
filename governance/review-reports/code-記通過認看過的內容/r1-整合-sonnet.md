severity: major

## F1
severity: major
blocking: 是
引句:「卷證資料夾自動排除,但夾在裡面的程式檔會自己放進材料;圖檔這類只列檔名的」
依據: repro: `python3.14 <複本>/scripts/lumos code-loop freeze --repo <臨時 repo> --base root --out governance/review-reports/code-x/r1-snapshot.patch`
```
臨時 repo 第二個提交:改 a.py,並新增 governance/review-reports/x/ 下的 tool.rb、run.zsh、go.bat
材料寫好了:governance/review-reports/code-x/r1-snapshot.patch(9 行,…)
# lumos-freeze v1 base=4b825dc… from=- head=04e4f44d…
diff --git a/a.py b/a.py
…(只有 a.py;三支腳本一行都沒有,也沒有任何提醒)
```
位置:`skills/lumos-code-loop/freeze.md:9`、`scripts/lumos` 的 `_codeloop_bookkeeping_code_files`(105883 行起)、`scripts/review_cover.py:137` 的 `Tree.skipped`。

- **原因:** 「算不算程式檔」只認三種:可執行權限、`_NODEHOME_CODE_EXTS` 裡的副檔名、沒有副檔名但首行是 `#!`。
- **舊手冊的補位:** 原本那段「凍結前先查卷證資料夾」明說清單沒列 `.rb、.bat、.cmd、.zsh、.pl`,要人自己判;符號連結與子模組也要停下。
- **這次的改動:** 手冊把那段刪掉,改寫成「程式檔會自己放進材料」。
- **失敗情境:** 卷證資料夾裡不帶執行權限的 `.rb` 或 `.zsh` 不進材料,判定也當簿記略過,照樣記通過,而接手的人照手冊不會再查。
- **符號連結:** 沒有副檔名的符號連結也會被略過。這點是讀程式判的,沒有實跑。
- **修法方向:** 把缺的副檔名、120000 與 160000 模式算進程式檔。不改程式的話,就把人工檢查那段放回手冊,並改掉這句。

## F2
severity: major
blocking: 是
引句:「if raw.lstrip(b"\xef\xbb\xbf \t\r\f\v").startswith(b"#!"):」
依據: rule:Projects/記通過認看過的內容_計劃#S7
位置:`scripts/review_cover.py:275`。

- **被守的行為:** 計劃寫明,git 當成二進位的檔,只要是程式檔(認副檔名**或** `#!`)就要照文字印出來。
- **唯一守這半的地方:** `_opaque` 裡的 `is_code` 只認副檔名(`_nodehome_code_kind(f) == "ext"`),所以沒有副檔名的腳本全靠 `_kind` 這兩行。
- **改壞後測試照綠:** 把這兩行拿掉(同步改內容指紋),`t_cover_freeze_shows_hidden` 結果是 `12 passed, 0 failed`。
- **失敗情境:** 這半壞掉時,非 UTF-8 又夾空字元、沒有副檔名的 `#!` 腳本,會只列檔名,審查員看不到內容,記通過卻算看過。
- **缺的案例:** S7 的測試只有帶 `.cs` 副檔名的那種,要補一支沒有副檔名的腳本。

## F3
severity: minor
blocking: 否
引句:「drop = tree.skipped(base, head, changes, notes=False)」
依據: file: `scripts/review_cover.py:521`

- **說法:** `Systems/審過的內容` 寫明內容指紋要把筆記算進去。
- **改壞後測試照綠:** 改成 `notes=True` 後,`t_cover_record_cell` 是 `13 passed`,`t_cover_check_high` 是 `17 passed`。
- **影響:** 目前推送檢查不重算這個值,所以現在不會漏放。之後有功能照這格比對內容時,只改筆記會被當成內容相同。
- **建議:** 在 `t_cover_record_cell` 加一步「只改一篇筆記,指紋要不同」。

## F4
severity: minor
blocking: 否
引句:「完整改動入口：{完整快照}。」
依據: file: `skills/lumos-design-loop/templates.md:253`

- **矛盾:** 第二輪起材料是 `--from` 凍的增量,那一輪已經沒有「完整快照」。
- **同一份派工詞兩種說法:** 同檔下面的補看輪專用段與 `freeze.md` 都改成「完整改動自己用 `git diff <分岔點>..HEAD` 看」,而這兩段會接在同一份派工詞裡。
- **同樣沒改到:** §3.1 第 5 步的「資安席對最後完整快照的覆蓋規則仍照原制」。
- **失敗情境:** 編排者照範本填,會把只有增量的快照當成完整改動交給席位。

## 證據包逐筆
誤報: Eb209a73e24f0 理由:該處用 `with open(...)` 只讀前 4096 位元組,離開區塊就關檔。
誤報: Efd5da2dd1c6e, Ec13ee3166176 理由:沒有 async、執行緒或並行。
- **E876b46d7022a(外呼):** 不是問題。git 呼叫都帶截止時間,單次上限 60 秒,整次判定 180 秒。
- **Eec3e726527a6(記憶體):** 讀檔案內容有分批上限(單檔 1 MiB、每批 32 MiB)。差異文字整份放在記憶體,沒有上限,但沒有具體的失敗情境,不報。
- **Ef346573f6e5f(熱路徑):** 不是問題。索引迴圈的輪次數很少,`tension` 的表態可接受。

## 圖譜固定席
- **測試假綠形態(★INVARIANT★):** F2、F3 是「改壞照綠」,但不是修 bug 的還原翻紅釘,沒有違反那條合約。
- **design-loop(★INVARIANT★):** 這一包只改技能檔文字,處置閘第五步的行為沒有動。
- **lumos-cli-read(★INVARIANT★):** search 的排除濾網沒有改到。
- **loop-convergence-recording、pitfalls-code-loop(★RISK★):** 本包新增的判定模組會讓記通過多擋,手冊說法跟程式大致一致,例外是 F1、F4。
- **vendored 測試假紅事故:** 安裝清單有列入 `scripts/review_cover.py`(`scripts/lumos:45680`)。
- **其餘節點:** 牽連檔不在這一包,本席不下判斷。

## 我另外做過的查證
- **改壞後有翻紅:** 拿掉「合進來的不是主線」檢查、拿掉撞到檔的標記、拿掉少派哪幾包的訊息、把超上限的 `>` 改成 `>=`。
- **改壞後照綠但沒報:** 切包下限 200 改成 1,材料仍是整份覆蓋,沒有實害。起點紀錄那處的改壞,跟原本行為等價。
- **沒做的:** 沒有跑全套,也沒有驗第 1 到 3 包的內容。
- **清理:** 自己的審查席目錄與測試紅時留下的暫存現場都已刪掉。

最高嚴重度:major
