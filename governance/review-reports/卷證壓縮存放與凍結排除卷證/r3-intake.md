# 卷證壓縮存放與凍結排除卷證 設計審第 3 輪收貨(2026-12-11,high,最後一輪)

## 機械收貨

- 6 席(正確性、邊界、資安、合約、通才、架構對齊,都是 sonnet)同時派、全部交回後才一次存檔;檔級:邊界、合約、通才 major,正確性、資安、架構對齊 minor。
- 引句核對(對 r3-snapshot.md):六席引句全數錨定。
- 邊界席報告經 `report-normalize --write` 做過一處純格式搬移(檔尾總結行的等級搬成獨立行),內容沒改。
- 外家席沒派:單家族視角。
- 這是上限三輪的最後一輪,折完就進實作,不再送審;所以每一處改動都小、明確,能刪就刪,不加新機制(判定檔那組是「少改一支既有函式」)。
- 本輪代裁依據:編排者依使用者「無人值守,你代簽」「無人值守,你幫我做最佳判斷」「你決定就好，或是你以專業角度來重新決策？」「啟動無人值守」授權代裁,待使用者複核。

## 重現表

發現編號:架構對齊 a1–a6、邊界 b1–b5、資安 s1–s11、正確性 c1–c9、合約 k1–k10、通才 g1–g9(照各席報告條序)。原報要緊 4 條:b1、k1、k2、g1。

