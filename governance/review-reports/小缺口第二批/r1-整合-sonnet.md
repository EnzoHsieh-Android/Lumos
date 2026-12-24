severity: major

# 整合與知識同步審查:小缺口第二批(r1)

## F1 新的擋下什麼都不記,RETIRE-IF 量不到
severity: major
blocking: 是(不改,實作者會照「不寫帳」做成完全無痕,撤除條件永遠無法觸發)

引句:「RETIRE-IF: 範圍 1 的擋下連續三個月都是派工單寫錯、不是行數填錯,就把擋改回提醒;範圍 2 到 4 是修錯與收尾,沒有新機制可撤。」
引句:「四條都不加設定、旗標或帳欄。」

- 要判斷「擋下是哪一種」,得先有擋下紀錄。〈做法〉範圍 1 只寫不寫帳、印訊息。
- 既有的記帳寫側擋下會另記一筆治理事件 `canary blocked`,沿用既有種類,不需要新帳欄。
  - file: `scripts/lumos:25721`(refuted-set-missing)
  - file: `scripts/lumos:25963`(report-not-normalized)
  - file: `scripts/lumos:23564`(治理統計對這種事件逐次各算一筆)
- 失敗場景:三個月後要裁 RETIRE-IF,治理帳裡這道擋下零筆,分不出是沒擋過,還是擋了很多次。
- 修法:〈做法〉寫明擋下時記一筆 `canary blocked`,帶原因碼、迴圈、席名;S1 一併驗。

## F2 「整份快照的行數」沒定義算法,兩種常見算法結果不同
severity: minor
blocking: 否(影響少數快照,漏擋而不是誤擋)

引句:「行數等於其中一份整份快照的行數。」

- 手冊教的是 `wc -l`(數換行字元)。Python 常用的 `splitlines()` 會把 `\x0c`、U+2028 這類字元和沒有結尾換行的尾行也算一行。
- 我在本 repo 實測:1953 份快照有 45 份兩種算法不同;超過 1800 行、對得到席的帳列有 53 筆,會因算法不同而得出相反的擋或放。
- 失敗場景:實作用 `len(text.splitlines())`,主會談照手冊填 `wc -l` 的整份行數,兩數不等就靜默寫帳。S1 的簡單 ASCII 樣本測不出來。
- 修法:寫明「數換行字元,同 `wc -l`」。

## F3 手冊兩處「純 telemetry、不進 gate」做完後變假,不在收尾清單
severity: minor
blocking: 否(擋下訊息本身會給改法)

引句:「手冊與筆記裡講「超過行數只提醒不擋」「風險高擋哪幾項」「型錄只提醒」的句子一起改」

清單按這三種說法找,會漏掉下列句子:
- file: `skills/lumos-design-loop/reference.md:137`:「`--scope-lines`(純 telemetry,不進 gate)…`wc -l <rN-snapshot.md>`」。這句還直接教人填整份行數,正是新擋下要擋的填法,也沒提拆包要填那一包。
- file: `skills/lumos-code-loop/reference.md:164`:「不進 gate、純 telemetry;`wc -l <patch>` 即可」。
- file: `scripts/lumos:25603` 起的註解:「這一欄不改任何判定、不進任何 gate」。

失敗場景:另一家編排者照設計審手冊的範本,拆包時填整份行數,記帳被擋。

## F4 型錄改擋後,另一份計劃的 S5 條款與它綁的測試說法變假,收尾沒列
severity: minor
blocking: 否(真型錄現在 0 列沒查證,測試照綠;真出現時仍會紅)

引句:「放在主流程併,不放進 `catalog_problems`,因為有測試改型錄複本再呼叫那一支,另有一支測試釘住數字不進去。」

- file: `docs/lumos-toolchain-knowledge/Projects/計劃依據來源必填_計劃.md:138`:S5 寫「`catalog_problems` 的回傳與退出碼 應 不因這個數字改變 [test:t_kt_catalog_unverified_rows]」。「退出碼不變」這半句做完就相反了,同篇第 171 行預期值表也寫「退出碼不變」。
- file: `scripts/test_lumos.py:148789`:`t_kt_catalog_unverified_rows` 的說明寫「不改退出碼」。它的第 ⑥ 條斷言離開碼只等於 `catalog_problems` 加情境樣本問題。
- 失敗場景:日後真型錄出現一列沒查證,第 ⑥ 條以「數字不進 catalog_problems」的訊息翻紅,接手的人照舊條款去把離開碼改回 0。
- 範圍 3 有寫「原計劃那條條款的綁定一起改」,範圍 4 沒有對應的一句。收尾對這篇計劃只提到期回頭條件。
- 修法:收尾加上改寫該 S5、它的預期值列、舊測試的說明與第 ⑥ 條。

