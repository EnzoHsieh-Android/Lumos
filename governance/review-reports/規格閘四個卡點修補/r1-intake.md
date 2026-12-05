preflight-4: ran

# r1 前掃與收貨紀錄

## 開案前

- `lumos rejections`(674 行)按概念比對:唯一撞到的是 [[Projects/雙向門放行_計劃]] 的「風險低 PASS 不派審」(連同 [[Projects/規格落成可驗收條件_計劃]] d1/d13 的脈絡)。計劃〈既有刻意決定〉表已寫明「部分翻案:只翻適用範圍、不翻判門的軸」;派工方(編排上層)在使用者無人值守授權下同意往下審,本輪請審查席檢驗門檻、誤報估算與出口。其餘否決(暫時工作樹、紅燈版、內容比對 ratchet、about_code 要存在)計劃都標了不翻。
- 迴圈編號用手冊慣例「規格閘四個卡點修補」(推送閘 `_loop_id_for_plan` 由計劃檔名去 `_計劃` 對迴圈);席位臨時目錄照派工方指定放 `/tmp/lumos-seat-work/design-規格閘四個卡點修補/<席名>/`(守衛外掛只拿 LUMOS-SEAT 第一段組目錄,所以 LUMOS-SEAT 第一段寫 design-規格閘四個卡點修補)。
- 機械排乾:refcheck 2 條全 ok;prose-lint 0;pitfalls --check 有節(命中三類計劃已逐類寫已排除)。

## 前掃(2026-12-05,sonnet 一席,固定清單四項)

前掃回報不符 3、部分 9、符合 20;另以 `_door_judge` 與計劃計數法重算〈誤報估算〉,數字全部對上。定義、引用、存在類直接修;以下逐條記語意類修改前→後(編排者已開檔核對 ④-5、④-15、④-23)。

| # | 修改前 | 修改後 | 證據 |
|---|---|---|---|
| p1 | 生效日「早於常數 `_DENSE_REVIEW_SINCE`(實作當天)」 | 常數是實作提交當天、寫死成 YYYY-MM-DD;計劃日期等於生效日算生效;`_plan_effective_day` 帶 scope="note" | 同類常數 `_HIGH_RISK_EVIDENCE_SINCE` 是寫死字串;預期值表那道帶 scope="note" |
| p2 | 規格閘印「規則密集:預期值表 N 列/含數字的條款 M 條」(兩個一起印) | 只列命中的訊號,兩個都命中用「、」接;訊號在 `_spec_gate_print_door` 外算好傳入 | 預期值表 S5 第二列「規則密集:含數字的條款 5 條」不是原格式的子字串;`_spec_gate_print_door` 沒收 text |
| p3 | S16 引句「空殼回傳值要避開…」「重跑仍綠先查空殼值是不是剛好等於預期」 | 跟〈做法〉逐字相同:「空殼的回傳值要避開每一條的預期值」「先查是不是空殼值剛好等於那條的預期」 | 同一條款三種字面,測試比對不到 |
| p4 | 範圍 1 常數三處字面不同;S1 引「先不帶 --code 建、檔寫出來後 lumos append」 | 〈做法〉寫出常數逐字全文,S1、S2 改引「那個共用常數的整句」;S17 引句改「lumos spec-gate」 | 三處字面互不為子字串 |
| p5 | 範圍 1 只講 new system | 只限系統節點;`new issue --code` 不接這句 | `cmd_new` 的 --code 也收 issue,事故的檔一定已存在 |
| p6 | 「空節點提醒只教 lumos append」 | 「主要教 lumos append(另教主題篇改 responsibility)」 | `cmd_new` 系統節點空 about_code 那段 |
| p7 | 「唯一出口是作者自己寫 plan_risk: high」;門訊號沒列「已排除行缺類」 | 門另有「四類已排除行缺任一類判高」、舊欄位 door:;主動升高可寫 plan_risk 或加 risk/ 標籤 | `_door_judge` 的 missing 分支 |
| p8 | 推送前只改 `_spec_gate_push_light` | 兩個呼叫端都改:`_spec_gate_push_one` 與 `_spec_gate_push_nogo_only`(後者被略過的詞為空就放行,要改成兩個理由都沒有才放行);範圍 2 與 S7 補「沒有留痕的也擋」、預期值表 S7 多一列 | `_spec_gate_push_nogo_only` 開頭 `if now["door"] != "low" or not now["nogo_skipped"]: return None`;不改的話沒留痕或 done 留痕過期的規則密集計劃推送漏查 |
| p9 | 「同一套 `_nogo_review_unbound` 結構,只換比對的鍵」 | 寫明它另驗 spec_path、快照存在、快照雜湊、reviewed_sha256,第二把鍵要穿過 `_nogo_light_gate`、`_nogo_seat_ok`、`_nogo_full_review_gate` | 改動面被低估 |
| p10 | 數字條款沒講反引號 | 反引號裡的數字照數(估算腳本就是這樣數) | 估算腳本只剝方括號與日期 |
| p11 | `_expected_requirement` 回 None 的情形少列「人裁條款扣光」 | 補上 | 該函式第四個 return None |
| p12 | 自願簽「全標 keeps 也照查表本身」 | 全標 keeps 沒有可簽的新行為列,照擋、講「沒有新行為條款」並教一般簽核;S12 擴到全 keeps,預期值表多一列 | 前掃實跑:keeps 的列被 `_expected_row_probs` 擋,`_expected_table` 又要求至少一列資料,永遠過不了 |
| p13 | 「判紅只看退出碼」 | 「判紅看退出碼(而且要確定只跑到 1 支)」 | `_spec_gate_verdict`:支數 ≠1 是弱證據 |
| p14 | §5 範本「第 1 點改成…」 | 只換「TDD：先寫測試跑紅 → 實作 → 綠」那一句,保留「測試品質先讀…」 | 整點替換會丟掉那句 |
| p15 | REVISIT 數「gov spec-gate-run 的 note 與擋下訊息」 | 範圍 4 加:`_spec_gate_low_not_red` 擋下時記治理事件 kind=low-after-impl(記帳失敗不改判定);REVISIT 改數這個事件;S16 與預期值表 S16 列補「治理帳多一筆」 | 擋下那條路直接回 1,不寫 spec-gate-run 也不寫留痕,原 REVISIT 數不到 |

p15 新增一個治理事件種類。不加它的最小解(回頭條件改成人工從對話與議題數)不夠:無人看顧流程沒有人會去翻對話,純散文的回頭條件照鐵則 4 等於沒人回頭;事件只追加一筆、不影響判定。

核心裁定(〈既有刻意決定〉表)前掃沒有動。
