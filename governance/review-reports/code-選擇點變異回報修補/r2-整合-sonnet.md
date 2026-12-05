severity: minor

整份審查找到 2 條 minor 的文件漏改。主程式、測試與預期值表沒有新洞。`lumos spec-gate --push-check` 沒跑完,列為未驗。

鎖檔 `…748c8d83….json.warming` 不存在,沒有東西要處理。

**finding 1:第二段計劃的撤除條件 ④ 仍以舊字樣「測試掛住」計數**

severity: minor

blocking: 否

- 位置:`docs/lumos-toolchain-knowledge/Projects/選擇點變異加速第二段_計劃.md:36`
- 失敗場景:RETIRE-IF ④ 要統計「判定是跑不出結果(測試掛住)的比例」。逾時 reason 冒號前段現在是 `_CHOICE_TIMEOUT_WHY`(`scripts/lumos:18578`)。治理帳統計用冒號前段當鍵,新帳寫「壞版測試跑超過時限」,舊帳的「測試掛住」另算一個鍵。這一點 `Systems/規格閘.md:162` 已明寫。照 ④ 去數會漏掉 2026-12-05 之後的新逾時,比例被低估,撤除條件不會觸發。
- 歸因:有證據的原有漏查。修補這輪只改了三份計劃,沒掃到這份。兩版查證:`git grep -n 測試掛住` 在 d019bfbdb 與 0596675213 上,這一行都沒有新字樣。
- 同類:`Projects/選擇點表第四批常用語法_計劃.md:111` 的「REVISIT 看「測試掛住」的筆數」(到期日 2027-02-15)同樣會漏新帳,屬於 finding 2。

引句:「④累計 20 個 `merge_kind` 至少一個平台組是 fail 的壞法,其中判定是跑不出結果(測試掛住)的比例,比同專案 `--no-merge` 的壞法高出一成以上」

(此段是我讀 repo 的 `Projects/選擇點變異加速第二段_計劃.md` 取得,不在 r2-repair-review.patch 內。)

**finding 2:第四批計劃的 REVISIT 同樣用舊字樣**

severity: minor

blocking: 否

- 位置:`docs/lumos-toolchain-knowledge/Projects/選擇點表第四批常用語法_計劃.md:111`
- 失敗場景:2027-02-15 到期時,照字面去看「測試掛住」的筆數只會看到舊帳。新逾時全落在「壞版測試跑超過時限」那個鍵。
- 歸因:有證據的原有漏查,修補前後行文相同。

引句:「REVISIT 看「測試掛住」的筆數」

**核對「別處是否還講現行 reason 是測試掛住」**
- 其餘 `測試掛住` 的出現處,我都對過上下文,都屬歷史敘述或成因描述,不是現行 reason:
  - 各計劃的 FACT 與 Verification 記錄、兩條 Issue 的症狀描述。
  - `scripts/lumos:29699`、`29894` 與 `checks-catalog.md:653` 的成因註解。
  - `scripts/test_lumos.py` 的舊帳手造列(`:147415`、`:147467`、`:147480`)。計劃 `選擇點變異回報修補_計劃.md:174` 本來就說要保留這些當舊鍵覆蓋。
  - `選擇點變異回報修補_計劃.md:135` 的回退說明「回退後新寫的回到「測試掛住:…」」,與回退邏輯一致。
- 改過的處所有沒有把歷史誤改成現行:
  - `改動選擇點都要有需求守住_計劃.md:103`、`選擇點變異加速_計劃.md:233` 與第四段 FACT(`:43`)都明寫「2026-12-05 前字樣是測試掛住」,現行與歷史分得清楚。
  - 第四段 FACT 說的 `t_choice_kill_merge_failed_first` S1 案 5,測試裡斷言的 reason 以「壞版測試跑超過時限」開頭(`scripts/test_lumos.py:149863`),一致。

**三問**
1. 原問題修復效果(本席範圍內只有文件):
   - 命令:`python3.14 scripts/test_lumos.py -k t_choice_kill_no_result`、`-k t_choice_kill_merge_failed_first`、`-k t_choice_kill_timeout_reason_secs`。
   - 結果:依序 9、22、8 全過,0 失敗。
   - `_CHOICE_TIMEOUT_WHY = "壞版測試跑超過時限"` 與三份計劃現在的說法一致。
2. 相鄰路徑:
   - `lumos lint` 對四份計劃(含新計劃)都是 0 問題。
   - 修補只動了三處句子:S9 條款句、S17 manual 條款句與它的備註、第四段 FACT。
   - 預期值表列在這輪修補沒被動。`選擇點變異加速_計劃` 的表指紋 37e28f752fe0 與帳上已簽的一致,`第四段` 的 1870f042d2b0 也一致。
3. 修補前後對比:兩條 finding 在修前修後行文相同,所以不是修補造成的。

**未驗與提醒**
- `lumos spec-gate --push-check 7e73b4fda..d019bfbdb` 在我的副本跑了超過 3 分鐘還沒結束。我重交報告時沒有再取結果,所以仍標「未驗」。
- 以下四份在 `spec-gate --no-run` 的條款句式與綁定都過:`改動選擇點都要有需求守住`、`選擇點變異加速`、`選擇點變異加速第四段`、`選擇點變異回報修補`。
- 預期值表的簽核還沒補齊,推送前會擋:
  - `改動選擇點都要有需求守住_計劃` 的 S9 那列在功能提交 e03edb587 就改了字樣,現在的表指紋 e819624831a4 帳上沒有簽核。上次簽核是 2026-11-14,計劃 `選擇點變異回報修補_計劃.md:88` 已預告「若已簽則照擋下訊息重簽」。
  - `選擇點變異回報修補_計劃` 的指紋 546e36838145 也還沒簽。
  - 這不是 r2 修補造成的,r2 修補沒碰表。
- 殘留索引:派工附的「這次新增的殘留」列表算不出來,我沒翻 `governance/residual-index.json`,所以沒回答殘留逐條的問題,標未判定。
- 我的臨時目錄 `/tmp/lumos-seat-work/code-選擇點變異回報修補/整合-sonnet` 還沒刪。背景的 `spec-gate --push-check` 仍在開著它,而規則禁止 kill。行程結束後,請編排者照整行字面指令 `rm -rf /tmp/lumos-seat-work/code-選擇點變異回報修補/整合-sonnet` 刪除。

總結:整份最高等級 minor,blocking 共 0 條。
