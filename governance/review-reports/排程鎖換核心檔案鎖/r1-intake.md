# r1 收貨紀錄

preflight-4: ran

前掃(claude-sonnet-5-6)十條,全部在凍結前改進計劃;會改變行為的三條:
- 「收到結束訊號,鎖應放掉,持有者應清空」→「沒有子程序留下時 5 秒內放掉;子程序還在時鎖留到它結束」,收尾不清持有者。
- 「python 壞掉時看門狗仍讀得到持有者」:看門狗自己先要上鎖,python 壞掉就走不到 →「自己的鎖出問題時發通知、照樣把每日治理判完,最後回失敗」。
- 健康檔多一格 `lock` 沒說總分 → 補「total 也跟著是 1」。
其餘七條是補名詞、補對照表、補預期值列。
另請沒參與的模型列沒講定的決定 19 筆,存在 `governance/spec-decisions/排程鎖換核心檔案鎖_計劃.before.json`;改 Lumos 自己,由編排者定案寫進計劃,沒有人逐題確認過。

## 收貨(六席,都是 claude-sonnet-5-6,28 條、10 條會擋)

編號:正確性 c1–c5、邊界 b1–b6、整合 i1–i4、併發 k1–k4、回滾 o1–o5、架構對齊 h1–h4。

- 引句:五席全數對得回快照。併發席三句的逗號與冒號被打成全形,工具判不到;扣掉標點全半形差異後四句都 HIT,報告原樣不改,照樣採信。
- 引的檔案都存在;架構對齊席提到的 `governance/run-lock.sh` 是計劃要新增的檔。
- 帳用正確性席當載體(引句全數對得上)。

### 重現

| 發現 | 做法 | 結果 | 結論 |
|---|---|---|---|
| c1 b1 i1 k1 o1 | 同一個資料夾用原路徑、捷徑、改大小寫進去,bash 3.2 算 cksum 與 `stat` | cksum 145802498、516816804、1839758864;裝置加檔案編號三次都是 16777230-757734433 | HIT 採信 |
| c2 | 對照現行取鎖程式:接管那段只在建舊鎖目錄失敗時走到;計劃的新版看到舊鎖目錄就離開 | 新版上兩條測試的持鎖次數是 0 | HIT 採信 |
| b2 i2 c4 k3 o4 | 讀看門狗 main:通知只在狀態跟上次不同時發;排程間隔 3600 秒 | 計劃沒寫走同一套 | HIT 採信 |
| o2 | 讀計劃第 1 點與第 3 點 | 載不進來時看門狗直接離開 | HIT 採信 |
| h1 | 讀主程式 `_mkdir_trusted_under_home` 與推送排隊;查看門狗排程沒有設 PATH,系統 python3 是 3.9.6,主程式要 3.14 | 判準確實較鬆;但看門狗載不動主程式 | HIT 採信判準,不採「直接叫主程式」 |
| b4 | bash 3.2 跑 `$((08+1))` 與 `$((10#08+1))` | 前者報錯,後者 9 | HIT 採信 |
| b5 | bash 3.2 `set -u` 下在函式裡讀沒設的 HOME | 離開碼 127,後面沒跑 | HIT 採信 |
| c3 b3 i4 | 讀 `wrapper_running` | 只看編號活著與指令字樣 | HIT 採信 |
| i3 | 讀該篇 Issue 第 18 行 | 綁著要刪的測試 | HIT 採信 |

c5、b6、k2、k4、o3、o5、h2、h3、h4 是沒寫到的限制或寫法,對照快照與程式即可確認,全部折入。沒有重現不到的。c5(Linux 校時誤報)是推論,沒有在 Linux 上跑。

另外自己驗到一件:bash 3.2 的 `-ef` 拿 `/dev/fd/9` 跟路徑比,同一個檔也說不同;python 的 `fstat` 比得出來。計劃用 python 比,不受影響。

### 先查世界

PRIOR-ART:鎖的身分。POSIX 寫明裝置編號加檔案編號唯一認出一個檔;cryptsetup 上鎖後比對描述子與路徑是不是同一個。採用。排除 `pwd -P`:解不掉大小寫。來源 https://pubs.opengroup.org/onlinepubs/9699919799/basedefs/sys_stat.h.html 、https://sources.debian.org/src/cryptsetup/2%3A2.8.3-1/lib/utils_device_locking.c 。查的詞裡沒有找到「同目錄不同寫法繞過鎖」的現成案例。
PRIOR-ART:重複通知。Alertmanager 對沒變化的告警不重發,隔 repeat_interval(預設 4 小時)才再發。採用本 repo 既有規矩(換日再發)。來源 https://prometheus.io/docs/alerting/latest/configuration/ 。
PRIOR-ART:監看器的相依。SRE 書要求會叫人的部分很簡單、很穩。採用:共用程式壞掉時看門狗照樣判。來源 https://sre.google/sre-book/monitoring-distributed-systems/ 。
PRIOR-ART:資料夾信任。OpenSSH 的 safe_path 從檔案一路往上逐層查擁有者與 022 權限。採用同樣逐層查,判準照抄主程式。來源 https://github.com/openssh/openssh-portable/blob/master/misc.c 。
PRIOR-ART:測試空轉。沒有上網查;作法是本 repo 既有的「拿掉守衛要紅」。

機檢:type-shape 邊界-sonnet5.6#F4
機檢:shell-quote 邊界-sonnet5.6#F6
機檢:test-gap 正確性-sonnet5.6#F2
