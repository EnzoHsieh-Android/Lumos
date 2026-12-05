# r2 收貨紀錄

派工方(編排上層)在 r1 處置閘過了之後裁定實作前加派一輪:r1 折了 27 條、範圍 2 換了形狀,沒有全新席看過。本輪材料:凍結修訂稿 r2-snapshot.md(spec_commit b15240f53)、r1→r2 計劃差異 r2-diff.patch、r1-intake.md 的處置清單(標明是作者說法、待驗主張;不給 r1 席報告)。

## 席位收貨

四席報告從逐字稿取最後一則回答存檔。編號:正確性 F1–F4 記 rc1–rc4、邊界 1–8 記 rb1–rb8、整合 F1–F6 記 ri1–ri6、架構對齊 發現 1–9 記 ra1–ra9。

機械收貨:
- report-normalize:四份已是正規化格式。
- quote-check:四份全數錨定在 r2-snapshot.md。
- refcheck:正確性 14、整合 21、架構對齊 33 全部存在;整合 1 筆 missing 是「`docs/心智模型.md:185/188`」寫法機械抽不出,檔與兩行都在;邊界席佐證全用絕對路徑,機械抽不到(0 筆),改由編排者手動重現,見下表。
- seat-check:四份都報 r2-snapshot.md、r2-diff.patch、r1-intake.md「沒提到檔名」(只觀測不擋;引句全錨在 r2-snapshot.md,席位有讀)。
- git:`git -C <本工作樹> reflog -3` 只有編排者自己的提交;席位臨時目錄收齊後已刪。

## 手動重現(佐證通道)

| id | 宣稱 | 命令 | 結果 |
|---|---|---|---|
| rc1/rb1 | INV_TAG_RE 不認 scope | `sed -n 6115,6116p scripts/lumos` | HIT:鍵只有 test、audit、kill、src、git、residual,另有 manual、keeps |
| rc1/rb1 | scope 另由 _SCOPE_TAG_RE 處理、註解寫不進 INV_TAG_RE | `sed -n 13997,14000p scripts/lumos` | HIT |
| ra3/rb5 | _clause_body_of 已剝行首前綴、[SN]、標記與 scope | `grep -n "^def _clause_body_of" -A3 scripts/lumos` | HIT:docstring 寫明先剝 scope/noclause、keep_code 保留反引號 |
| rb2 | 兩處呼叫端無條件記 nogo-light-review-missing | `grep -n "_nogo_light_block_event(" scripts/lumos` | HIT:17734、17886 兩處呼叫 |
| rc3/ri2 | 有留痕路徑先過 _spec_gate_push_stale | `sed -n 17720,17725p scripts/lumos` | HIT:第一行就是 `_spec_gate_push_stale` |
| ri1 | t_signoff_expected_refuse 斷言風險低回 2 且訊息含「不需要預期值表簽核」 | `sed -n 76920,76932p scripts/test_lumos.py` | HIT |
| rb7 | t_high_risk_since_fresh 存在 | `grep -n t_high_risk_since_fresh scripts/test_lumos.py` | HIT:107487 |
| ra2 | 分隔列判法 _EXPECTED_SEP_RE 是單格規則 | `grep -n "^_EXPECTED_SEP_RE" scripts/lumos` | HIT:`:?-{3,}:?`(編排者重跑估算時照它逐格比) |

refuted-set:none。

## 分組與處置

| 組 | 根因 | finding | 處置 |
|---|---|---|---|
| H1 | 數字計數另寫一套剝除規則(scope 漏剝、行首編號另剝、英文單位不對稱) | rc1、rb1(major)、ra3(major)、rb5、rb6 | 折:改用 `_clause_body_of(行, keep_code=True)` 再剝日期;數字前面不是 ASCII 字母數字底線小數點、後面不是數字,英文單位前的照數;S6 加 scope 與英文單位案例 |
| H2 | 表格列計數另寫一套 | ra2(major)、rb4 | 折:`_expected_table_lines` 加 `all_segments=True`,分隔列用 `_EXPECTED_SEP_RE` 逐格、拆格用 `_expected_split_cells`;沒有分隔列、表頭隔空行、註解裡的表往多算,寫進實務隱患接受 |
| H3 | 推送前接線繞過 `_spec_gate_push_light`、事件被呼叫端蓋成輕量審那種、-std/原編號選法要抄第二份、預設標題矛盾 | ra1、rb2(major)、rb3、ra8 | 折:dense 參數併進 `_spec_gate_push_light`,原因帶 `_DENSE_PUSH_TAG`,兩處呼叫端看標記分流事件;`_spec_gate_push_bad_head` 加規則密集分支;S7 補案例 |
| H4 | 只有規則密集時,綁定仍比被略過的行,折改掉快照裡那行就誤擋 | rc2(major) | 折:只有規則密集、不做清單沒略過時,讓 `_nogo_review_unbound` 跳過被略過行的比對;S7 補案例 |
| H5 | 有留痕路徑先被留痕過期擋;審在實作前還是後沒寫 | rc3、ri2(major,rc3 帶 ⚠) | 折(編排者裁 ⚠):定在實作前——規格閘印「實作前先過完整設計審、審完重跑規格閘再實作」;推送前照舊先查留痕過期、不另開寬待;S7「改了條款也放行」限沒有留痕的路徑 |
| H6 | 處置閘對風險低計劃也查回退節與落點 | rc4 | 折:規格閘命中時多印一行提醒要補「## 回退」與 lands_in |
| H7 | signoff 拒簽寫成了高風險測試證據加嚴 S6 並綁測試,計劃說沒有理由 | ri1(major) | 折:〈既有刻意決定〉加一列「翻案,寫明」,只翻那一個子斷言,改測試要 anchor approve、由使用者簽;根因 3 改寫;落點加 S6 字面改寫與 decision-add |
| H8 | 同步點仍漏 | ri3、ri4 | 折:補 `docs/mental-model.md`、方法論兩篇、`_spec_gate_push_bad_head` 與 `_spec_gate_push_check` 說明、Systems/design-loop「風險低不會進處置閘」那行 KEY;grep 詞加英文;拿掉業務簽核留痕那條(那句「必簽只有風險高」範圍 3 後仍成立) |
| H9 | 「SKILL.md 要先認家」前提不成立(每支檔有家只管程式檔) | ri5 | 折:拿掉認家步驟,寫明 .md 不用先認家 |
| H10 | 「放寬」方向在誤報估算與回頭條件相反 | ri6 | 折:誤報估算改「門檻降一級(多審)」,REVISIT 與 RETIRE-IF 改「門檻調高(少審)」 |
| H11 | 生效日常數取實作當天、沒有新鮮度守衛 | rb7 | 折:照慣例寫合併日隔天,照 `t_high_risk_since_fresh` 加新鮮度測試 |
| H12 | low-after-impl 記在哪條分支沒限定 | rb8 | 折:限定在「全已綠、沒有相符留痕」那條分支 |
| H13 | 架構小項 | ra4、ra5、ra6、ra7、ra9 | 折:兩個新事件都走 `_gate_event`、hard 真;留痕平鋪 dense_* 欄位、不加 needs_full_review;`_about_code_path` 加 `with_kind` 回理由代碼;抽 `_expected_sign_hits` 共用;生效日覆寫照 `_plan_sources_since` 往 stderr 講一次 |

