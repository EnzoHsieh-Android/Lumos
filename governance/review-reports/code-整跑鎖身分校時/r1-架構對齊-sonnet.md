severity: minor

我只讀了 diff 和鄰居檔,沒有重跑測試。對照時抓到的重複(`_lock_identity` 在兩支測試檔各一份)只算 minor。理由:兩檔本來就不互相 import,而且註解已寫明「這裡跟腳本是兩份寫法」。

## 1. 分層與依賴方向:對齊

- 新碼只放在兩支腳本的 `lock_proc_start` 和 `lock_holder_alive` 裡。呼叫方向沒變:`lock_write_pid` 和取鎖段呼叫 `lock_proc_start`,`lock_holder_alive` 呼叫它。沒有新增跨層直呼。
- 兩支腳本的改動逐字同源,符合既有的雙向同源慣例。
  - 對照:`` file: `governance/autonomous-loop.sh:35-41` ``(同源註解)
  - 對照:`` file: `governance/daily-governance.sh:87-95` ``(同一段改動)
- 同源守衛 `t_daily_wrapper_lock_matches_source` 的 `traits` 表新增兩項,沿用原本「名稱 → 特徵字串」的寫法。
  - 對照:`` file: `scripts/test_lumos.py:77137-77145` ``
- 讀 `/proc` 沒有現成工具函式可借。我 grep 了 `governance/*.sh` 和 `scripts/lumos`,除了這次新增的,沒有別處讀 `/proc` 或 `boot_id`。

## 2. 命名與錯誤處理:對齊

- `lock_proc_start` 的「問不出來印空字串、return 0」、`lock_holder_alive` 的 0/1/2 回傳、`local` 宣告都延續原本的寫法。新增的 `wk`、`gk` 和原有的 `want`、`got` 風格一致。
- 「身分格式不同走鎖齡兜底」回 2,沿用既有的「問不出來」語意。
  - 對照:`` file: `governance/autonomous-loop.sh:131` ``
  - 對照:`` file: `governance/daily-governance.sh:163` ``
  - 兩處都印「身分驗不出」,測試也比對同一句。
- 測試命名 `t_daily_wrapper_lock_identity_ignores_clock_step` 跟 `t_daily_wrapper_*` 系列同形。`test_lock_identity_ignores_clock_step` 跟同檔的 `test_lock_*` 同形。
- 日誌沒有新增。

## 3. 第二種做法

### 略過寫法:對齊
- `test_lumos.py` 用 `raise _SrcOnly(...)`,這是該檔既有的做法。
- `test_autonomous_loop.py` 用 `self.skipTest(...)`,這是該檔既有的做法。
- 兩檔各自跟自己的鄰居一致,沒有跨檔混用。

### F1 假 ps 在 `test_lumos.py` 抽成 helper,在 `test_autonomous_loop.py` 內嵌
severity: minor
blocking: no
依據: file: `scripts/test_lumos.py:75226`(`_fake_skewed_ps`)。同樣的假 ps 內容在 `test_autonomous_loop.py` 又貼了一份。
引句:「(fake / "ps").write_text('#!/bin/bash\ncase "$*" in *lstart=*) echo "Thu Jan  1 00:00:01 1970"; exit 0 ;; esac\n'」
- 同一支假 ps 有兩種寫法:一邊是具名 helper,一邊是內嵌字串。
- 腳本端本來就是刻意同源複製,測試端的重複跟它同形,所以只算 minor。
- 兩支測試檔彼此不 import,抽不到共用處。接手的人要同步兩處。

### F2 `_lock_identity` 在兩支測試檔各有一份相同實作
severity: minor
blocking: no
依據: file: `scripts/test_autonomous_loop.py:967` 與 `scripts/test_lumos.py:75213`。兩處函式本體逐字相同,註解也各自寫明「兩份寫法」。
引句:「return "linux:%s:%s" % (boot, s.rsplit(") ", 1)[1].split()[19])」
- 我在兩檔和 `scripts/lumos` 都沒找到既有的同功能 helper,所以不是「鄰居已有卻自己另寫」。
- 「同一個格式規則在三處手寫」(腳本 shell 一份、兩個測試檔各一份)是新引入的。
- 腳本有同源守衛,測試輔助沒有守衛。守衛表只比對腳本的特徵字串,不比對測試輔助。
- 註解說「腳本改了格式這裡沒跟上,讓行的那條會翻紅」,這是靠測試翻紅來兜底。⚠ 我判不準這算 minor 還是 major,交編排者。

### 其餘三個測試輔助
- `test_autonomous_loop.py` 把原本內嵌的 `ps -o lstart=` 換成 `_lock_identity`。
- `test_lumos.py` 在 `t_daily_wrapper_health_and_lock` 同樣改用 `_lock_identity`。
- 這等於把舊的內嵌寫法統一收進 helper,是在收斂,沒有留下第二套舊寫法。
- 新測試裡仍有一處直接呼叫 `ps -p … -o lstart=` 來造「升級前舊格式」的鎖。那是刻意造舊格式,不是第二種做法。

不對齊共 2 條,其中 major 0 條
