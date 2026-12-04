# design-選擇點變異回報修補 第 1 輪收貨

preflight-4: ran

## 機械排乾(派工前)

- refcheck:0 缺、0 超出。prose-lint:0。
- pitfalls --check:命中 payment、external-send、prod-irreversible、self-governance;原計劃〈實務隱患〉沒逐類答併發、效能、資源與守衛面(誤擋逃生口)→ 補四行。金流、對外送出、不可逆原本已有「已排除」。

## 前掃(首輪,四項;代理只讀,編排者改真檔;讀 106ca5d89)

- ① 未定義的詞:「沒有 `timeout_s` 的舊列」→ `_choice_kill_judge` 收的列只來自本次執行,沒有舊列;改成「列沒帶 `timeout_s` 時(例如測試餵的假列)」。
- ② 壞引用:「規則包 `check.py`」補全路徑 `configs/ast-grep/kotlin-android/check.py`。
- ③ 範圍矛盾:
  - S3 預期值表 `sleep 30` 的基準也會睡 30 秒(基準與壞法跑同一條命令),上限不會是 2 → 改成「被改的檔含壞法字樣時才 sleep」。
  - S8「C-5 照舊打亂」但 C-5 只有一個候選、驗不出 → 改成「傳不含 C-1 的 first 時 C-1 照舊」。
  - 〈回退〉「帳上欄位只多不改」與帳上 reason 字樣改變矛盾 → 改寫。
  - 〈做法〉4「時間不變」與〈實務隱患〉「存活變多」矛盾 → 改「壞法數不變、耗時可能上升」。
  - 〈做法〉1 兩個模式同給時「<模式>」取誰沒定 → 照現行先後取主模式。
- ④ 語意(修改前 → 後):
  - 「`gradle`(這一組 run_cmd 的第一個詞經 `_is_gradle_head` 判)」→「經既有 `_gradle_task_list` 拆段後至少一段是 Gradle」。理由:`cd app && ./gradlew test` 第一個詞不是 gradle;專案已有拆段函式。
  - 「結果列多兩欄」→ 補「要進三處白名單:`_KillHooks.flush` 的 on_row 列、`result_out["rows"]`、kill-log 列;`_choice_kill_judge` 回傳多一個元素(逾時那一列),唯一呼叫端 `finish` 從它讀」。理由:三處都是白名單、judge 回傳五元組不含列,照原字面實作 finish 拿不到欄位。
  - 「原因字樣改成『壞版測試跑超過時限(N 秒)』」→「帳上 reason 冒號前段固定『壞版測試跑超過時限』,秒數放冒號後『上限 N 秒』」。理由:治理帳統計 `str(reason).split(":")[0]` 當鍵,原寫法每個秒數拆一個鍵。S4 條款與預期值表跟著改。
  - 「`_kill_res_excerpts` 把輸出的結尾當失敗摘錄」→「先挑錯誤行,挑不到才取結尾」。
  - 〈做法〉4 一次性成本漏一條重跑路徑:依覆蓋判的存活,覆蓋指紋 `_choice_cov_sha` 含 `new_sha`,壞法換了也重跑 → 補上;「實際重跑 0 行」結論不變(那範圍的存活全放行過)。
  - `_choice_pick` 與 `functools.partial(_choice_pick, …)` 也要接 `first`;自檢要看解析後的列 → 補。
  - S6 的 N:開覆蓋時 `p["order"]` 已縮成經過那一行的子集 → 補一句。
  - 末行補:釘著「測試掛住」的既有測試一起改。
- 沒有動到核心裁定(一行一個壞法、逾時仍是弱證據、不做固定多試一次邊界互換)。
- 席位可覆核推翻以上任何一條。

## 機械收貨

