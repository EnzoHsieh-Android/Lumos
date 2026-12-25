severity: minor

## F1 共用的 CPU 計時工具立了，但舊的幾種寫法還並存

severity: minor
blocking: no
file: `scripts/test_lumos.py:294`
引句:「到目前為止用掉的 CPU 秒數:這個程序,加上它已經收掉的子程序」
依據: `scripts/lumos_tests/test_129_deploy_stop.py:1307`（同一支裡自寫的 `cpu_of`，直接用 `getrusage`）、`scripts/lumos_tests/test_074_prepush_spec.py:125`、`scripts/lumos_tests/test_083_tq_guard.py:1931`、`scripts/lumos_tests/test_115_cs_choice.py:1494`

- **結論：這次把「量快慢一律用 `_cpu_now()`」寫進測試執行器的筆記和工具說明，但整套裡仍有另外兩種量法。**
  - 一種直接用 `time.process_time()`，只算自己這個程序。
  - 一種直接用 `resource.getrusage(RUSAGE_CHILDREN)`，只算子程序。
- **影響：下一個寫效能測試的人會看到三種寫法，要自己猜用哪個。**
- **為什麼只算 minor：**
  - 舊寫法都是改動前就有的，不是這次新引入的。
  - 它們量的同樣是 CPU 時間，沒有走回牆鐘時間（實際經過的時間）。
  - 有些是刻意只量某一邊，例如只量子程序。
- **建議（不擋）：** 可以在 `_cpu_now` 的說明或筆記補一句「什麼情況可以直接用另外兩種」，或之後順手收斂。

## 三問

### 1. 分層與依賴方向：對齊

- **小工具放的位置跟鄰居一樣。** `_cpu_now` 放在入口檔，和 `run_inproc`（`scripts/test_lumos.py:280`）、`_suite_text`（`:424`）同一層，各分檔直接呼叫。
- **守衛的接法跟其他掃整套原文的守衛一樣。** `t_wall_clock_guard` 走 `_suite_text()` 加 `check()`，做法同 `scripts/lumos_tests/test_054_guard_settle.py:1283`、`scripts/lumos_tests/test_142_secgap_diff.py:693`。
- **沒有跨層直呼。** 這次只動測試、筆記、簽章。

### 2. 命名與錯誤處理：對齊

- **命名一致。** `_wall_*`、`_Wall*`、`t_wall_clock_*` 和鄰居的底線前綴、`t_` 慣例相同。
- **平台缺件的處理一致。** 沒有 `resource` 模組時的處理、Windows 上丟 `_SrcOnly` 跳過，和 `scripts/lumos_tests/test_032_enforcement_vendored.py:354` 同一套。
- **新分檔不帶編號，符合既有說明。** 依據是 `scripts/lumos_tests/test_keeps_existing.py` 的檔頭。
- **一個不計入的小地方：** 新檔檔頭少了鄰居都有的「改完要跑 lumos anchor approve」那一行。這只是註解，簽章檔本身有一起加，所以不列發現。

### 3. 第二種做法：除 F1 外未發現要判重大的，一處交編排者裁

- **⚠ 守衛的豁免方式是新形式，請編排者裁。**
  - 既有守衛放行例外，是在程式裡列名單，例如 `scripts/lumos_tests/test_016_android_e2e.py:432`、`scripts/lumos_tests/test_019_impact_hook.py:260`，以及 `test_142_secgap_diff.py:698` 一帶用的 `_TS_SELF_READERS`。
  - 這次改用比較式旁邊的 `# wall-ok` 註解，而且守衛會核對註解裡的兩個秒數。
  - 我沒有判成 major：豁免要帶每一處自己的數字，中央名單很難承載；我也沒找到專案有「行內豁免註解」的前例可對，判不準。
- **守衛按版權行把整套原文切開，也是新寫法。** 鄰居是按 `def` 切（`test_142_secgap_diff.py:693` 一帶），或整份剖析（`scripts/lumos_tests/test_001_about_code.py:324`）。說明裡寫了理由是剖析速度，只影響這支守衛內部，不算發現。我沒有實測那個速度數字。
- **假時鐘沒有引入新做法。** 直接替換 `time.monotonic` 在 `scripts/lumos_tests/test_015_spec_path.py:1111`、`test_114_cs_choice.py:473` 已經有；改用 `mock.patch.object` 只是用專案常用的工具做同一件事。

## 殘留問答（附加段要求逐條答）

- **這次沒有新增殘留。** 附加段說清單算不出來，我改查提交本身：`git diff --stat HEAD~1 HEAD -- governance docs/.governance-log.jsonl` 只列出簽章檔，沒有 `governance/residual-index.json`，也沒有治理帳。
- **所以「換編號或改字重問」和「第二個代理是不是另一個代理」沒有對象可比。**

## 範圍說明

- 派工單沒有附表態記錄的張力題，沒有四欄要查真假。
- 我沒有跑任何測試，也沒有建暫存目錄，所以沒有東西要刪。

不對齊共 1 條，其中 major 0 條（另有 1 處 ⚠ 交編排者）。
