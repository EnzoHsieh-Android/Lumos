# r2 收貨紀錄(選擇點判讀誤報修補)

## 收貨(2026-12-13,四席全到後一次寫入,報告從各席逐字稿取原文)

- 編號:正確性席 C1–C7、邊界席 B1–B9(報告裡的 F1–F9)、整合席 I1–I13(照報告出現順序)、架構對齊席 A1–A3。major 8:C1、B1、B2、B3、I1、I2、I3、I4;其餘 minor。
- 三道:report-normalize 四份已是正規化格式;quote-check 四份全錨;refcheck 四份全 ok;seat-check 只有觀測提醒。
- r1 的 15 條 major:正確性、邊界、整合三席逐條核對,都判已解決(I5 有一半留到這輪 I1、I2)。
- 編排者重現:I1(舊計劃預期值表 S14 列沒有「或那條是 manual」字樣)、B3/I4(3×16KB 恰等於 48KB,三份永遠放得下)、I2(舊計劃第 31、59、165 行寫第 2 層不用問人)自己查過,HIT。
- 整合席提到「測試總檔有別的會談的未提交改動」:那是本會談先寫的兩支先紅測試,不是別人的。

## 先查世界

- 引句原文從哪來(B1、C2、I6、C1、B2、I12、I11):第二次出現(r1 是 B4、I9)。PRIOR-ART: Claude 的引用功能回傳文件編號與引的原文,由呼叫端拿當初附上的文件去對(https://platform.claude.com/docs/en/build-with-claude/citations 、https://docs.spring.io/spring-ai/docs/current/api/org/springframework/ai/anthropic/Citation.html )。採用:清單檔存附上的原文,收件端照它比;拿掉 basis_src。
  方向:對 — 單一條目與快照的方向不變,補上「收件端比的是當初附上的那份」這一塊;兩個來源同上。
- 上限(B3、I4、C5、B7):第二次出現(r1 是 C3、B1、I4)。PRIOR-ART: 給多個對象分固定額度時,每項保底加每項上限,避免後面的子問題完全分不到(https://arxiv.org/pdf/2607.26937 、https://thenewstack.io/query-decomposition-context-starvation/ )。採用:放不下就跳過繼續、材料額度輪流分、算整塊、KB=1024。
  方向:要換 — 從「照順序先到先得」換成「輪流」;不是換掉硬上限本身。無人值守授權下照建議裁,不攤人。
- 第 2 層先問人(C7、I3、I2):第二次出現(r1 是 C1)。PRIOR-ART: 出處追溯取上游最低的可信度(https://arxiv.org/pdf/2604.04035 、https://www.cerias.purdue.edu/assets/pdf/bibtex_archive/2008-18.pdf )。採用:basis 任一項是提交說明就算。I2 牽到使用者 2026-11-24 的裁定:寫成第八條 WHY,講明只對提交說明這一支收窄、理由是原裁定的前提(依據在計劃裡)不涵蓋,記待使用者複核。
  方向:對 — 兩個來源同上。
- 其餘(測試名、家節點讀法、git 讀法、舊計劃與文件同步):本 repo 內部一致性;git 字面路徑照 git 官方的 pathspec 魔術字(:(literal)),邊界席實測過。

## 去向

| id | 去向 | 落在計劃哪裡 |
|---|---|---|
| C1 B2 I12 | 折 | 〈範圍〉4 拿掉 basis_src |
| B1 C2 I6 | 折 | 〈用詞〉存活的旁證 src_text、〈範圍〉4、S4 ⑥ |
| I11 | 折 | 〈用詞〉第 3 層引的那一條、〈範圍〉4(旁證只准第 2 層)、S4 ⑩ |
| B9 | 折 | 〈用詞〉旁證條目(每條目各包圍欄);抄錯編號的代價寫進〈實務隱患〉 |
| B3 I4 C5 B7 | 折 | 〈用詞〉旁證上限、S5 |
| C7 I3 | 折 | 〈範圍〉2 最弱一環、S2 |
| I2 | 折 | 第八條 WHY、〈範圍〉7 |
| I1 C4 | 折 | 〈範圍〉7 預期值表那一列改輸入 |
| C3 B5 I13 A1 | 折 | 〈範圍〉6、S7 |
| B4 A2 I9 A3 C6 | 折 | 〈用詞〉家節點、S3 |
| B6 I10 | 折 | 〈用詞〉提交說明 |
| B8 I5 | 折 | 〈範圍〉8 |
| I7 | 折 | 〈範圍〉9 |
| I8 | 折 | 〈實務隱患〉、〈範圍〉7 |

refuted:none。全部 finding-kind=spec。
