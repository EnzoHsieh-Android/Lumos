# 實驗回饋小修第一批 r1 收貨紀錄

preflight-4: ran

## 首輪前掃(2026-12-01,sonnet 一席,四項)

未定義詞 3、壞引用 0、範圍矛盾 4、語意 5(1 條屬實不計),全部直接修真檔。

### 語意類命中(改前 → 改後)

1. 交給 `_codeloop_bookkeeping_code` 的清單:改前「照舊只交簿記資料夾裡的檔(放行清單不在資料夾裡,不交)」→ 實際過濾式是「不在 `_BOOKKEEPING_FILES` 的」,只在 all() 加常數會把放行清單交進去;改後明寫過濾式也排除,並因此少了可執行模式檢查,放行清單另做模式檢查(100644 或刪除才算;100755、120000 判過期),S1 預期值表加一列。
2. 合併時限門 need:改前「都已有基準時 need 是 0、不擋」→ `_CHOICE_MERGE_BUDGET_K` 本來替合併基準與至少一個壞法留餘裕,0 會在剩 1 秒時放行、合併基準必然逾時;改後 need = max(缺的支數, 1) × 單價 × 倍數,S3 預期值改「剩 1 秒照擋」「剩 2 支份量照跑」。另一處 `c.merge_need` 同改。
3. 預期值「剩餘時限 = 1 支所需」:`mg.remaining()` 呼叫當下必略小,測不穩;改成 2 倍。
4. `--missing` 與 `--part`:份數照還缺的列算,寫回一份後份數會變;改後步驟寫「先把每一份都印出來,全部收回才逐份寫回」,S4 跟著改;同步範圍補 skills/lumos-project-notes/commands/06-代碼審與推送.md。
5. choice-kill 的配方層橫幅:除「有配方 SURVIVED」外,「全部弱證據」同一函式同樣會漏到標準錯誤;改後兩句都收;S5 預期值補配方順序(殺掉後同組略過,沒接住的要排前面)。

### 其他(直接修)
- 〈用詞〉補簿記、放行清單(=程式裡的放行檔)、配方、第一盲判、實驗編號。
- 範圍 5 補 SKILL.md 第 1 步「放行檔通過後提交會讓留痕失效」那句要改。

## r1 席報告收貨(2026-12-01,四席同輪收齊才落地;從逐字稿存)

席:正確性-sonnet(major,7 條 c1–c7)、資源-sonnet(major,6 條 r1–r6)、回滾-sonnet(major,5 條 b1–b5)、架構對齊-sonnet(major,6 條 a1–a6)。回滾席引句用反引號、退回原席只改格式。收貨:引句全錨定。

### 分組與去向(全部重現於程式,沒有駁回)

| 組 | 發現 | 一句 | 去向 |
|---|---|---|---|
| H1 | b1、b2、b3(major)、a3、a4(major)、c2(major)、c5、c6、c7、r4、r5、r6、b4、b5、a1 | 放行清單算簿記:另立第二份簿記清單、放寬六個有效性入口、放行清單含情境題與選擇點放行可事後繞過、pass 預判本來就只讀已提交的放行、未追蹤時提交指令失敗、文件與守衛測試要連動 | 折:整項拿掉,改寫〈舊否決比對〉與〈不做〉,摩擦改用正確順序解 |
| H2 | r1(major)、c3 | 時限門降到固定 1 支,合併基準成本隨支數成長、剩餘時限會被注定逾時的合併基準吃光 | 折:need 改成「缺的支數 × 單價 + 已有基準實測耗時總和」× 倍數,跟 `_choice_merge_base_cap` 同源 |
| H3 | c4、r3 | 時限提示的支數:要用缺的支數、全命中改措辭;`c.merge_need` 要用進入量基準前的缺數 | 折:範圍 1 寫明,S2 新條款 |
| H4 | c1(major)、r2(major) | `--part` 的「其餘用」提示不帶模式旗標,分份對不上 | 折:提示帶同一個模式旗標(含 --disagreements),S3 補斷言 |
| H5 | a2 | 判斷該用 `src_tag` 不是 `source` | 折 |
| H6 | a5 | guard-kill WHY 說 source 只管寫帳,要改語意 | 折:範圍 4 |
| H7 | a6 | 盲判步驟的落點沒寫 | 折:lands_in 換成 Systems/棧別提問表態閘(管 `_kt_bj_howto` 那條 WHY 在這篇) |

另:核對到單價常數 `_CHOICE_MERGE_UNIT_SECS` 是 10 秒(前稿寫 15),預期值表全部重算。

### 先查世界

- PRIOR-ART: H1——專案自己的單一源原則(`scripts/lumos` 簿記檔白名單註解「兩處分開寫過會漂移」)與 [[Issues/code-loop-pass自失效追尾]] 的簿記豁免範圍;審查之後的放行不進審查是「審後變更」的典型缺口,業界對應做法是審查綁內容雜湊、任何會改閘結果的資料變動都重審(GitHub 分支保護 dismiss stale approvals:https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches ),採用:不放寬。
- PRIOR-ART: H2——用已量耗時估剩餘工作量,沿用 `_choice_merge_base_cap` 的既有算法,不另立估法。
