severity: major

附加段:有。固定席節點是 Systems/guard-kill 的兩條合約。
- rc 優先序合約:這份設計沒動 `survived→rc1、drifted/abort/error→rc2` 的判法。新增的同名與表有錯錯誤列走既有的 `error` 路徑,不影響。
- `--json` 純度合約:共用工作樹的 `on_keep` 照舊印到 `_keep_out`,未提交警告照舊在 `as_json` 時走 stderr,不影響。

整份對照 `scripts/lumos` 讀完。我試過的輸入多半對得上:逐列回呼取 `marks[-1]` 的時機、`_kill_merge_*` 以平台名為鍵的字典、`_cache_path` 取指紋表的鍵、`_choice_line_modules` 兩端同一個算法,都沒找到錯的輸入。找到下面四條。

## F1 依覆蓋判存活的捷徑會繞過被拒的同名測試,把該判跑不出結果的行判成存活
severity: major
blocking: 是——照字面實作會對「被同名測試守著」的行寫出存活,跟 spec 自己的合約相反。

- spec 位置:〈選擇點端〉組配方與判定、〈實務隱患〉守衛面第一條。
- 引句:「同名、表有錯、索引不完整、兩邊分組不一致四處都判跑不出結果或擋下,不判存活也不判殺掉」
- 重現:
  1. 例設定開覆蓋(`coverage: true`、任務是 `testDebugUnitTest` 形狀)。
  2. 行 C 被 `zeroIsRejected`(同名跨模組,被拒)與 `checkoutOnly` 守著。
  3. 組配方時,被拒的那支只在 `p["rows"]` 記一列 `模組指令表:` 開頭的錯誤,不進 `p["plats"]`。
  4. `checkoutOnly` 所在組交回覆蓋資料,分類是 `none`(沒有條款綁的測試經過這一行)。
  5. `reach_done` 只看 `p["cov"]`,`none` 時直接呼叫 `cov_judge`,寫一筆「存活:沒有條款綁的測試經過這一行」,帶 `cov:` 前綴的 tests_sha,而且不跑壞法。
  6. `cov_judge` 不看 `p["rows"]`,所以被拒測試的錯誤列永遠進不了判定。
  7. 結果:這一行記存活。spec 的承諾是跑不出結果,理由是被拒的測試可能正是守住這一行的那支。
- 後果:帳上的訊息變成「沒有測試經過」,與事實不符。下次執行時,依覆蓋判的存活列只比 `cov_sha` 與 `modules`(被拒測試不計入 `modules`),照舊帶過去;改名後 `tests_sha` 變了才重跑。
- 〈判定〉那一條只改了 `_choice_kill_judge`,沒碰 `cov_judge`、`_resolve`、`reach_done` 這條路。
- S3 預期值表那兩列都沒開覆蓋,抓不到這條。
- 佐證:
  - file: `scripts/lumos:97369-97395` `reach_done` 的 `none` 分支呼叫 `cov_judge`,沒有檢查 `p["rows"]`。
  - file: `scripts/lumos:97397-97418` `cov_judge` 直接設 `p["done"]`、寫存活事件。
  - file: `scripts/lumos:97121-97123` 被拒或不在 repo 的測試只寫進 `p["rows"]`,不進 `p["plats"]`。
- 缺口:spec 沒寫「依覆蓋判的捷徑也要看有沒有被拒的測試」。

## F2 S12 第 4 列的輸入造不出來,而且它的預期值分不出實作有沒有做對
severity: minor
blocking: 否——只影響測試設計,實作行為不會因此做錯。

- spec 位置:〈預期值表〉S12 第 4 列(同名那一組是最後一個組)。
- 引句:「同名那一組是這個平台走訪到的最後一個組」
- 重現:
  1. 引擎的分組字典照配方第一次出現的順序插入。
  2. 配方依序是 `moneyOnly`、`zeroIsRejected`、`cartOnly`,再加一條 `zeroIsRejected`。
  3. 第四條配方只會 `setdefault` 進已存在的同名組,走訪順序是 money、同名、cart,最後一組是 cart,不是同名那組。
  4. 要讓同名組最後走訪,配方得排成 `moneyOnly`、`cartOnly`、`zeroIsRejected`。
- 另外,預期值「只開一棵樹、引擎回來之後樹已收掉」在最後一組沒用到樹時,即使實作漏掉「最後一組收前面的樹」,也會因外層 `finally` 全收而照樣成立。這一列驗不到它宣稱的行為,只有「後面還有別的平台要開新樹」時才看得出差別。
- 佐證:file: `scripts/lumos:33748-33754` 用 `groups.setdefault(...)` 建組。

## F3 〈不做〉宣稱同一時間只開一棵樹,但平台交錯時會同時開兩棵
severity: minor
blocking: 否——只是資源與說明不準,不影響判定。

- spec 位置:〈不做〉第二條(不設模組組數上限)。
- 引句:「同一個程序裡各組依序跑、同一時間只開一棵樹,組多只會跑得久」
- 重現:
  1. 配方順序是 `android` 無模組、`ios` 無模組、`android` 模組(例如一般殺傷力驗證用真配方,跨平台)。
  2. 分組字典的走訪順序是 (android, None)、(ios, None)、(android, core/money)。
  3. android 最後一個組是第三個,所以走到 ios 那組時 android 的樹還開著。
  4. ios 另開自己的樹,同時開著兩棵。
- 這條跟〈共用工作樹〉的「走訪順序不改」自洽,但 spec 的資源說明和 S6「前一個平台的樹收掉之後才開下一棵」都只在每個平台一組時成立。S6 的輸入是兩平台各一條配方,測不到這種情形。
- 佐證:file: `scripts/lumos:33758-33762` 走訪組之前沒有按平台歸併,`groups.items()` 就是第一次出現的順序。

## F4 截斷時點名跨組的條件把「只有預先寫入的錯誤列」的行也算進去
severity: minor
blocking: 否——只是多印一句不準的提示,不影響判定。

- spec 位置:〈選擇點端〉截斷時點名跨組沒到齊的行(`cross_left`)。
- 引句:「清單不是空的就往標準錯誤印」
- 重現:
  1. 行 L 被 `zeroIsRejected`(被拒)、`checkoutOnly`、`cartOnly` 三支守著。
  2. 被拒那支的錯誤列在 `add()` 組配方時就預先寫進 `p["rows"]`。
  3. 總時限在第一組開跑之前到。
  4. L 滿足「已經有列、還沒結案、組鍵不只一個」,被點名成「前面幾組的結果沒有留下」。實際上一組都沒跑過。
- 預先寫入的錯誤列與引擎真的交回的列在 `p["rows"]` 裡分不出來。判斷「前面幾組跑過」應該看真正來自引擎的列,而不是 `rows` 非空。
- 佐證:file: `scripts/lumos:97121-97123` 被拒或不在 repo 的測試在 `_recipes` 階段就寫進 `p["rows"]`。

最嚴重等級:major,blocking 共 1 條(F1)。
