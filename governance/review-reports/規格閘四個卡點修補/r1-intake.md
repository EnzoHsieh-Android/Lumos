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

## 席位收貨

四席報告從逐字稿取最後一則回答存檔(完成通知會把角括號轉義)。編號:正確性 Finding 1–8 記 c1–c8、邊界 Finding 1–7 記 b1–b7、整合 F1–F7 記 i1–i7、架構對齊 發現 1–6 記 a1–a6(架構席的 ⚠「SKILL.md 沒有家」不是 finding,編排者裁定併進 G3 處理)。

機械收貨:
- report-normalize:正確性、邊界、整合已是正規化格式;架構對齊有 6 處列表式 `- severity:`,`--write` 搬成獨立行(只搬位置,沒改值)。
- quote-check:四份全數錨定在 r1-snapshot.md。
- refcheck:四份引的 file:line 全部存在(正確性 11、邊界 8、整合 26、架構對齊 22)。
- seat-check:四份都只有「scripts/hooks/pre-push 沒提到」一則觀測(只觀測不擋;本計劃沒有改 pre-push 的做法,席位沒提合理)。
- git:`git -C <本工作樹> reflog -5` 只有編排者自己的兩筆提交,席位沒動過工作樹;席位臨時目錄收齊後已刪。
- 本輪沒有需要編排者機械重現才採信的佐證通道:三條 major 群組都是多席一致或我開檔核對過程式碼(`_spec_gate_push_nogo_only` 開頭、`_gov_row` 白名單只帶 origin、`gov --stats` 數 expected-signed 不看 voluntary、`_expected_table_lines` 只取第一段相連列),refuted-set 為 none。

## 分組與處置(依根因)

| 組 | 根因 | finding | 處置 |
|---|---|---|---|
| G1 | 規則密集出口跟手冊 light 硬否決打架 | c1、i1、b1(三席 major) | 折:出口改成完整設計審過處置閘,不收輕量審;〈既有刻意決定〉表加一列 light 硬否決「不翻」 |
| G2 | 自願簽跟必簽同 kind,統計與撤除條件分不開 | c2、i3(major)、a1、a2(minor) | 折 c2、i3、a1:voluntary 進事件欄位型別表與 `_gov_row`,gov --stats 人簽/AI 簽只數必簽、另列自願簽,加 S20;a2 放行(理由見下) |
| G3 | 同步點與落點漏列 | i2(major)、架構 ⚠ | 折:落點補同步點清單、舊 KEY 處理、雙向門 decision-add、SKILL.md 先認家 |
| G4 | 預期值表只數第一段相連表 | b2(major) | 折:數整節表格列,扣分隔列、每段表頭、全空列;S6 加分段案例 |
| G5 | 數字計數的字面規則 | b3 | 折:只剝已知標記與行首清單編號、只數 ASCII、貼中文照數;S6 加案例;實務隱患寫中文數字不算 |
| G6 | 門檻量的是大小不是密度 | b4(⚠) | 折(文件):實務隱患寫明、REVISIT 加占比量測與改占比的條件;門檻不改(本 repo 母體量不到占比效果) |
| G7 | 生效日邊界 | b5 | 折(文件):生效日前建立後長成密集刻意不要求、created 未來日期沉默寫進實務隱患 |
| G8 | 規格閘自願簽那行判法跟推送前不同、表壞與印的位置未定 | c4、b6 | 折:任一筆相符就算、表格式不過印一行、印在門那行之後;部分覆蓋的表照擋並列缺哪幾條;S12、S13 補案例 |
| G9 | `_expected_requirement` 回 None 的原因未分 | c3、i7 | 折:三種原因一律走自願簽路徑、不另判門,用不扣人裁的新行為集合查表 |
| G10 | 推送前擋下事件種類與訊息 | c5、a3 | 折:另立 dense-review-missing(hard 真);low-after-impl 寫明 hard 真、走 `_gate_event` |
| G11 | 規則密集綁內容指紋 | c6、i6、a5 | 折:改成不比內容指紋(完整設計審最後一輪會折改條款),只綁計劃路徑與處置閘;第二把鍵整個拿掉,`_nogo_*` 不必穿新參數 |
| G12 | 空殼提示邊界與事件計數 | c7、b7 | 折:改「表與測試都沒出現的值」、布林換不出走 plan_risk、加「測試有沒有走到被換的檔」;REVISIT 改數不同計劃份數 |
| G13 | 範圍 1 細節 | c8、i4、i5 | 折:常數改「先別登記這支檔」(new 與 append 都做得到)、重下指令只拿掉找不到的 --code、append 只對 type: system 接;RETIRE-IF 拿掉量不到的 gov 條件 |
| G14 | 常數與測試總開關 | a4、a6 | 折:門檻與版本改成整數常數(同 `_DOOR_RULE_VERSION`);test_lumos.py 開頭 setdefault 生效日 9999-12-31 |

