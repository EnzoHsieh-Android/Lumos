# r3 收貨紀錄(CSharp綁定測試讀結果檔)

第三輪,high 上限內最後一輪,只審第二輪折入差異(派工附 `r3-delta.patch`)。開第三輪:編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核。

## 席位收貨(六席全部交回後一次寫入)

審材:`r3-snapshot.md`(sha256 4283582cd75d9ab462f8ce986b4aaaedfbf552147e5aa7bde21971adeb51f671,364 行;LUMOS-SPEC `c732005e6aca5a4054d3cd456aba870eec1e02de`),另附 `r3-delta.patch`(301 行)。六席全新、全部 sonnet;外家未派,結論是「只有同一家模型審過」。邊界席派工詞多一段編排者指定的八列判定表逐列實跑與 fail-closed 實驗,其餘與 `r3-dispatch.json` 一致。

席位與報告:正確性 4 條(major 0)、邊界 5 條(major 0)、整合 5 條(major 0)、資源併發 3 條(major 0)、回滾 4 條(major 0)、架構對齊 7 條(major 2)。共 28 條,major 2(r2 43/4,r1 45/13)。

圖譜鏡頭:每席派工前一刻暖鏡頭,逐席依序派;六席逐字稿都有「lumos 自動附加」段(各 2 處)。

收貨四道:
- report-normalize:六份都已是正規化格式。
- quote-check:六份全數錨定。
- refcheck:六份 missing 0。
- seat-check:派工單沒列材料清單,vacuous 豁免(只觀測)。

臨時目錄:六席交齊後編排者確認迴圈臨時目錄是空的、`lsof +D` 沒有程序開著,用字面路徑刪掉 `/tmp/lumos-seat-work/CSharp綁定測試讀結果檔`。

編號:C=正確性,B=邊界,I=整合,R=資源併發,RB=回滾,A=架構對齊(F 序號);數字照各席報告的條目序號。

### 編排者重現(佐證通道)

| id | 席位宣稱 | 重現 | 結果 |
|---|---|---|---|
| A1 | 跑一次、建結果夾、填環境變數、讀、刪,在選擇點那批之外又寫一套;「那批還沒合進主線」的理由在實作時已不成立 | 快照〈範圍 1〉借什麼那條與〈要人裁〉第 1 列的理由都寫「那批還沒合進主線,改它要重審」;同一份〈落地順序〉前提寫「選擇點那批先合進主線…這份才開工」;選擇點那批 `cdd0f361d` 的 `_ChoiceCsRun.run` 有 `mkdtemp`、照 `run_env` 填環境變數、讀、刪 | HIT |
| A2 | 判「環境沒跑起來」多出第二處 | 主線 `_ENV_MISSING_WHYS` 是由 `_ENV_MISSING_EVIDENCE` 衍生的字串集合,推送前用 `why not in _ENV_MISSING_WHYS` 判;快照寫「推送前那處的判斷多認這兩句;不把它們塞進 `_ENV_MISSING_EVIDENCE` 那張表」,沒考慮直接擴這個集合 | HIT |
| B1 | 宣告未知編碼的結果檔讓借來的讀檔函式丟例外 | python3.14 `XMLParser().feed()` 餵 `encoding="foo-9"` 丟 `LookupError`;選擇點那批 `_choice_trx_read` 只接 `OSError, ValueError, ParseError, RecursionError` | HIT |

其餘條目是讀快照原句或席位附的 file:line 就能確認的缺漏與矛盾;編排者逐條讀過快照原句。邊界席八列實跑:前七列各有輸入落在該列;第八列兜底在 `_choice_cs_no_result` 語意下結構上走不到(計劃已承認,只能替換函式造);語言表沒有 C# 那列時 fail-closed、不丟例外。

### 判讀

- 組一 第二種做法(A1、A2;A4、A5、A7;A3≈I5):A1、A2 觀察成立。判準:A1 的理由要換成實作時仍成立的(兩邊參數不同的地方逐項列),或改抽共用小函式;A2 擴 `_ENV_MISSING_WHYS` 集合即可,不另開判斷處。A3≈I5 事件清單截斷與帳本單行 4096 政策對不上;A4 回傳欄位、A5 `TreatNoTestsAsError` 偵測規則兩套、A7 旗標兩個來源,屬命名與格式。
- 組二 靜態判紅與原因碼(C1≈B5≈I2):懸空、偽證據、名字不合法在 plan 階段就判紅,不進判定表,計劃沒說它們進不進 `cs_items`、用什麼碼。
- 組三 提醒與說明文字(C2≈I3;B2;B4;C3≈B3;I4):`hints` 在 `red`、`unfilterable` 分支印不印沒定;非 TestRun 的 XML 落 `no-match` 給錯修法;S10 的 `no-reader` 修法沒分兩句;〈到期重看〉「第一行」引用過期;推送前判逃逸的函式名應是 `_spec_gate_push_one`。
- 組四 回退與撤除(RB1≈I1;RB2;RB3;RB4):還原清單漏範圍 2 的兩篇筆記、CHANGELOG、呼叫端與 `t_cs_choice_run_env` 那條斷言;單平台出口讓 guard kill 也停;RETIRE-IF 母體看不到走跳過出口的專案;選擇點那批整批撤掉時是 NameError 而非 fail-closed。
- 組五 資源與邊界(B1;R1;R2;R3;C4):未知編碼例外;S6 那列清理時機與一天門檻不符;配套不在時仍逐條真跑(⚠ 設計取捨);不暖身的理由錯;repo 外平台根把本機絕對路徑寫進版控帳。
- 重複報的同一件:C1≈B5≈I2;C2≈I3;C3≈B3;A3≈I5;RB1≈I1。

### 先查世界

連兩輪出現且本輪有 major 的組:第二種做法(r2 A3 minor、本輪 A1 major,同一件「各建各的」)。

- 組一(第二種做法):
  PRIOR-ART: 沿用 r2〈先查世界〉組一的 branch by abstraction(https://martinfowler.com/bliki/BranchByAbstraction.html 、https://trunkbaseddevelopment.com/branch-by-abstraction/ ):同一件事只留一個抽象縫。r2 只把判定入口收成一個,「跑一次」仍兩份;本輪的觀察是同一原則的下一層。
  方向:對 — 不換大方向(仍借選擇點那批的讀與判),只把跑一次那段也收成一個縫,或寫出實作時仍成立的分開理由。
- 其餘組:repo 內查證,沒有對外查。

### 處置

28 條全部列為要折(折入時機待人裁,見下)。第三輪是 high 上限內最後一輪,仍有 major(2 條,同屬「第二種做法」一組)。照子二的前例停下:記帳、問閘、提交之後交編排者 0b 攤給使用者裁——要不要破例開第四輪、或接受折入後不再審、或改形狀。編排者這邊先不折。

### 代決(編排者依使用者「無人值守，你代簽」授權代裁(2026-12-07),待使用者複核)

1. 第三輪仍有 major,停在記帳後,不自行開第四輪。
2. A1 的觀察成立,不再沿用 r2 代裁「各建各的」的理由;改法(抽共用小函式,或列出實作時仍成立的參數差異)交人裁時一併攤。