| id | 指令 | 輸出摘要 | 結果 |
|---|---|---|---|
| b1 | 在 scratchpad 的 `evx-fold3/r` 建臨時 repo(全用 `git -C <臨時目錄>`):基底提交卷證資料夾有 100755 的 `run.sh` 與符號連結 `lnk`;下一個提交給 `run.sh` 追加一行、`lnk` 改指別處、新增一般檔 `n.txt`;再跑 `git -C <臨時目錄> -c core.quotePath=false diff --summary <基底>..HEAD -- ':(top)governance/review-reports/'` 與同樣範圍的 `diff --raw` | `--summary` 只印 `create mode 100644 governance/review-reports/x/n.txt`;`--raw` 印三行:`:120000 120000 2e65efe 63d8dbd M …/lnk`、`:000000 100644 0000000 8ba3a16 A …/n.txt`、`:100755 100755 a32055f 46cc8b2 M …/run.sh` | HIT |
| k1 | `python3.14 -c "from pathlib import Path; Path('/tmp/a\0b').resolve()"`;讀 scripts/lumos 的 `_prov_read` 與 `_nogo_snapshot_rows` | 丟 `ValueError lstat: embedded null character in path`;`os.path.lexists` 同一路徑回 False 不丟。現行 `_prov_read` 的 try 包住 `Path(prov_path(pth)).read_bytes()` 整句、接 `(OSError, ValueError)`;`_nogo_snapshot_rows` 傳的是 `lambda v: _under_root(root, v).resolve()`。照快照字面把 prov_path 求值移出 try,輕量審入口遇 NUL 會丟例外 | HIT |
| g5 | 同 k1 | 同上 | HIT |
| k2 | 讀 scripts/lumos 的 `_disposal_security_step` | 每筆資安席帳列先對報告、快照兩鍵跑 `_prov_check`,任一不 ok 進 `bad`、都 ok 進 `good`;`seen` 只由 `good` 的列重讀快照累加,`unseen` 是判定輪檔名減 `seen`。快照字面「取完檔名就丟、不放進 good」沒寫對照掛在哪一列,最自然的實作會讓報告壞掉的列也算看過 | HIT |
| g1 | `grep -n "_IS_WIN" scripts/lumos` | 第一筆是模組層 `_IS_WIN = os.name == "nt"`,全檔 10 處;工具支援 Windows。資料夾不能 `os.open` 是依文件與 CPython issue(bpo-43095:Windows 開資料夾當檔丟 PermissionError),本機是 macOS、沒在 Windows 實跑 | HIT |
| c1、k10 | 同 g1 | 同上;另讀 `_write_bytes_atomic` 沒有 fsync | HIT |
| c5、k6 | 讀 scripts/lumos 的 `_canary_ledger_scan`、`_codeloop_pass_rows`、`_loop_status_read` | `_canary_ledger_scan` 呼叫 `_canary_ledger_rows(path)` 不傳 `bad`,壞行靜默跳過;`_codeloop_pass_rows` 與 `_loop_status_read` 都傳 `bad=` 收行號,有就擋 rc2 | HIT |
| g3 | 讀 scripts/lumos 的 `_codeloop_pass_read_verdict` 與 `_codeloop_refusal` | 純函式、不印字;回 `(v, None)` 或 `(None, _codeloop_refusal(...))`,後者是 `(代碼, 訊息行清單)`;不存在是 `no-verdict`,不安全與形狀不對都是 `bad-verdict`;用 `_retro_read_bytes(path, limit=None)`;`fails` 用 `res.get("fails", [])`,缺鍵算合法;不驗 rows;第三個參數 rows 只用來組印給人的 `--spec` | HIT |
| c3 | `grep -n "_replay_git_blob\|_race" scripts/test_lumos.py`(在 `t_loop_replay_freeze_race_needs_note` 範圍) | 用 `def _race(root, rel)` 兩參數替身取代 `m._replay_git_blob` | HIT |
| c2 | `python3` 讀 `docs/.canary-log.jsonl`:代碼審(`code-` 開頭)有 snapshot_path 的列,數 spec_path 不同與沒帶的 | 4404 列;spec_path 跟 snapshot_path 不同 1195 列、沒帶 spec_path 75 列 | HIT |
| k8 | 讀 `governance/eval/historical_case_corpus.py`;`python3` 讀帳取 `code-java補棧` 的輪次 | 寫死 `governance/review-reports/code-java補棧/r1-snapshot.patch` 與指紋、`read_text`;帳上輪次只有 `['r1']` | HIT |
| g9 | `grep -n "verdict\|glob" governance/autonomous_loop/replay_weekly.py` | `rdir.glob("*/verdict.json")` 兩處,掃所有現行判定檔 | HIT |
| a3、a6 | `grep -n "^def _loop_gov_mark\|^def _say_block\|_loop_gov_mark(" scripts/lumos` | `_loop_gov_mark(env, loop_id, kind, note="")`(gate=design-loop、fail-open);`loop rewrite` 叫 `_loop_gov_mark(env, loop_id.strip(), "rewrite", lineage)`、重凍叫 `"replay-refreeze"`;`_say_block(msg)` 印 stderr「擋下:」並過 `_out_clean` | HIT |
| s7 | `grep -n "^def nfc" scripts/lumos` | 既有 `def nfc(s): return unicodedata.normalize("NFC", s)` | HIT |
| k3 | 讀 scripts/lumos 的 `_replay_git_blob` 與凍結端閉包迴圈 | 凍結端 files 的 sha256 抄 `r.get(k + "_sha256")`(c9 第一點也成立);快照字面只寫「原檔不存在」沒指定判法 | HIT |
| b3 | 讀 scripts/lumos 回放 ③ 的 rows 迴圈 | `json.loads(line)` 只接 `ValueError`,元素是 null 會丟 TypeError | HIT |
| 其餘 | 多席獨立一致或附了程式位置;編排者讀程式時順帶核對 `.gitignore` 既有的 `governance/review-reports/**/*.err`、reference.md 寫到 /tmp 的 `git diff -U10` 工作副本、templates.md §3.1 第 1、2 步原句、`_write_refusal_reason` 說明文字、`cap-retro.json` 與 `rN-fix.json` 檔名、Issue 狀態值(done/resolved) | 與席報告一致 | 採信 |

## 發現與處置(50 條:49 折入、1 放行)

