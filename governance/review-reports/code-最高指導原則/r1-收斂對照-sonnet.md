severity: minor

## F1 唯一正本寫著「設計審也照這裡」,內文卻只講代碼審
severity: minor
blocking: no
依據: file: `skills/lumos-code-loop/intake.md:17`
引句:「這段是唯一的一份,設計審也照這裡」
設計審的 AI 跳到這一點,會讀到「它會進 candidates 的規則候選」、「值得做成規則的就用 note」和「`code-loop pass` 留痕後會列出還沒標的幾條」,前兩句對設計審不成立,第三句的補漏清單對設計審也不存在(`pending` 遇到設計審迴圈直接擋下)。例外只寫在兩處指路段,只看 intake.md 的人會以為設計審標了就有候選、漏標也有人列出來;建議在這一點末尾加一句「設計審例外:只進 stats,不進候選、不用 note、pass 不列漏標」。

## F2 指路段沒講「什麼情況要標」,指路也只點名三件事
severity: minor
blocking: no
依據: file: `skills/lumos-design-loop/SKILL.md:45`
引句:「寫法、`lumos finding-rules note` 與根除順序只寫在一處」
「折入或放行時」、「能寫成 lint、測試或守衛規則才算」、「類別 id 用 `stats --classes` 查」、多筆 `[,…]`、席名照 `--auditor` 現在都只在 intake.md。沒點進去的設計審 AI 可能自編類別名,主程式會當暫定名稱收下、不報錯,也不算進類別統計;建議指路改成「什麼算、何時標、類別怎麼查、寫法、根除順序照……」(templates.md:338、code-loop reference.md:79 同樣寫法)。

## F3 design-loop 的 reference.md 那句指路變成跳兩次
severity: minor
blocking: no
依據: file: `skills/lumos-design-loop/reference.md:150`
引句:「寫法與用途見」不在 diff 內(這支沒改),對應的 diff 引句是:「寫法、`lumos finding-rules note` 與根除順序只寫在一處,照」
「見 `SKILL.md` 第 6 步」仍然說得通:用途還在那裡,寫法則要再跳到 code-loop 的 intake.md。同一行另有「值得做成規則的再用 note 補語言與好壞例」,沒帶「只收代碼審的發現」;這是改動前就有的矛盾,建議這次順手改成只指路。

## 逐句對照表

舊版三份:R = code-loop `reference.md`,S = design `SKILL.md`,T = design `templates.md`。S 與 T 舊文相同。I = 現在的 code-loop `intake.md`。

| # | 舊規則 | 現在在哪 | 有沒有變 |
|---|---|---|---|
| 1 | 可機檢的發現要標出來(標題) | 四處都有 | 沒變 |
| 2 | 理由:主人原話(含日期) | I 改成一句轉述加原則篇連結;原話在計劃 d1 | 改了措辭,規則沒變 |
| 3 | 決策在審查發現收成檢查規則_計劃 | 四處都有 | 沒變 |
| 4 | 時機:折入或放行時 | 只在 I | 指路段拿掉(F2) |
| 5 | 範圍:能寫成 lint、測試或守衛規則 | 只在 I | 同上 |
| 6 | 類別 id 用 `stats --classes` 查 | 只在 I | 同上 |
| 7 | 寫在 rN-intake.md,格式 `機檢:…` | 四處都有 | 沒變 |
| 8 | 多筆用 `[,…]` | 只在 I | 指路段只示範單筆;分多行寫主程式也認得 |
| 9 | 例子 `path-boundary 邊界-sonnet#F2` | 只在 I | 移走 |
| 10 | 席名照記帳的 `--auditor` | 只在 I | 移走 |
| 11 | (代碼審)進 candidates,反覆出現的由人接受 | I | 沒變 |
| 12 | (設計審)標記只算進 stats | S、T | 沒變;I 沒有(F1) |
| 13 | (設計審)candidates 只看代碼審 | S、T | 沒變;措辭併入 note 那句 |
| 14 | (設計審)理由:挑的是計劃文字,到代碼審再出現才變候選 | S、T | 沒變 |
| 15 | 值得做成規則的用 `note` 補語言、壞例、好例 | 只在 I(指路段點名 note) | 移走 |
| 16 | 標記不能代替 note | 只在 I | 移走 |
| 17 | 條件見〈什麼情況該記〉 | I 寫「同目錄 `reference.md`」 | 路徑以 I 所在目錄算是對的;設計審目錄的 reference.md 沒有那一節 |
| 18 | (設計審)note 只收代碼審的發現 | S、T | 沒變;I 沒有(F1) |
| 19 | (intake 舊有)`code-loop pass` 後列出沒標的 | I | 沒變 |
| 20 | 根除順序:架構/型別 > lint/測試 > 技能規則 > 審查 | 只在 I | 移走,指路有點名 |
| 21 | 新規則先只報不擋 | 只在 I | 移走;指路段沒點名,但在同一點裡 |

## 指路與註解檢查
- `../lumos-code-loop/intake.md` 和「同目錄 `intake.md`」兩個路徑都指得到,「同名那一點」的粗體標題一字不差。
- R 的指路上面緊接著仍是〈什麼情況該記〉那一節,讀得到。
- `scripts/lumos` 註解改後仍找得到依據:上一行寫了計劃名,下一行寫「決策 d1」,d1 的 context 裡有主人原話。

本次只讀文件與程式,沒跑任何測試,也沒建臨時目錄,所以沒有東西要清。

總結:沒有規則真的消失;設計審專屬的四條都還在 SKILL.md 和 templates.md,缺口是唯一正本本身沒寫設計審例外,以及指路段沒講清楚哪些條件要點過去看,三條都是 minor。