- 四份從子代理逐字稿取原文存檔(不從完成通知抄,避免 `<` `>` 被轉成跳脫字);正確性席 report-normalize --write 搬 8 處列表式等級成獨立行,其他三份已是正規格式。
- quote-check:通才、邊界、架構對齊全錨;正確性 1 句錨不到(C5 引「上限約 13 行,實際重跑 0 行」,快照原文是「上限約 13 行;…所以實際重跑 0 行」,中間有字)→ 機械重現見下表。
- refcheck:邊界席 1 條 missing(`docs/.../Projects/選擇點存活回指條款_計劃.md:127`,路徑用了省略號)→ 重現見下表;其他全對得上。
- seat-check:各席都未逐字提到 r1-snapshot.md 檔名(引句全出自它,只觀測不擋)。
- repo 狀態:收貨時 `git status` 只有我跑規格閘留的兩行帳與卷證新檔;reflog 沒有席位動 git 的痕跡。

## 重現表(編排者)

| id | 席 | 重現命令 | 輸出摘錄 | 結論 |
|---|---|---|---|---|
| B1 | 邊界 | `sed -n 127p docs/lumos-toolchain-knowledge/Projects/選擇點存活回指條款_計劃.md` | `lumos choice-layer --template [--diff <範圍>] [--part <n>] [--redo <檔>:<行>]` | HIT 採信 |
| B2 | 邊界 | `sed -n 82378p scripts/lumos` | `return "no_result", None, why, r.get("fail_excerpt") or r.get("detail") or "", aborted` | HIT 採信 |
| G2 | 通才 | 同 B2 | 同 B2 | HIT 採信(與 B2 同根) |
| G1 | 通才 | `sed -n 150968,150998p scripts/test_lumos.py` | `_CB2_SYN_CAT` 只有 C-1 NUL `!!.`、C-2 API;`check("S5 …", not probs and …)` | HIT 採信 |
| A1 | 架構對齊 | `sed -n 83660,83664p scripts/lumos` | `rc = (plats.get(q) or {}).get("run_cmd")`:choice-kill 手上就有平台 run_cmd | HIT 採信(gradle 可在呼叫端判) |
| C5 | 正確性 | `python3 -c "print(17*4/5)"` | `13.6` | HIT 採信(引句錨不到,算式重現成立) |
| G4 | 通才 | `sed -n 273p docs/lumos-toolchain-knowledge/Projects/改動選擇點都要有需求守住_計劃.md` | `| S9 | 假平台:壞法逾時 | no_result、reason 測試掛住 |` | HIT 採信 |
| C1 | 正確性 | 讀 `_choice_pick` 與 `_choice_identity`(席報告列的行) | 候選 identity 為 None 時照樣回傳 | HIT 採信(條件窄,照折) |

其餘 minor(G3、G5、G6、C2、C3、C4、C6、C7、C8、B3、B4、B5、A2)都是對計劃字面的精度或覆蓋缺口,讀計劃與席報告附的程式行即可核對,照折。

## 發現與處置(全折,0 放行、0 重現不到)

