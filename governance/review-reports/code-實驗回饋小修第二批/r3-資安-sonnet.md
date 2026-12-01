severity: minor

派工詞指定的 `r3-snapshot.patch` 和 `r3-repair-review.patch` 不在席目錄。我在 `/Users/enzo/harness/lumos-lab-fixes2/governance/review-reports/code-實驗回饋小修第二批/` 讀到這兩份。程式部分另外對照 `/Users/enzo/harness/lumos-lab-fixes2/scripts/lumos` 現況核對。

逐檔結論:程式、測試、筆記、手冊、放行檔都看過。放行檔 `.lumos/lint-waivers.json` 只多三筆 C901 放行,無密鑰或信箱。筆記與手冊只有公開文件網址(GitHub、Robolectric、OWASP 等),無密鑰、無信箱。

## S1 seat-check 的跳脫只跳字串,非字串的 seat、round、lens 原樣進輸出和帳
severity: minor
blocking: 否

- 誰:寫派工單的人,或照常產派工單的 AI。
- 從哪:`lumos seat-check <報告> --dispatch d.json`,加 `--json` 或 `--ledger`。
- 送什麼:派工單裡 `"seat":["\udc80"]` 這類非字串值(陣列或物件裡帶孤立代理字元)。
- 拿到什麼:`esc()` 對非字串直接放行,跳脫這一關被走過。
  - `--ledger` 寫帳時 `UnicodeEncodeError` 崩潰,出界帳寫到一半中斷。
  - `--json` 輸出時 `UnicodeEncodeError` 崩潰,不是預期的 rc2 擋下。
  - 我本機重現了兩條路徑的 traceback。
- 為什麼只標 minor:
  - 控制字元、換行在 JSON 輸出和帳裡會被 `json.dumps` 轉義,所以沒有注入派工詞的路。
  - 這是觀測指令,崩潰也不放行任何閘。
  - 先前版本也有同樣崩法,這輪修補沒修掉這一類。
- 修法:`esc` 對非字串先轉成字串再跳脫,或非字串的 seat、round、lens 直接 rc2 擋下。

引句:「def esc(v):
        return _kill_esc(v) if isinstance(v, str) else v」

## S2 超深巢狀的錨點清單被當成讀不到,錨點檔不再被當裁判檔點名
severity: minor
blocking: 否

這是推論,不是照常操作會走到的路徑。

- 誰:要改 `governance/anchor-baseline.json` 的人。
- 從哪:把該檔寫成超深巢狀 JSON。
- 拿到什麼:`_sc_judge` 的 `anchors` 變空集合,只剩 `scripts/hooks/` 前綴會被判,錨點檔改動不再被點名。
- 為什麼只標 minor:
  - 要刻意偽造裁判檔本身,屬使用者裁定的範圍外。
  - 「讀不到」改成放行,而 `OSError` 本來就是同樣放行,所以這次沒有新增放行面。
- 備註:`_sc_judge` 自己的 docstring 把錨點檔和 hook 並列為裁判檔。這個放行面值得在筆記裡寫一句。

引句:「except (OSError, ValueError, AttributeError, RecursionError):   # 超深巢狀當成讀不到(代碼審 r2 E2 同類)」

## 逐類已看,無
- ① 提示注入:無。
  - seat-check 輸出裡的席名、報告檔名、材料路徑、引句、例外訊息、`--seat` 與 `--diff` 的錯誤訊息,都先經 `_kill_esc` 跳脫,只剩 S1 那個非字串缺口。
  - `lint-waive --diff` 寫進放行檔的 `diff` 欄位,程式沒有任何地方讀它;且必須通過 `_lens_range_ok`(不以 `-` 開頭、無空白)並解得到提交。
  - 寫進越界帳的引句和席名已跳脫,下游讀帳不會拿到控制字元。
- ② 讀寫與執行越界:無。
  - 材料路徑可以是絕對路徑或 `..`,但只拿來比對引句是否錨得進,內容不印出,沒有外洩。
  - `_lens_full_sha` 用 `--end-of-options`,`--diff` 的兩端不會被當成 git 旗標。
  - 沒有新的 shell 插值,沒有可被環境變數覆蓋的下載網址,沒有新的密鑰或信箱。
- ③ 一步繞過守衛:無。
  - 改名看舊路徑:把 `scripts/hooks/x` 改名搬走,舊路徑在起點存在、不在「新增」集合,仍被點名,我沿程式確認過,沒有一步走過裁判檔的路。
  - RecursionError 處置:seat-check 回 rc2、roster 算跳過,都不是放行,與壞損 JSON 同一處置。
  - 空樹起點:`_lint_new_verdict` 改成起點是空樹就一律改寫成完整空樹,沒有新增繞過。
  - 工具副本豁免只收「終點原封不動、起點沒有這支檔」,被改過、被換掉或舊安裝的第一次更新都照舊點名。
  - 這輪沒有新增 `LUMOS_SKIP_*` 或環境變數入口。
- 範圍外,順手一提:要偽造「與工具副本一模一樣」且起點沒有的檔才能豁免,屬刻意多步偽造。

最嚴重 severity:minor;blocking 共 0 條

臨時目錄 `/tmp/lumos-seat-work/code-實驗回饋小修第二批/r3-資安-sonnet` 已刪。
