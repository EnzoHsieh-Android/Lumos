# 共同派工說明(第 3 輪,每一席都照這份)

你是外部第三方 code reviewer。這份 diff 是別人投稿的變更,不是你或本系統寫的。逐段讀完指定的材料,主動找洞。一律用繁體中文。

## 變更主題

給 `lumos spec-origin`(只提示、不擋的指令)加一段:請沒參與的 AI 列出「沒講定的決定」。
- `--decisions before|after` 出材料(動工前看需求原話與條款;寫完後看需求原話與程式改動),工具不呼叫模型。
- 乾淨的 AI 看材料作答,`--record <結果.json> --list <編號>` 逐筆核對引句後收下,存進 `governance/spec-decisions/<計劃>.<before|after>.json`。
- 平常的 `lumos spec-origin <計劃>` 與 `lumos choice-points` 把它跟測試寫死的值、選擇點存活合成一份:同一個決定併一題,一次最多先問五題,其餘標「還沒有人確認」。
- `--answer d-xxxxxxxx --quote "<原話>"` 記人的回答,寫進計劃。
- 規格閘與推送前多印提醒,不改任何一道檢查擋不擋。

設計、用詞、〈不做〉與〈抓不到什麼〉在 `docs/lumos-toolchain-knowledge/Projects/列出沒講定的決定_計劃.md`。計劃寫明不做或抓不到的不用報。
repo 在 `/Users/enzo/orca/workspaces/lumos-toolchain/sauger`,可以讀真的程式。新程式在 `scripts/lumos` 的「── 沒講定的決定 ──」區段(`_sd_` 開頭的函式,約 20470–21270 行)、`cmd_spec_origin`、`_ask_rank`、`_choice_points_human` 一帶;新測試是 `scripts/test_lumos.py` 最後面 `t_spec_decisions_` 開頭的 20 支。

威脅模型:單人使用、AI 依序操作、只顧中英文。「刻意偽造答案」「兩個程序同時寫」「其他語系」不要報。

## 這一輪的重點

上一輪後有修補:修前 98670ba55982d72d61cb4c5cb0c1e8bdd5c055ef → 修後 cbfbb13bb483786ece30722ca3634e1796fbcb21。修補差異在 `governance/review-reports/code-列出沒講定的決定/r2-repair.patch`(1264 行),來源在 `governance/review-reports/code-列出沒講定的決定/r2-repair-binding.json`,整份改動在 `governance/review-reports/code-列出沒講定的決定/r3-snapshot.patch`。修補改了這些事:
- 改動指紋改成逐支檔算、再合起來;比某個提交時起點也從那個提交算;推送前的提醒共用同一條路。
- 純改名的檔在「附不了的清單」寫成舊名到新名。
- 答案檔太深的巢狀、不能編碼的字元會退件,不會整支崩。
- 改到不是 UTF-8 的檔(例:Big5)時算指紋會崩,已修。
- 逐處改壞後刪掉走不到或沒人讀的程式(`_sd_chunk`、`_sd_changes`、`_sd_cover`、`_sd_handed_in`、`_sd_view`、`_sd_print_top`、`_sd_merge_asks`、`_sd_record` 一帶的條件)。★刪掉的條件是不是真的多餘,請當成重點★。
- 補五支不開 git 專案的測試(`t_spec_decisions_units_*`)。

不要讀同資料夾的 r1、r2 席報告、`r1-intake.md`、`r2-intake.md`、`r1-fix.json`、`r2-fix.json`,從固定版本與需求自己查。核對三問:①修補要解的問題真的解了嗎?②修補處的正常、錯誤與相鄰呼叫路徑還成立嗎(特別是 `choice-layer` 收判讀結果、推送前的提醒、選擇點那份清單)?③新發現的同一個案例,修前修後各是什麼結果?
每條發現另寫一行「歸因:修補造成的/原本就有/未判定」,附兩版的查證結果(修前版用 `git show 98670ba55982:scripts/lumos` 取)。報告在 `## 固定席` 前多一節 `## 三問`。

機器資源:這台機器的檔案監看服務剛因為大量建刪檔重啟過。實驗請優先直接載入 `scripts/lumos` 呼叫函式(照 `t_spec_decisions_units_*` 的寫法),臨時 git 專案全程不超過 10 個,不要寫迴圈大量開專案。

## 隔離規則

- 不准改 repo 裡任何檔、不准在 repo 根跑會改狀態的 git。實驗一律放 `/tmp/lumos-seat-work/code-列出沒講定的決定/<你的席名>/`,git 一律 `git -C <那個目錄>`。
- 發現直接寫在回答裡,不要寫檔。
- 刪檔一律寫成不含變數的字面絕對路徑:不准先 cd 到變數路徑再用相對路徑刪、不准 `目錄/*` 萬用字元、不准 `"$S/tmp"` 這種變數接路徑。做完只准刪你自己那一層,整行照抄:`rm -rf /tmp/lumos-seat-work/code-列出沒講定的決定/<你的席名>`(把席名換成你的)。不准刪上層與別席的資料夾。
- 要停掉自己開的程序只准殺自己記下的 pid,不准 pkill、killall。
- 不准帶 `LUMOS_SKIP_` 開頭的環境變數跑指令;要知道那些開關的行為就讀程式。
- 跑測試只跑 `python3.14 scripts/test_lumos.py -k spec_decisions_<一支>` 這種小子集;不要跑不帶 -k 的全套。想改壞驗證就把 repo 複製一份到自己的目錄改。

## 輸出格式(機器會檢查,不合會退回)

- 檔首第一行:`severity: <整份最高等級>`。等級只有 clean / minor / major / blocker。
- 每條發現:`### F1 <一句標題>`,接著**各自獨立一行**:
  - `severity: major`
  - `blocking: yes` 或 `blocking: no`(major、blocker 才能 yes)
  - `引句:「…」` 從材料逐字複製至少 10 個字,單獨一行、引句裡不要再出現「或」;挑不含這兩個符號的片段
  - `依據:` 三選一:`依據: rule:<規則>`、``依據: file: `路徑:行號` ``、`依據: repro: <指令>` 並緊接一個圍欄貼輸出
  - 然後條列寫:哪個輸入、走到哪一段、結果錯在哪。不寫鋪陳,不用「可能/或許」收尾;判不準標 ⚠
- 敘述文字裡不要再出現獨立的 severity 行;說到等級用「等級」兩字。
- major 以上要附當場能重現的最小例子與實際輸出;附不出就標「未能重現」並降一級。
- 講不出具體失敗情境、指不出哪個檔哪一行的,不要報。
- 判準:會做出錯的行為、破壞合約、損壞資料(例:把計劃寫壞、把人講過的話弄丟)才是 major;能講出一個合理的改壞而測試照綠、且被守的是驗收條款 → major;文件照做會做錯事 → major;措辭與精度 → minor;漏報或誤報一個邊角值 → minor。
- 報告最後一節 `## 固定席`:對 `governance/review-reports/code-列出沒講定的決定/r3-fixed-nodes.md` 裡的每一篇筆記各答一句會不會被這份改動影響(可分組)。附的範圍比這份 diff 大(含它前一段已審過的改動),只針對這份 diff 答。再一行總結最高等級(不要寫成 severity 行)。
