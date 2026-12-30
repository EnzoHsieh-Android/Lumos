severity: minor

結構大致對齊,兩處不一致都是 minor,沒有 major。審查範圍只有架構一致性,要求第 2、3、5 點略過。全程只讀,沒開臨時目錄,所以沒有要清的東西。

## 第 1 問:分層與依賴方向(對齊)

- **記帳位置**:提交前掛鉤只判斷和留記號,提交後掛鉤寫跳過帳,`cmd_gov` 讀帳。這跟現況同一分工(`scripts/hooks/post-commit:106` 起直接寫 `docs/.bypass-log.jsonl`,`scripts/lumos:25014` 讀)。掛鉤沒有多出呼叫 lumos 的路。
- **git 目錄放小檔**:有先例。`scripts/evidence_sparse.py:26` 與 `:323` 在工作樹自己的 git 目錄放 `lumos-evidence.slimming` 當狀態記號。用 `git rev-parse --git-path` 問位置也是既有寫法(`scripts/hooks/pre-commit:45`、`pre-push:54`、`scripts/lumos:2148`)。
  - 計劃沒替記號取檔名。建議沿用 `lumos-` 前綴,這只是建議,不列發現。
- **先寫再說話**:跟 `_skip_env_note`(`scripts/lumos:3243`)一致,寫成功才說會記,寫不進去就說沒有留下紀錄。

## 第 2 問:命名與錯誤處理(對齊)

- **帳欄位**:新欄位沿用 `reason`,型別表 `_GOV_FIELD_TYPES`(`scripts/lumos:24871` 起)已登記成字串。
- **時間軸說明欄**:原因接標題,跟 signoff、kill、CI 帳把幾個欄位用 f 字串接成 `detail` 的做法同型(`cmd_gov` 各 `load(...)`)。
- **失敗訊息**:跟 `_skip_env_note` 的「沒有留下紀錄:…」同一路數。
- **python-314 共用段**:維持兩支掛鉤逐字相同、差異由各自帶進去,符合既有守衛做法。

## 第 3 問:第二種做法(一處不一致,見 F1)

記號檔與先寫再說話都有先例。純 shell 組 JSON 行在專案裡沒有先例。

## 第 4 問:落點(一處不一致,見 F2)

- `Systems/測試執行器`:管 `scripts/test_lumos.py`,放跳過判紅的訊息,合適。
- `Systems/reversibility-governance-ledger`:管 `scripts/lumos` 與 `post-commit`,本來就認領繞過觀察,放跳過帳合適,不必另開。
- `Systems/python直譯器選擇`、`Systems/hook信任邊界`:只改份數,合適。
- 缺的是 `pre-commit` 與 `pre-push` 的家,見 F2。

## F1
severity: minor
blocking: 否 — 跳過帳仍只有一個寫入者,照做不會做出壞系統,差別在寫法慣例
引句:「純 shell 寫 JSON:先拿掉控制字元,再處理反斜線與雙引號。」
敘述:⚠ 專案寫 JSONL 帳目前都走 Python 的 `json.dumps`,包括 `scripts/hooks/post-commit` 內嵌那段與 `scripts/lumos` 的 `_append_governance_log`。我在 `scripts/hooks/` 與 shell 腳本裡沒找到手工跳脫組 JSON 的既有做法,所以這是新做法。它有必要性(要在完全沒有 Python 的機器寫得進去),而且是整個換掉原寫入路徑,不是兩套並存,所以不判 major。風險是之後有人在別的掛鉤抄這段去寫別本帳,接手的人就得在兩套之間猜。
file: `scripts/hooks/post-commit:124`
建議的最小改法:在帳本筆記補一行 WHY,寫明手工跳脫只供 `post-commit` 寫跳過帳(因為要在沒有 Python 時寫得進去),其他帳照舊走 Python。

## F2
severity: minor
blocking: 否 — 做法本身不受影響,是現況說明該落在哪的問題
引句:「**留記號**(`scripts/hooks/pre-commit`):一開始就清掉上次的記號,排在所有提早離開之前。」
敘述:計劃改 `pre-commit`(清記號、寫記號)與 `pre-push`(訊息),`lands_in` 四篇卻都不是這兩支檔的家。`hook信任邊界` 管的那支檔是 `scripts/lumos`,帳本筆記管 `scripts/lumos` 與 `post-commit`。專案規定改了程式要寫說明就寫進改到那支檔的家,而且節點只能用反引號寫自己家的檔。照現在的清單,「清記號一定要排在所有提早離開之前」這條順序限制沒有地方落在 `pre-commit` 的家。之後改那支掛鉤的人被推筆記時看不到,容易在它前面插一個提早離開。
file: `docs/lumos-toolchain-knowledge/Systems/每支檔有家.md:10`
file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:125`
建議的最小改法:`lands_in` 加上 `Systems/每支檔有家`(記號的清與寫,一兩行加連到帳本筆記)與 `Systems/bound-tests-gate`(推送那句)。記號協定的全文仍放帳本筆記。兩篇已經很大(約 33KB、105KB),所以只放短句,不必另開節點。

總結:最嚴重等級 minor,blocking 0 條(共 2 條 minor,其中 F1 標 ⚠)。
