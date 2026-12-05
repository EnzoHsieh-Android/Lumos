severity: minor

這輪修補只動三份計劃的逾時字樣和三份帳。我找不到會讓人照著做錯操作的句子。我另外抓到一個預期值表指紋失效的狀況,它不是這輪修補造成的。

**Finding 1(⚠ 交編排者)**
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Projects/改動選擇點都要有需求守住_計劃.md:273`

那份計劃是 doing,而且風險高、有已簽的預期值表。S9 那列的「預期」與「來源」兩格改了字,整張表的指紋就變了。我用同一支 `_expected_table_sha` 算兩版:
- 基準 `7e73b4fda`:`f6d27112d344`,等於帳上唯一的簽核 `table_sha`(2026-11-14,`e4c7697`)。
- 頭 `d019bfbdb`:`e819624831a4`,帳上沒有對應簽核。

所以推送前閘會判「預期值表還沒簽,或簽完又改過表」並擋下(`_expected_push_one`,`scripts/lumos:17936`)。這個改動是 `e03edb587` 帶進來的,不是 r2 修補。修補計劃第 88 行已預告「照擋下訊息重簽」。
- 歸因:有證據的原有漏查(r2 修補前就在),不是修補回歸。
- 影響:推送前要補一次 `lumos signoff 改動選擇點都要有需求守住_計劃 --expected --note …`。簽核要使用者核可或授權,這席不代簽。
- 判準:照「文件不一致會擋推送」可算 major。但這是計劃自己預告、閘會明講的步驟,我降成 minor,請編排者決定。

引句:「| S9 | 假平台:壞法逾時 | no_result、reason 壞版測試跑超過時限 | 〈用詞〉殺掉判定;字樣 2026-12-05 由 [[Projects/選擇點變異回報修補_計劃]] 改(原「測試掛住」) |」

此句出自 `r2-snapshot-review.patch`,不在 `r2-repair-review.patch`。

**三問**

① 原問題的修復效果(逾時字樣說法跟程式一致)
- 程式現況:`scripts/lumos:18578` 的 `_CHOICE_TIMEOUT_WHY = "壞版測試跑超過時限"`,reason 組成在 `_choice_kill_reason`(`scripts/lumos:82416`)。
- 修補改的三處說法與程式一致:
  - 第四段計劃 FACT 寫「跑不出結果:壞版測試跑超過時限」,對上 `t_choice_kill_merge_failed_first` S1 案 5(`test_lumos.py:149863`,reason 以該字樣開頭)。
  - 加速計劃「已知差異」那句改成新字樣並註明舊字樣。
  - 守住計劃第 103 行與 S9 條款改成新字樣。
- 測試:在我的副本(`d019bfbdb`)跑了三組,結果如下。

| `-k` | 結果 |
|---|---|
| `t_choice_kill_no_result` | 9 passed, 0 failed |
| `t_choice_kill_merge_failed_first` | 22 passed, 0 failed(⚠ 餘裕不足 3 倍,只是慢) |
| `t_choice_kill_timeout` | 14 passed, 0 failed |

- 沒跑:全套(規定不准)。

② 修補處的正常、錯誤與相鄰路徑
- 舊帳「測試掛住」與新字樣並存:程式裡沒有任何地方用「測試掛住」字串做判斷,只有註解。
  - 統計以冒號前段為鍵(`scripts/lumos:18805` 前後),新舊各算各的。
  - `t_choice_kill_stats` 一帶有案例釘著 `測試掛住` 舊字樣的 S22,讀得懂。
- 衍生資料:
  - 三份計劃的 lint 全部 0 問題(`python3.14 scripts/lumos lint Projects/<名>`,四份都過)。
  - 修補差異沒動到任何預期值表列,也沒動到條款句的 `[test:]` 綁定。
  - S9 條款句仍是合法句式,綁 `t_choice_kill_no_result`,綠。
  - 第四段計劃那行 FACT 欄位齊全:`[來源:人工] [confirmed:2026-12-05]`。
- S17 manual 條款:頭句仍寫「沒有被判成測試掛住」,manual 步驟改成查 reason 開頭不是「壞版測試跑超過時限」並註明舊字樣。兩者語意一致,照做不會做錯。
- 不可逆:帳本三份(canary、escape、governance)都是 append-only 新增行,修補沒有改寫舊行。

③ 同一案例修前與修後
- Finding 1:修補前(`0596675213`)與修補後的 S9 列都是 `e819624831a4`。我算過基準和頭兩版,中間的指紋變化發生在 `e03edb587`,r2 修補沒有改變結果。

**未驗範圍**
- 沒對 `d019bfbdb` 實際跑推送前閘,指紋不符是用同一個函式算出來推斷的。
- 殘留索引那題:這次差異裡沒有 `residual-index.json` 的改動,審材也看不到新增殘留列,沒對到可逐條答的合約。
- 外部碼表補選逾時,我沒補。

我已確認副本沒有殘留改動(`git status` 乾淨)。臨時目錄 `/tmp/lumos-seat-work/code-選擇點變異回報修補/正確性-sonnet` 留給編排者用你給的整行指令刪除。

總結:整份最高等級 minor,blocking 共 0 條
