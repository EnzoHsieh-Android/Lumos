severity: minor

整體結論:修補後的功能宣稱逐句對得上 `scripts/lumos`,中英版 71 列一致,`--check` 通過,新檢查改壞會失敗。只有一條措辭精度的 minor。

## C1 「2026-12-15 起」讀起來像所有計劃,程式只對「新計劃」生效
severity: minor
blocking: 否
file: README.md:162、README.en.md:162
失敗場景:讀者會以為 12-15 之後,任何計劃跑規格閘或推送前,只要範圍項沒有條款就擋。程式判「新計劃」看的是計劃日期(`created` 與第一次進 git 取較晚者)是否不早於生效日。12-10 建立的計劃在 12-20 跑規格閘,只印「舊計劃不擋」或「條款都還沒標範圍」的提醒,不擋。這是講「之後」本身的精度,不是要求補舊計劃怎麼處理。建議把「2026-12-15 起」改成「2026-12-15 起新建的計劃」。
引句:「2026-12-15 起，範圍裡有哪一項沒有任何條款負責，就擋下」
file: `scripts/lumos:15279`(`_plan_sources_is_new`)、`scripts/lumos:15341`(`_SCOPE_COVER_SINCE`)、`scripts/lumos:15601`(`_spec_gate_push_scope`)

## 各重點的查證(逐句附審材引句)

①-a 範圍回指:生效日、節選法、推送前重查都對。
- 生效日常數是 `2026-12-15`(`scripts/lumos:15341`)。
- 只認 `## 範圍` 或 `## 做法` 兩個標題(`_SCOPE_H2_RE`)。
- 頂層編號項是行首不縮排的半形數字加句點加空白(`_SCOPE_ITEM_RE`);節選法是第一個有頂層編號項、又不混雜(編號行達頂層非空行一半以上)的節(`_scope_pick_section`)。
- 推送前重查只看這次改到的計劃(`_spec_gate_push_scope`)。
- 歪標記與錯位標記只提醒,確實不擋(`_scope_cover_hints`)。

引句:「計劃的〈範圍〉（或〈做法〉）用頂層編號條列這次要做的幾件事，每條驗收條款用 `[scope:N]` 標明它負責範圍第幾項」

①-b choice-kill 覆蓋開關與抽查都對。
- 只有平台設定 `coverage: true` 且沒帶 `--no-cov` 才量覆蓋(`scripts/lumos:83286`、`_platform_cov_flag`)。
- 分類是 `clause`、`none`、`unknown`(`scripts/lumos:29823` 的 `_lines`)。`none` 記存活、不跑;`unknown`(含「這一行沒有指令紀錄」)的 `keep` 是整組測試,即「覆蓋對不上的行也照跑」。
- `--cov-audit N` 預設 2,抽 `none` 的行照跑全部守的測試(`_CHOICE_COV_AUDIT=2`、`scripts/lumos:86129`)。
- 英文寫「a few such lines are still sampled」和「lines the coverage cannot map are run too」,都屬實。
- 存活行的範圍提示行存在(`_choice_scope_hint`,`scripts/lumos:82496`)。

引句:「平台開了覆蓋時，開跑前先逐支測試量覆蓋（JaCoCo），每個壞寫法只跑經過那一行的條款測試；沒有任何條款測試經過的行，原則上不用跑就知道沒人守（每次另抽幾行照跑全部測試，覆蓋對不上的行也照跑）」

②中英版寫法表 71 列一致,內容與型錄對得上。
- 型錄 `skills/kotlin-idioms/checks-catalog.md:1651`:「選擇點表:71 列……第一版 31 列,第二批加 6 列,第三批加 18 列,第五批加 16 列」,31+6+18+16=71。
- `rules-choice/*.yml` 的 `id:` 共 5+2+51+2+8+1+2=71。
- 第五批 16 列(C-56 到 C-71)是 `rememberSaveable`、Room 衝突策略(C-57 到 C-59)、導覽 `inclusive` 與 `launchSingleTop`(C-60 到 C-63)、WorkManager 同名工作政策(C-64 到 C-69)、Worker 的 `Result.retry()` 與 `failure()`(C-70、C-71)。中英兩版列的五項與此一致。
- 日期 2026-12-01 與 `Verification/2026-12-01_選擇點第五批上線前實測.md` 一致。
- 兩版都沒提第四批,合理:第四批計劃尚未上線,第五批計劃明說它佔了 C-56 起的號。

引句:「第五批（2026-12-01）加入 Android 框架的業務選擇：畫面狀態要不要撐過程序被殺（`rememberSaveable`）、Room 主鍵衝突策略、導覽返回堆疊、WorkManager 同名工作政策、Worker 失敗要不要重試。」

③圖產生器:`--check` 通過,其餘圖不變,新檢查有牙齒。
- 在 `/tmp` 複本跑 `python3 assets/readme-diagrams/generate.py --check`,結果是「28 bilingual SVGs: validated, reproducible…」,rc=0。28 張就是 14 場景乘中英,也就是其餘 26 張加 choice-gap 2 張。
- `git diff $(merge-base)..HEAD -- assets` 只動 `choice-gap-en.svg`、`choice-gap-zh.svg`、`readme-diagrams/README.md`、`generate.py`。其餘 26 張 SVG 與主線逐位元相同,而 `--check` 會比對重新產生的內容與磁碟檔,所以 `text()` 加 `family` 沒讓它們變動。
- 檔內已沒有手寫 `<text` 元素,只剩 `generate.py:22` 的 `text()` 一處。
- 在複本逐一改壞,每次都紅:
  - 中文擋下徽章改成放行,紅,斷言訊息列出三列字樣。
  - 英文 Blocked 改成 Passes,紅。
  - 英文 Blocked 改成 OK,紅(放行與擋下都沒出現,判成 `(False,False)`)。
  - 程式碼卡的 `<` 改成 `<=`,紅。
  - 第一列的 `data-verdict` 從 pass 改成 block,紅(原有標記斷言)。
  - 還原後恢復綠。
- 弱點(不計 finding):字樣判斷是對整列文字做 `in`,日後若某列說明文剛好含「放行」或「Passes」會誤判。目前三列說明都不含。

引句:「畫面上的結論字也要跟標記一致:放行兩列、擋下一列(只改徽章文字、不改標記會被抓到)」

④修補沒有帶進新的錯。
- `text()` 的 `family` 用 `escape()` 處理,預設 `None` 時輸出與舊版相同。
- 程式碼卡的 `font-family` 單引號在屬性值內,`escape()` 預設不轉單引號,輸出合法。
- `Systems/README圖產生器` 新增的 WHY 帶了 `[出處:]` 與 `[因:]`,指到的 `r1-intake.md` 存在。

引句:「def text(x, y, value, size=24, color="ink", anchor="start", weight=450, family=None):」

最嚴重 severity:minor;blocking 共 0 條

臨時目錄 `/tmp/lumos-seat-work/code-README範圍回指與選擇點圖/正確性-sonnet-r2` 尚未刪除,下一步照規矩跑那一行 `rm -rf`。