| id | 席 | 一句 | 處置 |
|---|---|---|---|
| B1 | 邊界 | 取份擋 `--diff/--branch/--redo`,擋到範圍 8 文法與照手冊延伸的下法 | 折:取份可帶這三個、照清單取份並在 stderr 印「這次不看」;S2 加案例 |
| B2 | 邊界 | 逾時摘錄退回 detail,同一句講兩遍、「最後輸出」誤標 | 折:逾時只用 fail_excerpt,空就印「(沒有輸出)」;S4 加斷言 |
| G2 | 通才 | 同 B2 | 折:同 B2 |
| C8 | 正確性 | 「最後輸出:」不準,摘錄會先挑錯誤行 | 折:標籤改「輸出摘錄:」 |
| G1 | 通才 | 自檢讓既有合成型錄測試整表判壞 | 折:只檢查表裡有、類別 ROR 的列;其他鍵不起作用;S9 改寫 |
| B4 | 邊界 | 撤 C-1~C-4 任一列整表判壞、空白差異 | 折:同 G1(撤列不連帶判壞) |
| A1 | 架構對齊 | `gradle` 欄放進共用 guard-kill、三處白名單 | 折:拿掉 gradle 欄,finish 用平台 run_cmd 自己判;S5 斷言結果列沒有 gradle |
| A2 | 架構對齊 | reason 前段寫字面,沒比照 `_CHOICE_BASE_RED` 常數 | 折:`_CHOICE_TIMEOUT_WHY` 常數 |
| G3 | 通才 | Gradle 提示寫成 Android 專屬,純 JVM 也會印 | 折:提示以「如果是 Android」開頭 |
| G4 | 通才 | 要改的測試點名過寬、漏同步另一計劃 S9 預期值 | 折:只列三處會紅的;落點補同步那份計劃 |
| G6 | 通才 | 字樣偏離 Issue 2 修好條件字面 | 折:落點寫 Issue 2 一起改並附理由 |
| G5 | 通才 | 多類別行 ROR 不一定被挑到,殘留沒量 | 折:REVISIT 加量「比較行最後挑到邊界的比例」 |
| B3 | 邊界 | S3 預期 timeout_s 2 在慢機器翻紅 | 折:下限改 5 |
| C7 | 正確性 | 同 B3 | 折:同 B3 |
| B5 | 邊界 | 主模式訊息方向、「給了」未定義 | 折:結果檔與他模式同給時兩條路都給;「給了」= is not None |
| C6 | 正確性 | 同 B5「給了」 | 折:同 B5;S2 加 `--part 0` |
| C1 | 正確性 | 邊界候選 old 窗窄、會讓行變不唯一 | 折:帶不出唯一就不排第一;S7 加案例 |
| C2 | 正確性 | S10 沒覆蓋依覆蓋判的存活 | 折:S10 加第四行 |
| C3 | 正確性 | 成本漏算判讀層作廢 | 折:一次性成本與回退補上 |
| C4 | 正確性 | REVISIT 被上線前舊放行污染 | 折:只算上線後、帳上最新壞法是邊界候選的放行 |
| C5 | 正確性 | 13 應約 14、口徑是換壞法行數 | 折:改寫 |

## 先查世界(修補前)

- PRIOR-ART:選項衝突訊息——git 2022 起把手寫的「X is incompatible with Y」統一成共用的 die_for_incompatible_opt 系列,訊息只點名實際給了的選項(2023 René Scharfe 的 show-ref、repack 系列)。採用:訊息點名實際給了的那個選項、同族用一個入口判;不採:git 是 C 的 parse-options,我們照計劃已寫的一張表。https://patchwork.kernel.org/project/git/patch/20231206115215.94467-3-l.s.r@web.de/ 、https://patchwork.kernel.org/project/git/cover/20231206115215.94467-1-l.s.r@web.de/
- PRIOR-ART:逾時訊息——PIT 的逾時以正常時間乘 timeoutFactor 加常數,社群對 TIMED_OUT 的建議是先看上限設定再調常數;官方沒寫報告怎麼印逾時。採用:印出上限秒數與可調的下限變數;查不到「摘錄怎麼標」的業界做法,摘錄標籤照我們自己的挑錯誤行邏輯取名。https://pitest.org/quickstart/maven 、https://groups.google.com/g/pitusers/c/RFKOYSLmQ6o
- PRIOR-ART:ROR 候選——Kaminski、Ammann、Offutt 的 ROR 充分子集(搜尋結果有寫 3 個也有寫 4 個,版本口徑不同,沒取回原文核對,只當方向);Just 等的非冗餘 ROR。這輪的修補(只檢查存在且為 ROR 的列、帶不出唯一就退回)是本專案自己的表格與唯一性規則,世界上沒有對應做法,不採外部形狀。https://homes.cs.washington.edu/~rjust/publ/non_redundant_mutants_icst_2012.pdf 、https://homes.cs.washington.edu/~rjust/publ/non_redundant_mutants_jstvr_2014.pdf
- 本輪是第一輪,沒有連兩輪同組,不需方向判定。

## 鏡像核對(折入後,便宜代理只看本輪 diff 加卷證)

- 處置表 21 條在計劃都有對應改動;另抓 5 處鏡像段沒跟上,已改:〈實務隱患〉效能條「兩個欄位」→一個;〈用詞〉優先候選補唯一性與 ROR 條件;RETIRE-IF 口徑對齊 REVISIT;〈根因〉1 與 PRIOR-ART 補取份可帶的出材料選項與 git 訊息做法;related 補 [[Projects/改動選擇點都要有需求守住_計劃]];「已排除:不可逆」補 reason 字樣會變。