放行:無。27 條全折。

新增機制的最小解檢查:
- `_DENSE_PUSH_TAG`:不加的最小解是兩處呼叫端照舊無條件記 nogo-light-review-missing,會破壞計劃自己「不混計數」的寫法,也會污染不做清單那條 2026-12-15 的回頭條件,不夠;寫法照既有 `_EXPECTED_PUSH_TAG`、`_SCOPE_PUSH_TAG`。
- `_expected_table_lines(all_segments=True)`、`_about_code_path(with_kind=True)`、`_nogo_review_unbound` 跳過被略過行的參數:都是擴充既有函式的選配參數,預設行為不變,取代原稿「另寫一套」或「比對訊息字串」。
- 拿掉的:needs_full_review 欄位、SKILL.md 認家步驟。

## 先查世界(r2 修補前)

H1、H2 與 r1 的 G4、G5 同根因(計數規則),連兩輪出現、本輪有 major;H3–H5 與 r1 的 G1、G11 同根因(推送前接線與綁定),連兩輪出現、本輪有 major。照手冊查方向。

PRIOR-ART:(H1、H2)重複實作的解析規則會各自漂移:Juergens 等人對商用與開源系統的研究發現複製碼常被不一致地修改,而且這類不一致修改造成相當數量的錯誤;Mondal 等人量到經過修 bug 的複製片段裡 18.42% 帶著傳播過去的 bug。採用:計數改成重用既有解析函式(`_clause_body_of`、`_expected_table_lines`),不另寫第二套剝除與拆表規則。來源 https://arxiv.org/pdf/1701.05472 、https://clones.usask.ca/pubfiles/articles/MondalICSME2017BugPropagation.pdf
方向:對 — 字面計數這個訊號形狀照留,錯在另寫規則而不是在計數本身;重用既有解析就是同類問題的現成做法(複製碼研究兩篇支持)。
PRIOR-ART:(H5)審在實作前:NASA 軟體工程手冊把設計與程式的同儕審查列為建議做法,寫明缺陷在早期階段找到並修掉、不滑到後期,對專案預算影響很大;NASA 相關報告的經典數字是設計期修比實作後修便宜數倍(馬里蘭大學對 Goddard 的研究提醒審查成本本身也高,倍數不宜照抄)。採用:規則密集的完整設計審定在實作前,審完重跑規格閘;不採「推送前才審、對規則密集放寬留痕過期」(會讓推送前檢查長出寬待分支,而且實作後才發現公式邊界錯要重寫)。來源 https://swehb.nasa.gov/x/EgT7 、https://ntrs.nasa.gov/citations/19950024821
方向:對 — 完整設計審這個出口照留,補上「在實作前」的時間點;兩個來源都支持早期審查。
H6–H13 是既有函式口徑與文件同步的對齊,沒有外部做法可借,修法照本 repo 鄰居寫法(見各組處置)。

估算重跑:照 r2 定案算法(`_clause_body_of` 剝標記再剝日期、新的數字前後判法、整節表格列逐格判分隔列)重跑,判低 45 份命中 0、全部 264 份命中 49,跟計劃〈誤報估算〉表一致;腳本在對話 scratchpad(`sgfix-est3.py`)。

## 鏡像核對(折入後,sonnet 一席,材料含本目錄 r2 席報告)

抓到 5 處字面沒跟上、3 項沒有對應處理,全部修進計劃:回退節與預期值表 S5 列改成平鋪的 dense_* 欄位、S5 條款與 PASS 講實作前審;既有刻意決定表第三列改「實作前一筆完整設計審(推送前查)」;實務隱患補未知鍵與區間方括號照數、補超大輸入平方時間(邊界席交編排者判的觀察,判不另處理並寫明理由);〈依據來源〉補「計數重用既有解析」「完整設計審在實作前」兩列;S6 補生效日新鮮度與覆寫時印 stderr 兩項。
