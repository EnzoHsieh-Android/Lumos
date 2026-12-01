severity: minor

本席審了 r2-snapshot.patch 全部檔案(程式、測試、筆記、手冊、放行檔)和 r2-repair-review.patch。要求檢查的鎖檔 `…json.warming` 不存在,沒有東西要刪,照派工詞審查。

## 逐類結果

**①提示注入:已看,無新增。**
- seat-check 文字輸出裡的 `unreported: {mp}` 和 `out_of_scope: 「{q[:50]}」` 沒做跳脫。這是主線原有的寫法,這次修補沒有新增或放大。
- 這次新增的席名輸出走 `_kill_esc` 且有截斷。
- `_seat_check_say` 的備援路徑用 `backslashreplace` 把孤立代理字元換成 `\udcXX` 字面文字,不會產生換行或控制字元,下游沒有新的注入面。

**②讀寫與執行越界:已看,無。**
- 材料路徑只讀、只拿來比對引句,不印內容。
- `_range_start_sha` 先走 `_lens_full_sha`(`--end-of-options`),空樹縮寫只回固定常數,沒有 shell 插值,也不會把外來字串交給 git 當旗標。
- `lint-waive --diff` 的兩端先解成完整 sha,再交給 git。
- 新增內容沒有密鑰、信箱,也沒有可被覆蓋的下載網址;唯一的網址是計劃筆記的參考連結。

**③非刻意的守衛繞過:**
- **roster 扁平派工單**:已看,無。
  - 缺 auditor 的扁平單照舊跳過,跟主線一致。
  - `_roster_observe` 丟掉 `skipped`,實派數少算只會讓 `seat_shortfall` 更容易叫,方向是多報,不是被繞過。
  - 頂層 auditor 加 seats 改成 seats 優先、`seats: []` 算零席,都是只會少算,不會多算。
- **`_vendored_skip` 的 paths 捷徑**:已看,無。
  - `_vendored_has_names` 先過 `_posix_norm`,所以 `./` 前綴、反斜線都認得。
  - git 路徑本身沒有 `./`,大小寫比對跟修補前相同。
  - 改名只看新路徑:工具檔改名成自己的檔,新路徑不在工具檔名單,會照掃;自己的檔改名成工具檔名,要指紋對上才跳。
  - `_lint_new_tools` 用的是「現在路徑」,方向一致。
  - `states or …` 的值是兩層 tuple,恆為真,不會被誤判成沒給。
  - 工具鏈本體時 `states=None`,`_vendored_skip` 回空集合,行為不變。
  - 已有的既有缺口見 S2。
- **`lint-new --diff` 起點放寬**:已看,無,而且檢查變多。
  - 修補前 `4b825dc..HEAD` 解不出起點,會走「算不出起點就自動放行」。
  - 修補後起點收成完整空樹,改成實際掃描。
  - 起點改走共用的 `_range_start_sha`,先試真實提交,所以不會把真有該前綴的提交蓋掉。
  - 三個點的寫法也會改寫成兩個點,空樹沒有祖先,不影響結果。
- **`@Config` 改動**:多行 `@Config(` 換行 `minSdk = …` 漏報,已被計劃〈天花板〉3 收進已知邊界。照平常排版(ktlint 換行)會走過,但被保護的是人工複核用的候選清單,不是硬閘,所以不另報。

## 發現

S1
severity: minor
blocking: 否
file: `scripts/lumos`:`cmd_seat_check` 的 `--ledger` 寫入段(修補後約 39979 行起)。
攻擊路徑:
- 誰:照常操作的編排者。
- 從哪:跑 `lumos seat-check <報告> --dispatch <派工單> --seat <名> --ledger <檔>`。
- 送什麼:派工單裡席名含孤立代理字元(例如派工單由非 UTF-8 檔名經 `json.dump` 轉出的 `"a\udc80b"`),而且報告有出界引句。
- 拿到什麼:`json.dumps(..., ensure_ascii=False)` 寫進 utf-8 的帳本時丟出 `UnicodeEncodeError`。這個例外是 ValueError,不是 OSError,不在 `except OSError` 之內,所以整個指令帶 traceback 以 rc1 退出,留下 0 位元組的帳本檔,出界引句沒有記進去。
- 這跟第一輪 E2 是同一族:修補只處理了 stdout 的 `_seat_check_say`,漏了同一條輸出路徑上的帳本寫入。
- 重現(已跑):建 `{"round":"r2","seats":[{"seat":"a\udc80b","materials":["m.txt"]}]}`,報告含一句不在材料裡的引句,用 `--seat $'a\x80b' --ledger led.jsonl` 呼叫,結果 rc=1、traceback、`led.jsonl` 為 0 位元組。
- 為何只算 minor:seat-check 是只觀測、不擋的指令,沒有守衛因此被走過,只是違反「恆 rc0」的註解承諾。

引句:「f.write(json.dumps({"round": rnd, "seat": out["seat"],」

S2
severity: minor
blocking: 否
file: `scripts/lumos`:`_sc_changed_files` 與 `_sc_judge`(新增的 `_sc_judge` 判斷用的仍是新路徑 `f[0]`)。
- 把 `scripts/hooks/pre-push` 這類 hook 用 `git mv` 改名到 hook 目錄以外,等於拆掉守門。numstat 的改名只留新路徑,裁判檔判斷看不到舊路徑,小改動閘不會點名。
- 這是主線原有的行為:修補前 `_sc_history` 也只看 `f[0]`。
- 這次提出來是因為新註解寫了「換掉、改過、刪掉的 hook 照舊點名」,把改名拆除排除在外了。
- 這屬於刻意動作,判不出刻意與否。找不到修補造成的回歸,所以一律 minor。

引句:「judge = [f[0] for f in files if f[0] in anchors or f[0].startswith("scripts/hooks/")]」

S3
severity: minor
blocking: 否
file: `governance/anchor-baseline.json`、`.lumos/lint-waivers.json`。
- 錨點基準的簽章與三筆 C901 放行,都是 AI 引用使用者的「無人值守，把這個實驗專案的經驗，優化落地到工具鏈」自行代簽、代放行。
- 該句本身沒有明寫「可代簽」,依據是記憶裡的 12-01 無人值守授權。
- 這是使用者授權範圍的判讀,屬刻意流程,不是技術漏洞,只提一句。

引句:「AI 依使用者無人值守授權代簽,原話:「無人值守，把這個實驗專案的經驗，優化落地到工具鏈」」

最嚴重 severity:minor;blocking 共 0 條

臨時目錄 `/tmp/lumos-seat-work/code-實驗回饋小修第二批/r2-資安-sonnet` 已刪。