| id | 席 | 原報等級 | 一句內容 | 處置 |
|---|---|---|---|---|
| a1 | 架構對齊 | minor | 讀取輔助自己印缺 lzma,跟鄰居「讀函式只回狀態」不同 | 折入第 8 組:讀取函式不印字,原因由呼叫端「讀不到(`<p>.xz`)」帶出,壓縮指令自己講缺 lzma;S15 對齊 |
| a2 | 架構對齊 | minor | 離開碼 rc1 當「已動手但失敗」、1 優先於 2,沒有先例 | 折入第 8 組:〈做法〉離開碼補一句為什麼跟鄰居不同 |
| a3 | 架構對齊 | minor | 刪原檔的指令不寫治理帳 | 折入第 8 組:成功(含只刪原檔)用既有 `_loop_gov_mark` 記 evidence-xz;S9 補斷言 |
| a4 | 架構對齊 | minor | 重用 `_write_refusal_reason` 超出它說明寫的範圍 | 折入第 8 組:說明文字列進範圍 4 一起更新 |
| a5 | 架構對齊 | minor | 回退腳本是第二份解壓判法,沒有條款綁它 | 折入第 8 組:承認是手動程序,加 REVISIT when-symbol 綁共用解壓 |
| a6 | 架構對齊 | minor | 擋下訊息出口沒指明、新函式沒名字 | 折入第 8 組:擋下走 `_say_block`;命名 `_evidence_xz_decompress`、`_snapshot_read`、`_spec_freeze_out_parts`、`cmd_loop_evidence_xz` |
| b1 | 邊界 | major | 凍結前檢查的 `--summary` 看不到只改內容的既有 100755 與符號連結 | 折入第 2 組 |
| b2 | 邊界 | minor | 副檔名比對大小寫敏感、清單缺常見腳本副檔名 | 折入第 2 組 |
| b3 | 邊界 | minor | 回放 ② 沒寫 rows 元素不是字串(TypeError) | 折入第 8 組:② 略過、不丟例外;S8 補一列 |
| b4 | 邊界 | minor | 落盤在 Windows 與 macOS 上不成立 | 折入第 1 組 |
| b5 | 邊界 | minor | 記憶體尖峰式子不是上界 | 折入第 8 組(同 s8) |
| s1 | 資安 | minor | 收尾 ④ 沒寫 `.xz` 新增與原檔刪除要一起進提交 | 折入第 8 組:指名路徑一起暫存、不用 `git add -A` |
| s2 | 資安 | minor | S5、S8 沒有「現場成立」的前置斷言 | 折入第 6 組 |
| s3 | 資安 | minor | 根目錄忽略 `*.tmp-wlf` 會藏掉筆記寫入的殘檔 | 折入第 7 組 |
| s4 | 資安 | minor | 升級順序漏了消費專案 repo 內那份 lumos | 折入第 8 組:升級順序補「先更新消費專案 repo 內那份」;不加提醒機制 |
| s5 | 資安 | minor | 回退腳本用 assert,`-O` 下失效 | 折入第 8 組:改 `if …: sys.exit(…)` |
| s6 | 資安 | minor | 讀側開 `.xz` 沒用防 FIFO 卡住的開檔法 | 放行:原檔的讀法本來就有同樣性質、不是新增的面;單人、AI 依序操作的威脅模型下不防本機刻意放 FIFO;席位自己也判放行等級 |
| s7 | 資安 | minor | 帳上比對沒處理中文 NFC/NFD | 折入第 8 組:兩邊過既有 `nfc()` |
| s8 | 資安 | minor | 解碼成文字的最壞量只算 124 MB 那份 | 折入第 8 組:〈資源〉照輸出上限算一次(約 2.5 GiB) |
| s9 | 資安 | minor | 凍結前檢查蓋不到改既有可執行檔內容與閘讀的 JSON | 折入第 2 組 |
| s10 | 資安 | minor | 「只會更嚴」漏了 fails 由可省略變必填 | 折入第 3 組:不抽輔助,`code-loop pass` 不變,這句整句改寫 |
| s11 | 資安 | minor | 壓縮指令 I/O 沒寫一律用驗過的路徑 | 折入第 8 組 |
| c1 | 正確性 | minor | 資料夾 fsync 在 Windows 一定失敗 | 折入第 1 組 |
| c2 | 正確性 | minor | 「spec_path 就是那一輪快照」帳上實測不成立 | 折入第 8 組:〈名詞〉〈現況〉〈範圍取捨〉改「多數是、也有帶計劃路徑的」並附實數 |
| c3 | 正確性 | minor | `_replay_git_blob` 加參數會讓既有測試翻紅 | 折入第 8 組:估計改動與範圍 4 列 `t_loop_replay_freeze_race_needs_note` |
| c4 | 正確性 | minor | S5 沒要求資安席那一步真的執行到;內容沒 CRLF;S8 第一輪沒資安席會空轉 | 折入第 6 組 |
| c5 | 正確性 | minor | 壓縮指令讀帳略過壞行 | 折入第 5 組 |
| c6 | 正確性 | minor | 修補差異的 archive_only 清單用錯範圍;範本第 2 步一句沒改 | 折入第 8 組(同 k4) |
| c7 | 正確性 | minor | 凍結前人工檢查覆蓋比條文窄 | 折入第 2 組 |
| c8 | 正確性 | minor | 重凍步驟依賴尚未修的「凍結接受非綠判定」 | 折入第 8 組:REVISIT when-status 綁那篇 Issue |
| c9 | 正確性 | minor | 四點文字精度(S7 sha256、Path 加字串、fails 缺鍵、忽略行) | 折入:一、二點第 8 組;三點第 3 組;四點第 7 組 |
| k1 | 合約 | major | `prov_path` 求值在 try 之外,含 NUL 時輕量審入口丟 ValueError | 折入第 4 組 |
| k2 | 合約 | major | 資安席一步對照沒說掛在哪,報告壞掉的席可能算涵蓋 | 折入第 4 組 |
| k3 | 合約 | minor | 凍結端判「原檔不存在」沒指定謂詞 | 折入第 8 組:用 `os.path.lexists`;S7 補斷鏈一列 |
| k4 | 合約 | minor | 範本 §3.1「重生審材核對」與「全部已提交變動」兩句沒跟著改 | 折入第 8 組:兩句列進範圍 6 |
| k5 | 合約 | minor | /tmp 審查用工作副本沒排除卷證 | 折入第 8 組:同樣加排除,列進範圍 6 與 S13 |
| k6 | 合約 | minor | 讀帳壞行靜默跳過,跟閘的 fail-closed 不同 | 折入第 5 組 |
| k7 | 合約 | minor | S5、S4 缺前置斷言(含 root 下 chmod 000 仍可讀) | 折入第 6 組 |
| k8 | 合約 | minor | 漏了 scripts/lumos 之外寫死讀快照的程式 | 折入第 8 組:〈現況〉補一條、〈要人裁〉補一項 |
| k9 | 合約 | minor | 「判定檔合法」寬嚴對不上;S3「兩塊」沒單位 | 前半折入第 3 組;後半第 8 組:每塊 1 MiB |
| k10 | 合約 | minor | 資料夾 fsync 在 Windows 必然 rc1 | 折入第 1 組 |
| g1 | 通才 | major | 資料夾 fsync 在 Windows 永遠失敗 | 折入第 1 組 |
| g2 | 通才 | minor | 大檔提醒印在記帳之後,沒說為什麼不能只靠 1800 行規則 | 折入第 8 組:補用途(事後提示,不是事前擋)與位置理由 |
| g3 | 通才 | minor | 抽判定檔讀法不必要,而且動到 `code-loop pass` | 折入第 3 組 |
| g4 | 通才 | minor | S5 沒有前置斷言;S7、S8 同理 | 折入第 6 組 |
| g5 | 通才 | minor | `prov_path()` 呼叫在不在 try 內沒寫 | 折入第 4 組 |
| g6 | 通才 | minor | 根目錄忽略殘檔跟「git status 看得到」論據衝突 | 折入第 7 組 |
| g7 | 通才 | minor | 〈不可逆〉「版控歷史取回」不實;〈回退〉沒寫怎麼列被壓的檔;macOS fsync 說太滿 | 折入第 8 組;末段併入第 1 組 |
| g8 | 通才 | minor | RETIRE-IF ① 第一天就成立、② 第二條件沒有查法 | 折入第 8 組 |
| g9 | 通才 | minor | 〈範圍取捨〉漏了「換新迴圈編號」的比較 | 折入第 8 組 |

