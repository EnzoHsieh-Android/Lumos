# 補做實驗 10、11 用到、裝了什麼(2026-12-08)

依據:使用者在本會談的直接授權「要裝什麼你就裝，以實驗為重」,只適用這批實驗。主機層沒有裝任何東西(沒有 brew、pip、npm、dotnet 工具);用戶端一律用容器裡的 `psql` 與 `mysql`。

## 新裝的

| 名稱 | 版本或 digest | 來源 | 授權(怎麼確認的) | 裝在哪 | 怎麼移除 | 現況 |
|---|---|---|---|---|---|---|
| HypoPG(PostgreSQL 擴充套件,Debian 套件名 `postgresql-18-hypopg`) | `1.4.5-2.pgdg13+1`(安裝指令裡釘了這個版本);擴充版本 1.4.5 | PostgreSQL 官方套件庫 `apt.postgresql.org` 的 `trixie-pgdg/main`(映像內原本就設好的來源);上游 https://github.com/HypoPG/hypopg | PostgreSQL License(讀套件自帶的 `/usr/share/doc/postgresql-18-hypopg/copyright`,存在 `raw/exp11-hypopg-pkginfo.txt`) | 只在容器 `lumos-perf-exp-pg18` 裡(別的會談的容器) | `docker exec lumos-perf-exp-pg18 apt-get remove -y postgresql-18-hypopg`;或那個容器被移除時一起消失 | 套件檔**還在容器裡**;擴充已從所有資料庫 DROP 掉(三個資料庫查過都是 0) |
| **連帶被升級的四個套件(不是我要裝的,是裝 HypoPG 時套件管理員自動帶進來的)**:`postgresql-18`、`postgresql-client-18`、`postgresql-18-jit` 從 18.6-1.pgdg13+2 升到 18.7-1.pgdg13+5;`libpq5` 從 18.6-1.pgdg13+2 升到 19.0-2.pgdg13+1 | 見左 | 同一個官方套件庫 | PostgreSQL License | 同一個容器 | 套件庫已經沒有 18.6 的檔,**退不回去**;要回到原樣只能移除容器、用原映像重起 | 容器沒重啟,正在跑的伺服器程序仍是 18.6(`select version()` 查過);**容器下次重啟會變成 18.7**。完整安裝紀錄在 `raw/exp11-hypopg-install.txt` |
| MySQL 官方映像 | `mysql:8.4`,digest `sha256:32e5836cf9530d670b55a27114f647c7d6bca27efacb87b47f83b41e7362c378`(伺服器 8.4.13,映像環境變數 `MYSQL_VERSION=8.4.13.1-1.el9`,arm64) | Docker Hub 官方映像 `docker.io/library/mysql` | GPLv2,附 Universal FOSS Exception 1.0(讀映像內 `/usr/share/doc/mysql-community-server-minimal/LICENSE`,摘錄在 `raw/exp10-license-grep.txt`;伺服器自報 `MySQL Community Server - GPL`) | Docker 映像,約 1.1GB | `docker rmi mysql:8.4` | **映像留著**(照交辦) |
| 容器 `lumos-perf-exp2-mysql` | 用上面那個 digest 起的 | — | — | Docker,只綁 127.0.0.1:53306,只放合成資料 | `docker rm -f lumos-perf-exp2-mysql` | **已停掉並移除**(連同它的匿名資料卷) |

## 用了但不是新裝的

- 容器 `lumos-perf-exp-pg18`(別的會談的,PostgreSQL 18):沒有停、沒有移除、沒有重啟。
- 我在裡面建過、已經刪掉的東西:兩個副本資料庫 `exp11_a`、`exp11_skew`(從 `exp_a`、`exp3_true` 複製,實驗全在副本上做)、副本裡的 HypoPG 擴充、每題臨時建的真索引 `h11_new`。原本的 `exp_a`、`exp3_true` 沒有被寫入過:各 9 個索引、大小 644 MB 與 641 MB,跟開始前一樣。
- 另外動到的一處:在那個容器裡跑過一次 `apt-get update`(更新了容器內的套件清單快取)。
- 為了讀授權檔,用同一個 MySQL digest 跑過一次 `docker run --rm`(跑完自動移除,沒有留下容器)。