放行:a2(minor)——鄰居慣例是用 kind 區分變體,但推送前讀簽只認 kind=expected-signed,另立 kind 會讓「之後升成風險高、指紋相同的自願簽照認」失效;改用 voluntary 欄位並在 gov 兩處登記,計劃〈做法〉範圍 3 寫明理由。

新增機制的最小解檢查:
- S20(gov --stats 另列自願簽):不加的最小解是「讓自願簽照算進人簽/AI 簽」,會污染 [[Projects/高風險測試證據加嚴_計劃]] 的撤除依據(AI 簽占比),不夠。
- dense-review-missing 事件種類:不加的最小解是共用 nogo-light-review-missing,會讓不做清單那條 2026-12-15 到期的回頭條件數字混進規則密集,不夠。
- 第二把綁定鍵(`_dense_review_key`)這輪是**拿掉**,機制變少。

## 先查世界(r1 修補前)

PRIOR-ART:(G1)查「單一審查員對複雜演算法的漏抓」:沒找到直接比較一人與兩人審複雜演算法的研究;Bavota 與 Russo(ICSME 2015)在三個系統裡的兩個量到審查人數越少、越容易引入要修的缺陷;2025 年 LLM 審查研究量到一席升三席抓到更多關鍵 bug、誤報也變多。採用:跟本 repo 手冊 reference.md 的兩案實證(light 單席接不住公式邊界)同方向,規則密集出口改完整設計審;不採「只加一席通才」的折衷(會變成第三種審法)。來源 https://people.lu.usi.ch/bavotg/papers/icsme2015_code_review.pdf 、https://arxiv.org/pdf/2505.17928
PRIOR-ART:(G4)GFM 表格遇空行就結束,作者用空行分段時其實是兩張表;採用「數整節所有表格列、每段扣表頭」,不採「照 GFM 只認第一張表」(會讓分段的長表漏數)。來源 https://github.github.com/gfm/ (表格擴充一節;二手來源 Markdig 規格測試同樣寫空行結束表格)
PRIOR-ART:(G5)Python 的 `\d` 對 str 預設比對全部 Unicode Nd(含全形數字),要只數 0-9 要寫 `[0-9]` 或加 re.ASCII;`\b`、`\w` 也是 Unicode 版,漢字算詞字元,所以前後判斷寫 `\b` 會把貼著中文的數字漏掉。採用:數字寫 `[0-9]`,前後只排除 ASCII 英文字母、數字、底線。來源 https://learnbyexample.github.io/py_regular_expressions/unicode.html
PRIOR-ART:(G2)自願簽與必簽的區分沿用本 repo 既有做法:同一事件以欄位區分誰簽(origin),統計投影 `_gov_row` 白名單登記欄位;沒有另查外部(純內部記帳口徑)。
G3、G6–G14 是文件同步與既有函式口徑的對齊,沒有外部做法可借,修法照本 repo 鄰居函式寫法(見各組處置)。

## 鏡像核對(折入後,sonnet 一席,材料含本目錄席報告)

抓到 5 處沒跟上、4 個測試缺口,全部修進計劃:實務隱患「實作時要看那幾支要不要分開數」改成已定案的說法;範圍清單第 3 項與落點補 gov 統計另列自願簽;推送前訊息與 SKILL.md 的另兩份空殼補法列入同步改;範圍 1 大小寫不符措辭理順;b3 剩下的誤數(版本號、時間、斜線日期、千分位、範圍、退出碼、範圍引用、巢狀方括號)寫明「已知且接受、方向多審」;S1 補保留存在的 --code、S2 補非 system 不印、S6 補常數指紋釘住(回應 a4 的釘住輸入)、S7 補 dense-review-missing 事件、S16 補 hard 為真;S20 移到 S19 之後。