分組與折法:

- 第 1 組 落盤(g1、c1、k10、b4、g7 末段):`<p>.xz` 用可寫方式開;`fcntl` 有 `F_FULLFSYNC` 就用、沒有退回 `os.fsync`;`_IS_WIN` 時略過資料夾落盤、不算失敗;〈不可逆〉照平台寫實,主要保證是「原檔在讀回驗證通過前不刪」;S11 補一列(把 `_IS_WIN` 設真、開資料夾丟 PermissionError,應 rc0 而且沒開資料夾);PRIOR-ART ⑤ 與〈依據來源〉補來源。
- 第 2 組 凍結前人工檢查(b1、s9、c7、b2):兩條指令換成一條 `git -c core.quotePath=false diff --raw --diff-filter=d <merge-base>..HEAD -- ':(top)governance/review-reports/'`;規則①新模式不是 100644 就停(含只改內容的既有可執行檔與符號連結),②副檔名像程式就停——照實寫成人工判斷、不分大小寫、清單是內部常數、不含 .rb .bat 等,拿不準就當程式;〈要人裁〉補「閘會讀的 JSON(回顧檔、修正紀錄、派工單)被改了不再送審」;S13 改成查一條帶 `--raw` 的指令、技能文件不再出現 `--summary`。
- 第 3 組 判定檔讀法改回最小(g3;連帶 s10、c9 第三點、k9 前半):不抽新輔助、不改 `code-loop pass`;壓縮指令直接叫 `_codeloop_pass_read_verdict(根, 編號, 這個迴圈的列)`,no-verdict 照常、其他一律 rc2,拿到判定後自己驗 rows 是字串清單;〈名詞〉〈範圍〉4、〈做法〉判定輪與兩種路徑檢查、〈實務隱患〉守衛面與相容④、估計改動、〈依據來源〉一起改;S10 補「rows 不是字串清單」;S18 保留(那支本來就 `limit=None`)。
- 第 4 組 讀側兩條要緊的(k1、g5;k2):(甲)`prov_path(帳上路徑)` 的求值留在 `_prov_read` 現行的 try 裡,S4 的 NUL 寫明用帶 `.resolve()` 的 prov_path;(乙)資安席一步的對照只掛在報告與快照兩鍵都 ok 的列上,有問題的列不解碼、不算看過;S5 補「報告指紋不符的資安席,快照涵蓋判定輪全部檔仍判沒看過、擋下」。
- 第 5 組 讀帳壞行(c5、k6):比照處置閘 `_loop_status_read` 與 `_codeloop_pass_rows`,先把 `bad=` 清單傳給 `_canary_ledger_rows` 走一趟,有壞行就 rc2(`_canary_ledger_scan` 不改);S17 補一列。
- 第 6 組 測試前置斷言(s2、c4、k7、g4):S5 寫明兩次輸出都含資安席「✓」行、第二次原檔不在而 `.xz` 在、資安席帳列引用被壓的快照,內容含 CRLF 與 `\xff`;S7、S8、S19 寫明走到 `.xz` 那條(第一輪要有資安席帳列);S4 無讀權限先斷言讀不了、root 下跳過。
- 第 7 組 忽略行(s3、g6、c9 第四點):`.gitignore` 兩行改成 `governance/review-reports/**/*.tmp-wlf` 與 `governance/review-reports/**/*.restore-tmp`,筆記寫入中斷的殘檔照舊看得到;〈中斷殘檔〉補怎麼找卷證資料夾裡的殘檔;S16 補卷證資料夾外不被忽略。
- 第 8 組 文件與小修(其餘逐條一句到位):見上表各列處置。