## F5 存量漂移守衛筆記的舊寬限那句不在收尾清單
severity: minor
blocking: 否(舊句檢查多半會在推送時點到這個消失的常數名)

引句:「刪掉 `_DRIFT_ACK_LEGACY_UNTIL`,釘它的 `t_drift_ack_routed_legacy` 換成新測試,原計劃那條條款的綁定一起改。」

- file: `docs/lumos-toolchain-knowledge/Systems/存量漂移守衛.md:42`:「舊表態兩個都沒有,到 _DRIFT_ACK_LEGACY_UNTIL 為止」。
- 這篇在 `lands_in` 裡,但收尾列舉的三種句子不含照留寬限。
- 修法:收尾清單加這一行。

## F6 風險高的計劃過閘後才補 `[keeps]`,沒有任何地方再驗
severity: minor
blocking: 否(計劃已明說推送前不重跑;有簽預期值表的計劃,移掉表列會要求重簽,部分擋得住)

引句:「推送前的檢查不重跑這一條,已經在路上的分支不受影響。」

- 「測試早就存在」只在 `spec-gate` 裡驗。`_test_exists_before` 只有 `_spec_gate_twoway_static` 一個呼叫端。
- 風險高的順序是先過規格閘,再跑設計審。審查折入新增的 `[keeps]` 條款如果沒重跑規格閘就不會被驗,選擇點那一圈照樣跳過它的測試。
- 不需要簽表的舊計劃連重簽這道也沒有。
- 修法:在〈實務隱患〉明寫這個缺口並附回頭條件,或在設計審收尾要求重跑一次規格閘。

## 其他核對(無 finding)

- **既有測試**:我在臨時 clone 做了範圍 2 的簡化原型(風險高也驗 `[keeps]` 存在性),`-k keeps` 358 通過、0 失敗,`-k expected` 155 通過、0 失敗。沒跑全套。
- **誰跑型錄自檢**:我查 `.github` 和推送前掛鉤,沒看到直接呼叫 `check.py` 的地方,是經 `test_lumos.py` 的型錄測試跑到。現在真型錄實跑是 0 列沒查證。
- **拿掉常數後的引用**:程式裡只有 `_drift_ack_live` 一處,測試裡只有 `t_drift_ack_routed_legacy`。
- **`--json`**:既有第 ⑧ 條斷言用的是真型錄,現在 0 列,不受影響。
- **「需求原話」「不做」「回退」**:已讀,無 finding。
- **交叉引用**:文內指到的〈做法〉範圍 1、各節與預期值表來源都存在。

## 風險類

- **併發**:無。新核對只讀派工單與快照,寫帳路徑不變。
- **效能**:無。只在行數超過 1800 的記帳時讀幾個檔。
- **資源**:無。沒有新的鎖或連線。
- **回滾**:無。帳與表態檔格式不變。
- **遷移/鎖表**:無資料庫。舊風險高計劃重跑被擋,〈實務隱患〉已寫。
- **知識同步**:有,見 F3、F4、F5。
- **可觀測性**:有,見 F1。
- **守衛繞過**:有,見 F6。

## 附加節點的合約

- **`Systems/canary-audit` 合約一**(回報成功等於已落盤且讀得回):不破壞。新擋下在寫帳之前返回,不印成功。
- **`Systems/canary-audit` 合約二**(第二判者紀錄不影響 gate):不破壞,這份設計不碰 `second`。
- **`Systems/loop-convergence-recording`、`存量漂移守衛`、`kotlin規則包`**:沒查到合約行。
- **`Systems/規格閘`**:沒有標成合約的行。第 17 行的合約候選講條款判定同源,範圍 2 不改那支共用檢查器。
- **`Systems/room-guard`、`slim-gen-生成器`**:沒查到合約行,只改回頭條件。
- **兩篇 Issue**:沒有合約行。拆包審那篇的修好條件與範圍 1 一致,另一篇本批不做。

臨時目錄 `/tmp/lumos-seat-work/小缺口第二批/整合-sonnet` 已刪,被審 repo 我沒有改任何檔。

最嚴重 severity:major;blocking 共 1 條(F1)。
