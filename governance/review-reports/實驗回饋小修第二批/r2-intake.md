# r2 收貨紀錄:實驗回饋小修第二批

四席收齊後一次從逐字稿存入;report-normalize 四份都已正規化、quote-check 全數錨定。

## 分組與重現

| 組 | 發現 | 重現 |
|---|---|---|
| 工具副本與裁判檔 | W1 H1 H2 H3 K2 B4 | W1、H2、K2 HIT:讀 `_vendored_state` 的說明,舊安裝沒有指紋清單,照計劃「起點沒有清單」就豁免。H1 HIT:照計劃文字,濾完為空就回沒改動的早退在 `_sc_history` 之前,只刪 hook 會被放掉。H3 HIT:讀 `ANCHOR_FILES` 含 `scripts/test_lumos.py`,它也在 `_VENDORED_TOOLKIT`。B4 HIT:`_vendored_state` 只回集合不回指紋值,`_json_at_ref` 對不存在與壞檔都回 None |
| 派工單形狀與席名 | W2 B1 H4 K1 B3 K5 H5 W3 | W2、B1、H4、K1 HIT:機械數卷證 `governance/review-reports/*/*dispatch*.json`,頂層同時有 `auditor` 與 `seats` 陣列的 23 份;`_roster_dispatch_entries` 先判 `auditor`。B3、K5 HIT:席名欄位語意不同(`seat` 常寫鏡頭、`auditor` 是完整席名)。H5 HIT:讀 `t_s1_seat_check_bad_dispatch` 含頂層 `[]` 斷言 rc2;`t_s1_seat_check_preflight_order` 以 AST 單獨抽出 `cmd_seat_check`。W3 HIT:照計劃文字最外層有材料就不看那席 |
| 材料路徑與出界 | H6 W4 K3 | H6 HIT(採席位實測數字:從 repo 根解得到約九千條、從派工單目錄約五百條)。W4 HIT:照計劃文字,退回時沒有任何記錄。K3 HIT:照計劃文字,部分讀不到仍判出界 |
| Robolectric 註記 | K4 H8 H7 | K4 HIT:實跑計劃那條貪婪正則,8000 個重複 `@Config(` 一行 1.83 秒;兩步判斷 32000 個 0.002 秒,三種寫法判斷結果正確。H8 HIT:措辭。H7 HIT:舊計劃有規格閘留痕 |
| 空樹與放行 | B2 W5 K6 | B2 HIT:讀 test-guard `--diff` 只比完整 40 碼。W5 HIT:放行鍵是行指紋,空樹範圍下任何一行都是改到的行。K6 HIT:讀 `cmd_lint_waive`,`--all` 單獨會走確認路徑 |

## 先查世界

- PRIOR-ART: 第三方或工具帶進來的檔不進統計,但推送閘、CI 這類「守門的設定」改動照樣要人看——GitHub Linguist 的 vendored 標記只影響統計與差異顯示(https://github.com/github-linguist/linguist/blob/main/docs/overrides.md );GitHub 的 Actions 安全強化指南建議用 CODEOWNERS 盯住工作流程檔的改動(https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions )。採用:原封不動的工具副本不進擴散與相對量;裁判檔只豁免「這次新增、內容跟安裝時一樣」的副本,換掉、刪掉守門的檔照舊點名。
  - 方向:要換 — 第一輪「裁判檔照看未濾清單」讓第一次推送照擋,第二輪「比對起點與終點指紋清單」被舊安裝、刪除、錨點檔三種情境打穿;換成不看指紋清單有沒有、只看起點那一版有沒有這支檔(既有 `_vendored_state` 的存在集合),同一條規則涵蓋這三種情境。來源同上兩個網址。
- PRIOR-ART: 報告對應到審查員只做完全比對、對不上就要人指定(GitHub CODEOWNERS 的完整模式比對,https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners );設定檔裡的相對路徑以設定檔目錄為準(Docker Compose,https://docs.docker.com/reference/compose-file/build/ ),但本 repo 卷證實測多數派工單寫成 repo 相對路徑,所以先目前目錄、再派工單目錄,並在輸出列出實際讀到的路徑。
  - 方向:對 — 完全比對、對不上就要人指定的方向不變;這輪的發現是判形狀的優先序與席名取欄位的細節。來源同上兩個網址。
- PRIOR-ART: 正則回溯造成的平方時間是已知風險,做法是避免可能大量回溯的貪婪比對、改成線性的兩步判斷(OWASP ReDoS 說明,https://owasp.org/www-community/attacks/Regular_expression_Denial_of_Service_-_ReDoS )。採用:先找 `@Config(`,再從那裡往後找。
- PRIOR-ART: 同一種輸入字串在不同指令要有同一種解讀,把辨認寫成一支共用函式(本 repo 架構對齊席慣例,`_lens_range_ok` 就是範圍格式的共用辨認)。

## 新增機制的最小解檢查

- 放行事件多記 `diff` 欄:最小解是不記;但空樹範圍讓任何一行都能放行,不記的話事後分不出這筆放行是拿哪段範圍算的。只多一個欄位,不加新判斷。
- `resolved` 欄:最小解是不記;退回第二個目錄時可能讀到同名的另一支檔,不記就看不出。只是把實際讀的路徑印出來。
- 空樹辨認共用函式:不是新機制,是把只寫在一處的辨認抽出來讓 `test-guard --diff` 共用。

## 處置

23 條全部折入計劃(〈範圍〉第 1 到 5 項重寫、條款 S1 到 S9 重寫、預期值表重寫為 50 列、〈天花板〉補 6 到 8、〈實務隱患〉補 roster 觀測變化)。沒有放行、沒有重現不到的條目。

## 修補因果

這輪 23 條裡,W1、H1、H2、H3、K2、B4 是第一輪折入後鏡像補「工具 hook 第一次裝進來不點名」那條規則帶進來的;W2、B1、H4、K1 是第一輪折入「抽 `_roster_dispatch_entries` 共用」帶進來的(原樣抽出它的判斷順序);K3、W4、H6 是第一輪折入「材料兩層解、讀不到不判出界」帶進來的。其餘是既有計劃本來就有的缺口。