跟裁定的偏離與讀程式後補的細節(都沒有跟裁定衝突):

- 第 2 組:裁定的指令是 `git diff --raw <merge-base>..HEAD -- …`;計劃多加 `--diff-filter=d`——刪除那行的新模式是 000000,不濾掉會讓「新模式不是 100644 就停」對刪除誤停。修補差異的 archive_only 清單(c6)反而不濾刪除:被刪的卷證檔同樣在那份差異裡、要列。
- 第 3 組:`_codeloop_pass_read_verdict` 的簽名是 `(repo_root, loop, rows)`,不是只吃根與編號;rows 只用來組訊息裡印給人的 `--spec`(會做一次檔案存在判斷、不印字),壓縮指令傳 by_loop 裡那個迴圈的列;它回的訊息行是給 `code-loop pass` 的指引,壓縮指令不照印、自己講原因。
- 第 5 組:`_canary_ledger_scan` 不收壞行,計劃寫成「先用 `_canary_ledger_rows(帳, bad=…)` 走一趟、再叫 `_canary_ledger_scan`」,兩支都不改。
- b3:回放 ③ 現行對元素是 null 的 rows 也只接 ValueError(會丟 TypeError),是既有行為、不在這次範圍;計劃只保證 ② 不因這種列多出一種崩潰,沒改「兩種情形都紅」以外的說法。
- c8:Issue 的完成狀態值是 done 或 resolved(圖譜 Issues 實際用法),REVISIT 寫 `[when-status:Issues/凍結接受非綠判定=done|resolved][by:2027-06-11]`。
- a5:REVISIT 綁 `[when-symbol:scripts/lumos::_evidence_xz_decompress][by:2027-03-11]`,共用解壓上線那次推送就會被點名去對回退腳本。
- a6:裁定說「三支新函式」,第 3 組拿掉判定檔輔助後,三支是共用解壓、快照純讀、取片段輔助,另給壓縮指令本體一個名字。
- c2:編排者重數時「不同」1195 列與席位一致,另有 75 列沒帶 spec_path,一併寫進〈名詞〉。

