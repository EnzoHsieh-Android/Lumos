severity: major

先講結論:大方向(讀分岔點那一版、獨立宣告檔、簽名走基準線名單)對得上程式碼,引用的函式和常數我都開檔核對過,行為也跟 spec 說的一致。洞出在新補的「零層比對」、〈做法〉5 跟條款 S20 的互相打架,還有幾處補丁銜接的小缺口。

## c1 中間有多個 `/**/` 時,「各試一次」會漏掉零層組合
severity: major
blocking: 是(照字面實作會無聲漏判敏感路徑,而且寫對的清單會被誤報成比不到檔)
- spec 段落:〈做法〉3、〈做法〉1(中間的 `/**/` 最多 4 個)、S28。
引句:「再把每個 `/**/` 換成一個斜線各試一次」
- 具體輸入:宣告 `src/**/Payments/**/Models/**`,改動檔 `src/Payments/Models/X.cs`。
  - 照字面「每個各換一次」(單獨替換第 1 個、單獨替換第 2 個):兩個變體分別是 `src/Payments/**/Models/**` 和 `src/**/Payments/Models/**`。路徑 `src/Payments/Models/X.cs` 兩個都比不中,因為要兩個 `/**/` 同時塌成一層才中。
  - 反過來若讀成「全部一次換掉」:`src/a/Payments/Models/X.cs` 只塌第 2 個才中,這次又漏了。
  - 要不漏,得試 2^k − 1 種子集合,k 最多 4 就是 15 種。spec 沒講,S28 只測單一 `/**/`,測不出來。
