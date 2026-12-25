severity: major

## F1 計劃標成完成,但 S13 要求的實跑輸出沒有存進卷證

severity: major

blocking: 是

引句:「status: done」

依據: file: `docs/lumos-toolchain-knowledge/Projects/iOS改動選擇點_計劃.md:208`

- **壞在哪**:S13 的驗法是「在開源套件的複本上實跑並把輸出存進卷證」。我在 `governance/` 搜 `ICSParser`、`leavesCount` 都沒有命中。`code-iOS選擇點收尾/` 只有派工檔和快照。原始輸出(`e2e*.txt`、`pc1.txt`、`ck2.txt`、`pc2.txt`)只在 `/private/tmp/…/scratchpad/l2/`,清掉就沒了。驗證紀錄只有摘要表,所以這條條款沒做完就標了完成。
- **連帶**:S12 是逐處打開核對的人工條款,我在兩份 intake 裡搜 `S12` 也沒看到核對紀錄。我抽看了 README、tiers、choice-points、手冊 05 與 06,都已提到 Swift,缺的只是紀錄。
- **怎麼改**:把上述輸出存進 `governance/review-reports/code-iOS選擇點收尾/`,驗證紀錄指過去。S12 在驗證紀錄補一行「清單已逐處核對」,核過才寫。

## F2 重跑表漏寫前三列是改了生效日才跑得出來的

severity: minor

blocking: 否

引句:「用主線合併提交 bde35e44e 的同一份程式,在同一個套件上重跑」

依據: file: `scripts/lumos:106995`

- **壞在哪**:Swift 生效日是 2026-12-26,重跑日是 12-25。實跑腳本 `l2/live.sh` 和 `l2/e2e.sh` 在殺壞法與推送檢查時都帶了 `LUMOS_CHOICE_SINCE_SWIFT=2000-01-01`。表裡「沒有紀錄就擋下」「提交後放行」沒寫這個前提,只有第四列的「不改環境變數」在暗示。讀者容易以為 12-25 當天推送閘已經會擋。
- **怎麼改**:表前加一句「前三列以 `LUMOS_CHOICE_SINCE_SWIFT=2000-01-01` 提前生效後跑」。

## F3 計劃狀態在 12-25 改成完成,`updated` 仍是 12-24

severity: minor

blocking: 否

引句:「updated: 2026-12-24」

依據: file: `docs/lumos-toolchain-knowledge/Projects/iOS改動選擇點_計劃.md:5`

- **壞在哪**:結案與同批的重跑紀錄都在 12-25。健檢「結案後有較新驗證」那一段拿 `updated` 比驗證紀錄的檔名日期(12-24),所以這次不會報,但日期與實際結案日不符。
- **怎麼改**:用 `lumos set` 把 `updated` 改成 2026-12-25。

其他核對:
- 「清帳再跑一次也殺掉,29 秒」與 `ck2.txt` 相符。
- 「選擇點這一道放行」與 `pc2.txt` 相符;`pc2.txt` 另一項沒過是實驗專案的預期值表,跟選擇點無關。
- 計劃本文沒有未收的 `REVISIT` 回頭條件。

總結:最嚴重等級 major,blocking 1 條。