## 先查世界

- PRIOR-ART:第 1 組——查了 macOS 的 fsync 與 F_FULLFSYNC、Windows 資料夾 fsync。CPython bpo-11877〈Mac OS X fsync() should really be fcntl(F_FULLFSYNC)〉:macOS 的 fsync 不保證把資料寫到實體媒體,Victor Stinner 建議在 `os.fsync` 文件裡寫 `fcntl.fcntl(fd, fcntl.F_FULLFSYNC)`;discuss.python.org〈Call F_FULLFSYNC in os.fsync for macOS〉指出 `os.fsync` 目前仍沒有替 macOS 做這件事;SQLite 在有 F_FULLFSYNC 的平台都用它。CPython bpo-43095:Windows 上把資料夾當檔開,CreateFileW 回 ERROR_ACCESS_DENIED、Python 丟 PermissionError,資料夾 fsync 的寫法搬不到 Windows;bpo-41106 提到 Windows 上對檔做 `os.fsync`(`_commit`)會順帶更新那支檔的目錄項。採用:檔用可寫方式開、macOS 有 F_FULLFSYNC 就用、沒有退回 `os.fsync`,Windows 略過資料夾那一步不算失敗,主要保證放在「讀回驗過才刪原檔」。來源:https://bugs.python.org/issue11877 ;https://discuss.python.org/t/call-f-fullfsync-in-os-fsync-for-macos/79332 ;https://bugs.python.org/issue43095 ;https://bugs.python.org/issue41106 ;https://docs.python.org/3/library/os.html#os.fsync
- PRIOR-ART:第 2 組——查了 git 官方的 diff 輸出格式。diff-format 文件:`git diff --raw`(與 diff-index、diff-tree、diff-files 共用的 raw 格式)每支改動的檔印一行,依序是冒號、來源模式、目的模式、來源與目的物件編號、狀態字母、路徑;新建時來源模式是 000000、刪除時目的模式是 000000;狀態 M 涵蓋「內容或模式改動」。git-diff 文件:`--summary` 只輸出延伸標頭的濃縮摘要(新建、改名、模式變動)。採用:凍結前人工檢查改看 `--raw` 的目的模式欄、加 `--diff-filter=d` 濾掉刪除,不再用 `--summary`。來源:https://git-scm.com/docs/diff-format ;https://git-scm.com/docs/git-diff ;https://web.mit.edu/git/git-doc/git-diff-tree.html
- 方向:要換 — 「凍結前人工檢查」連兩輪被點(r2 副檔名白名單太窄、r3 `--summary` 看不到只改內容的檔)而且這一輪有 major;官方格式文件寫明 `--summary` 只印新建、改名與模式變動,而 raw 格式對每支改動的檔都印新舊模式,所以把判斷依據從「摘要看得到的模式變動」換成「每支改動檔的目的模式」,副檔名那一半降成明講的人工判斷、不再假裝是清單比對;收貨的臨時 repo 重現也對得上(`--summary` 只印 n.txt、`--raw` 印出 100755 與 120000 兩支)。來源:https://git-scm.com/docs/diff-format ;https://git-scm.com/docs/git-diff
- 第 3 到第 8 組是本專案自己的函式重用、測試前置斷言與文件,讀程式核對,不另查世界。網頁內容只當資料。