- 後果:該升 high 的付款檔判成 standard。〈做法〉6 的比不到檢查用同一套比法,所以這條樣式還會被誤報成比不到檔。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79032` 的 `_glob_first_match` 只做「整條比一次、開頭 `**/` 去掉再試」。fnmatch 的 `**` 會變成 `.*`,所以 `a/**/b/**/c` 不會中 `a/b/c`,也不會中 `a/x/b/c`。

## c2 〈做法〉5 的總門檻跟 S20 與「列不出檔名」的分支互相矛盾
severity: major
blocking: 是(實作者得猜,S20 按字面實作會翻紅)
- spec 段落:〈做法〉5 開頭那句、第 4 個子彈、S20。
引句:「都只在這次範圍至少改了一支」
引句:「當清單讀到了而且不是空的、列改動檔名的 git 指令失敗,分級應是 high,理由說列不出改了哪些檔」
- 問題一:門檻是「範圍裡有沒有宣告檔、基準線檔、自動帳本以外的檔」,第 4 子彈卻正是檔名清單拿不到的情形,門檻算不出來。字面讀(算不出就不升)會讓 S20 紅,換成「算不出就當有」又沒寫。
- 問題二:門檻用哪份檔清單沒指明。`_pitfall_tier` 收到的 `files` 是從增刪行收的(file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81877`),不含純改名、只改權限,也不含 `.json`、`.md`。〈現況〉自己也說那份不能拿來比清單。若用它,S27 第二組「另外再改一支文件檔」就判不出來。
- 問題三:「自動帳本」沒定義。程式裡有兩套,`_BOOKKEEPING_FILES` 是 `docs/.*-log.jsonl` 與 `governance/anchor-baseline.json`,`_BOOKKEEPING_DIRS` 是 `governance/code-loop/`、`governance/review-reports/` 等卷證資料夾(file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:50349`、`:50370`)。含不含卷證資料夾,會決定「只修宣告檔但帶了審查卷證」那次推送會不會被自己卡成 high。

## c3 〈做法〉5 第 3 個子彈沒分「清單是空的」,跟第 2 點、第 4 個子彈不一致
severity: minor
blocking: 否(影響面小,在專案刻意寫空清單時才出現)
- spec 段落:〈做法〉5 第 3 個子彈。
引句:「有就升 high,理由句講是哪一種;沒有就不升」
- 具體輸入:孤兒歷史或本機缺提交的範圍,終點版宣告檔是 `{"paths": []}`(合法的空清單)。
  - 〈做法〉3 說「清單是空的就不跑這一步」,第 4 個子彈也明寫「讀到了、不是空的」才升。
  - 這一條照字面「有宣告檔就升」,空清單也升 high。
- S9 只測「有檔 / 沒檔」,沒測空清單。同一段裡第 3 個子彈的「有清單」「有宣告檔」兩種說法也沒對齊。

## c4 補進來的提醒與輸出有三個沒條款守的分支
severity: minor
blocking: 否(不影響升級判定,只影響提醒文字與印出安全)
- (a) 句尾只定了三種(〈做法〉7)。
引句:「句尾分三種:可信版本有清單的說」
  - 可信版本讀不懂、git 讀不出、沒有共同祖先、no-commit(改讀終點版)時,提醒句尾沒有對應。這些情形的 `state` 與 `pending` 怎麼填也沒講,S9、S19、S26 都沒測提醒行。
- (b) 〈做法〉6 比不到檔的樣式印出前有沒有過 `_kill_esc(hidden=True, wide=True)` 沒寫。
  - 〈做法〉4 只要求理由句的檔名與樣式過它,S15 只測檔名。
  - 樣式驗證用的 `_path_special_chars` 擋不到填充字,例如 U+3164(歸在一般字母 Lo)。所以樣式可以帶填充字,原樣印進「比不到」那行。
- (c) JSON 的 `hits`、`unlisted` 沒有上限。整批改名搬動時會是幾萬筆,而推送前掛鉤是把整份 JSON 收進 shell 變數(file: `/Users/enzo/harness/lumos-risk-paths/scripts/hooks/pre-push:597`)。

## c5 `_git_commit_exists` 的順序沒講,會誤傷空樹起點,why 值也對不上
severity: minor
blocking: 否(S19 結果仍是 high,但不寫順序,實作者可能做出每次新分支首推都被升級的行為)
- spec 段落:〈做法〉2、〈做法〉10、S19、S26。
引句:「讀任何一版之前先用 `_git_commit_exists` 確認那個提交在本機存在」
- 具體輸入:範圍起點是空樹 `4b825dc…`,那是 tree 物件不是 commit。
  - file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:13185` 的 `_git_commit_exists` 用 `sha^{commit}`,對空樹回 False。
  - 若實作者先對起點做這個檢查,再進 no-base 分支,所有空樹起點都會被當成「提交本機沒有」。專案只要有宣告檔就一律升 high,等於把 S19 的語意(空樹是真的沒有更早版本)吃掉。
- 另一處不一致:S26 的 `why = no-commit` 只在「本機沒有主線」那條路成立。有主線但起點物件不在本機時,`_lens_trusted_ref` 會先跑 `merge-base`,git 回 128,`why` 會是 `git-failed`(file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79676`)。spec 沒規定「存在檢查」要排在 `merge-base` 之前。

## c6 比不到檢查的預算單位低估成本,而且每次推送會重算好幾次
severity: minor
blocking: 否(是慢,不是錯;預算內仍算得完,只是推送變慢)
- spec 段落:〈做法〉6、〈實務隱患〉效能。
引句:「路徑數乘樣式數超過 200 萬就不查,並在輸出標明這次沒查」
- 預算只算「路徑數 × 樣式數」,沒算每條樣式的變體數。一條有 4 個 `/**/` 加開頭 `**/` 的樣式,每個路徑要比 15 個子集變體,每個變體再試「去掉 `**/`」一次,約 30 次 fnmatch。
- 在預算上限 200 萬格時,實際可到約 6000 萬次比對。
- 〈實務隱患〉說「每次分級多一次…列整棵樹」,但推送路上有四次獨立的程序會各算一遍:
  - 推送前掛鉤的 `pitfalls --json`(file: `/Users/enzo/harness/lumos-risk-paths/scripts/hooks/pre-push:597`)
  - high 時掛鉤的人讀版(同檔 `:609`)
  - 推送判定 `code-loop check` 內部的 `pitfalls` 子程序(file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:104671`)
  - 範圍不同時多出的第二次(同檔 `:104834`)
  - 「只在差異模式的分級裡呼叫一次」只是單一程序內一次。預算建議改成按變體數算,或把算好的結果在同一次推送內共用。

## 已讀、無發現的部分
- 〈現況〉各條:`_lens_trusted_ref`、`_trusted_decl_ref`、`_lumos_config_at_ref`、`_arch_legacy_at`、`_waive_origin_tty`、`_kill_esc` 的 `hidden` 與 `wide` 參數、`_anchor_files_for`、`cmd_anchor_verify` 沒基準線回 0,都跟程式一致。`_kill_esc` 輸出的 `\u202e`、`\u3164` 格式也跟 S15 一致。
- 〈做法〉9 錨點名單、S13、S14、S18、S34、S35:
  - 沒有基準線也沒有宣告檔回 0,原有的逐檔比對能擋內容改動與刪除。
  - `anchor-approve` 這一對不在本機帳分流名單,`origin` 欄會進版控帳(file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:2354`)。
- 〈做法〉8 掛鉤固定句:全 repo 只有 `scripts/hooks/pre-push:607` 一處印「程式碼裡有高風險寫法」,S25 對得上。
- 〈實務隱患〉第 3 條(分支開出去後主線才加清單):我追過 `_lens_trusted_ref` 與 `_push_range_start`,這條推論成立。
- 預期值表 S1 到 S35 逐列對〈做法〉推演,除上面 c1、c2、c5 牽涉到的列以外都推得出來。
- 條款裡的 `[test:…]` 對應的測試名,我沒逐一核對是否已存在,這是設計審,實作時才補。

最嚴重的等級:major;blocking 共 2 條(c1、c2),其餘 4 條 minor 都不 blocking。
