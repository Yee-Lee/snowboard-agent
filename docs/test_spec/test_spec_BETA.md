# BETA Test Spec

依 [BETA §1、§4、§5](../milestones/BETA.md#4-beta-驗收情境)，在 Raspberry Pi 5 驗證 M4 至 M7 已納入能力的產品整合。語音以既有原聲為基線。六個 Test ID 共用一輪操作與同一份待提交內容；追加回歸限於 BETA 實際變更直接影響且有具體失敗風險的路徑。

## 1. Pi 環境與操作順序

- 使用正式安裝器從待提交內容建立 Beta 安裝，記下實際安裝根目錄 `BETA_ROOT`。使用實體按鈕、麥克風、喇叭、CSI 相機與 SSD1351。正式設定選用實際 ASR、Gemma、原聲 TTS、相機與 YOLO26s，開啟對話顯示。啟停行為沿用既有安裝入口。[啟動命令與日誌位置](../status/development.md#fixed-installed-operation--current-entry)
- 在安裝前將測試用 MQTT 設為 `adaptors.mqtt.provider: local_test`、`policy: {enabled: true, required: false}`、`host: 127.0.0.1`、`port: 18883`、`topic_prefix: snowboard-beta`、`device_id: beta-pi`。使用既有 Wire v1 topic suffix 與 `allowed_channels` 中的 `mqtt`。loopback broker 使用匿名連線，關閉 TLS，帳密留空。若 port 已占用，選一個空閒埠並同步更新設定和命令。將這份設定作為安裝內的預設設定，以便無參數啟動。[MQTT 驗收邊界](../milestones/BETA.md#41-mqtt-本機驗收邊界)
- 在 Pi 開三個終端，分別執行 App、broker 和 peer。每個使用 App 安裝路徑的終端先將 `BETA_ROOT` 設為實際的絕對路徑。沿用產品平常的日誌設定，安裝器預設路徑為 `$BETA_ROOT/logs/application.log`。記下本輪日誌起點並保存本輪 App 終端輸出，供事後檢查。原始日誌留在 Pi 私有目錄。

| 順序 | 操作 |
| --- | --- |
| 啟動 | 啟動 broker 與 `empty` peer。從安裝目錄外啟動 App，同時收集三段啟動耗時並觀察 OLED。待機後做第一次資源取樣。 |
| Session 1 | 短按，完成一般語音問答，接著在同一 Session 做一次 Look，然後回待機。 |
| Session 2 | 短按，做一次 MQTT 命令派發。回聆聽後再提問，回答出聲時短按中斷。回待機後停止 peer 和 broker，並觀察 OLED 的 60 秒待機保護。 |
| Session 3 | broker 仍停止時，短按喚亮 OLED 並完成一般語音問答。回待機後做第二次資源取樣。 |
| 重連與重啟 | 重啟同一 broker，確認重連後從待機送一則通知。正常停止 App，確認 OLED 全黑，再用同一 `run.sh` 重啟並完成一輪問答。正常停止重啟後的 App，收尾掃描本輪日誌。 |

每次正式 App 啟動時另計 15 分鐘作為操作上限。到限時正常停止並記錄未完成的步驟。各產品階段依既有 timeout。無法執行關鍵操作或取得觀察的項目記為 `Incomplete`，觀察到違反通過條件的項目記為 `Fail`。

## 2. Pi 驗收

### `BETA-T-001` 安裝入口與第一輪原聲對話

**風險**

安裝入口依賴目前工作目錄或開發環境，缺設定時無法診斷，或待機後無法用按鈕完成對話。

1. 在 Pi 的一般 shell 檢查安裝根目錄的 `run.sh` 可執行。從安裝外的工作目錄直接啟動，沿用安裝預設 Python 與設定，不傳啟動參數。觀察 OLED 到待命。第一次資源取樣後短按，等聆聽畫面，對麥克風說「請問大象有幾條腿？」。聽完保留 Session 以執行 `BETA-T-003`。
2. 在 App 正常停止後執行一次缺設定案例。用新建目錄保證指定檔案尚不存在，保留 stderr 與結束碼。

   ```bash
   cd /tmp
   "$BETA_ROOT/run.sh"
   ```

   ```bash
   BETA_CASE=$(mktemp -d)
   timeout 10s "$BETA_ROOT/run.sh" --config "$BETA_CASE/missing.yaml" \
     >"$BETA_CASE/stdout" 2>"$BETA_CASE/stderr"
   BETA_EXIT=$?
   ```

**通過條件**

正式 App 在待命時接受短按，麥克風輸入獲得語意相符、可聽的原聲回答。缺設定時 stderr 清楚指出設定檔缺失，且 App 主動以非零狀態結束。操作說明列出實際安裝位置、任意工作目錄的啟動命令、待命後短按、長按或 `Ctrl+C` 停止及啟動錯誤與產品日誌的查找位置。

### `BETA-T-002` MQTT 派發、broker 離線與重連

**風險**

工具口頭回報派發而 broker 未收到命令，broker 離線阻斷語音，或重連後通知未恢復。

將 `BETA_TEST_PYTHON` 設為裝有專案測試依賴（含 `amqtt`）的 Pi Python 絕對路徑。兩個 MQTT 終端中的 `BETA_PORT` 均設為產品設定的 port，未指定時使用 `18883`。[M5 broker 與 peer fixtures](test_spec_M5_mqtt.md#3-fixture) · [Wire v1](../protocol.md#8-m5-mqtt-wire-v1)

```bash
timeout --foreground --kill-after=5s 20m "$BETA_TEST_PYTHON" - "${BETA_PORT:-18883}" <<'PY'
import asyncio
import sys
from amqtt.broker import Broker


async def main():
    broker = Broker({
        "listeners": {"default": {"type": "tcp", "bind": f"127.0.0.1:{sys.argv[1]}"}},
        "plugins": {"amqtt.plugins.authentication.AnonymousAuthPlugin": {"allow_anonymous": True}},
    })
    await broker.start()
    print("broker ready", flush=True)
    try:
        await asyncio.Event().wait()
    finally:
        await broker.shutdown()


asyncio.run(main())
PY
```

由測試終端啟動專案 `LocalTestPeer`。標準 CLI 在 `empty` 模式下不輸出接收次數，派發判定直接讀取同一 peer 的 `received_commands`。以下操作只印合法命令累計數，不印 payload。

```bash
PYTHONPATH="$BETA_ROOT/src" timeout --foreground --kill-after=5s 20m \
  "$BETA_ROOT/.venv/bin/python" - "${BETA_PORT:-18883}" <<'PY'
import asyncio
import sys

from sbd.core.config.models import MQTTConfig
from sbd.input_events.mqtt.local_peer import LocalTestPeer


async def main():
    config = MQTTConfig(host="127.0.0.1", port=int(sys.argv[1]),
                        topic_prefix="snowboard-beta", device_id="beta-pi",
                        client_id="snowboard-beta-test")
    peer = LocalTestPeer(config=config, mode="empty")
    await peer.start()
    try:
        count = 0
        print("peer ready, valid commands=0", flush=True)
        while True:
            current = len(peer.received_commands)
            if current != count:
                print(f"valid commands={current}", flush=True)
                count = current
            await asyncio.sleep(0.1)
    finally:
        await peer.stop()


asyncio.run(main())
PY
```

1. broker、peer 就緒，且 App 待機顯示「訊息 已連」後，在 Session 2 的聆聽階段只說一次「啟用遠端連線」。確認 peer 的合法 `enable_remote_connection` 累計為一則，聽到一次「已送出。」，且沒有外部結果播報。再執行 Session 2 的中斷步驟，直到本步結束都不得多出派發。
2. 保持 App 運行。Session 2 回待機後依序在 peer、broker 終端按 `Ctrl+C`，確認 broker 結束、待機顯示「訊息 未連」。完成 OLED 黑屏觀察後，在 broker 持續離線時短按開始 Session 3，確認一般語音仍能回答。
3. 用同一命令重啟 broker。App 回待機並顯示「訊息 已連」後，使用安裝內的 peer 腳本送一則通知。

   ```bash
   PYTHONPATH="$BETA_ROOT/src" timeout 15s "$BETA_ROOT/.venv/bin/python" \
     "$BETA_ROOT/scripts/m5mqtt_peer.py" --host 127.0.0.1 --port "${BETA_PORT:-18883}" \
     --topic-prefix snowboard-beta --device-id beta-pi --notify '本地測試通知。'
   ```

**通過條件**

一則合法命令對應一次固定派發回饋，broker 離線期間語音對話完成。相同 App process 重連並從待機讀取及播報一次新通知，保留原通知意思及「外部通知：」來源標示。

### `BETA-T-003` 啟動量測與首次 Look

**風險**

暖機或開機動畫循環拖慢整機就緒（或暖機被延到首次 Look），或正式相機、辨識與原問題接續失敗。

1. 在 `BETA-T-001` 的首次正常啟動記錄下表三段耗時，統一以秒呈現。量測點由待驗內容提供。App 與 Vision 子程序使用同一台 Pi 的共同單調時鐘（例如 `CLOCK_MONOTONIC`），保留同一次啟動中黑圖 `predict()` 成功返回、App 收到 Vision `READY`、App 開放按鈕輸入這三個事件的時間戳。可以記原始時間戳，或記相對同一 App 啟動點的偏移。用 Session 1 的實際短按確認輸入可用，人工按下前的反應時間不計入。

   | 量測 | 起點 → 終點 |
   | --- | --- |
   | App 啟動 | 新 App process 啟動 → App 已可接受按鈕輸入 |
   | Vision 啟動 | 本輪 Vision 子程序啟動 → App 收到該子程序的 Vision `READY` |
   | 黑圖暖機 | Vision 子程序內呼叫本輪黑圖 `predict()` 前 → 呼叫成功返回 |

2. 第一個一般回答播畢、同一 Session 回到聆聽後，在相機正前方的素面背景放一個可清楚辨識的杯子，畫面內只放這一個目標。問「請看一下，前面有什麼？」。聽到準備語後保持安靜，觀察 `觀看` 及隨後的語音回答。完成後短按回待機。

**通過條件**

用同一次啟動的共同時間軸核對三個事件點，順序須為「單次黑圖暖機完成 → App 收到 Vision `READY` → App 開放按鈕輸入」；Boot v2.0 動畫於 `CORE` display ready 後非阻塞播放並涵蓋暖機，不論就緒發生在 Intro 內或循環期間皆不得為播完 Intro 或滿輪循環而延後 App 開放按鈕輸入（自動回歸另驗快速啟動不等待 Intro／Loop）。真相機與 YOLO26s 取得本次場景，App 不需下一次語音輸入便接續回答杯子，且未加上場景中沒有的物件。依三段耗時記錄 YOLO 對整體啟動等待的影響，以及維持流程或評估優化的理由。若改動啟動流程，補驗直接受影響的首次 Look 等待、能力可用性及失敗時的資源清理。[BETA §1.2](../milestones/BETA.md#12-固定化要求) · [Boot v2.0 契約](../display_spec.md#75-動畫資產ownership-與-oled-保護) · [既有 Vision 契約](../model_spec.md#7-m6-look--yolo26s-design-selection-2026-10-31)

### `BETA-T-004` OLED 顯示與待機保護

**風險**

開機等待期間畫面停滯、循環接縫跳幀或延遲就緒，啟動失敗／取消／缺件遺留背景任務或露出未就緒畫面，上一個 Session 的畫面在中斷後仍更新，或關機動畫／待機保護留下殘影、延後停機或使下一輪無法喚醒。

1. **開機動畫與無縫等待循環（Pi 實機）**：看實體 SSD1351 於啟動後即播出 Boot v2.0（78 幀）：3D 流星由中心往四角穿越、Snowboard 3D 飛出並收平落地，接著進入水平雪山滑行循環（含加速／Tail Manual、跳台 360° Kickflip 展示板面與煞車噴雪）持續涵蓋暖機；就緒時由當前畫面直接切換至待命（`SI-01 待命`、右側能力圖示與底部音量／訊息 footer），不閃過空白或未就緒 Normal 畫面。Session 1 問答期間確認 StatusBar 活動和 Main 當輪文字可讀。
2. **中斷清除（Pi 實機）**：在 Session 2 播音中短按時一併看 Main。中斷被接受後舊回答停止揭露，回待機時清除；Session 3 不再出現上一輪文字或更新。
3. **待機保護與喚醒（Pi 實機）**：從 Session 2 真正回待機開始計時，60 秒不觸發新對話，觀察 OLED 全黑。此時以 Session 3 的短按喚亮，確認畫面切到本次準備或聆聽，並完成該輪對話。
4. **關機動畫與最終全黑（Pi 實機）**：在第一次正常停止 App 時觀察 Shutdown v2.0（28 幀，總長 2.80 s、上限 3.0 s）：雪板由左側滑入、Ollie 落入板袋、拉鍊關袋並向左拖離，底部 `關機中` 淡出至純黑，停機完成後面板維持全黑。
5. **Boot／Shutdown v2.0 邊界自動回歸（工作站與 Pi 同內容）**：執行 `PYTHONPATH=src timeout --kill-after=15s 5m "$BETA_TEST_PYTHON" -m pytest -m 'not rpi' tests/milestones/test_m7_display_ux.py`，驗證直接受影響的產品風險：
   - 內建 `boot`（78 幀、`0..77`）與 `shutdown`（28 幀、`0..27`）合法索引與越界拒絕；
   - Boot `hold_until_ready=True` 於 `CORE` display ready 啟動、Intro（`0..29`）順接 Loop（`30..77`）、負載下略過過期幀不補播，且無論在 Intro 期間提早完成或歷經多輪 Loop，呼叫 `stop_boot()` 均立即收斂、釋放 `app.lifecycle.boot` 並單次 atomic flush 呈現待命；
   - 啟動失敗、外部取消或關機介入時 Boot 任務收斂且不遺留 task／owner；任一待播 Boot 幀缺件時切至 `fullscreen.blank`（`hold_until_ready=True` 維持 Blank 至就緒或取消，`hold_until_ready=False` 回 Blank 後釋放）；`NullDisplay`／渲染降級維持 ownership 不忙等；
   - Shutdown v2.0 28 幀受 3.0 s 上限約束、取消或缺件回 `fullscreen.blank`、不延後 reverse-stop 且最終全黑不遺留 task。

**通過條件**

現場操作員確認實體 OLED 播出 Boot v2.0 並於就緒時自然切入待命、問答可讀、中斷清除舊畫面、60 秒黑屏後可喚亮，以及正常停止播出 Shutdown v2.0 後全黑；同時上述直接受影響的自動回歸在工作站與 Pi 相同待提交內容上全部通過（不得以 skip／xfail 掩蓋）。[M7 顯示與保護契約](../display_spec.md#73-權威活動投影與-main) · [Boot／Shutdown v2.0 規格](../display_spec.md#75-動畫資產ownership-與-oled-保護) · [Ch 8 §12](../implement/ch08_display_arbiter.md#12-m7-display-ux-增量)

### `BETA-T-005` 三個連續 Session 與重啟

**風險**

語音中斷後仍有舊播放，或音訊與按鈕在下一輪或重啟後無法重新使用。

1. 在首次待機且 Session 1 尚未開始時取樣。在同一 App process 依序完成三個按鈕 Session。Session 1 完成一般問答。Session 2 派發回饋播畢並回聆聽後說「請用兩句話介紹企鵝」，回答出聲時短按中斷。Session 3 喚醒後說「請問一年有幾個月？」並聽完回答。需要回待機時以短按結束已完成問答的 Session。
2. Session 3 回待機後、重啟 broker 前再取樣。每次使用同一組命令，記錄 `MemAvailable`（kB）及 CPU 溫度（millidegrees Celsius 或換算為 °C），並記下期間觀察到的失敗或穩定錯誤碼。

   ```bash
   awk '/^MemAvailable:/ {print}' /proc/meminfo
   cat /sys/class/thermal/thermal_zone0/temp
   ```

3. 通知驗完後正常停止 App（長按或 `Ctrl+C`）。等 App 結束，從同一工作目錄用同一 `run.sh` 重啟。待機後短按，對麥克風說「請問一天有幾個小時？」並聽完回答。

**通過條件**

同一 App process 完成指定三個 Session，中斷生效後無舊音訊繼續或遲到播放，第三輪以及重啟後都經實體按鈕與音訊完成語意相符的問答。兩次資源取樣與觀察結果完整，供穩定性判讀。

### `BETA-T-006` 正式產品日誌隱私

**風險**

同機正常運作或 broker 斷線時，診斷輸出寫入對話、模型資料或憑證。

1. 依本輪起訖檢查 App 的產品日誌、同期間輪替檔及終端診斷輸出。用操作時間與安全事件紀錄（例如就緒訊息與 `MQTT_BROKER_UNAVAILABLE`）確認檢查區間涵蓋首次啟動、語音操作、MQTT 派發與通知、broker 下線。缺檔或無法確認涵蓋範圍時記 `Incomplete`。
2. 在私有環境以本輪對話與通知原字串、可辨識的片段做固定字串搜尋，並檢視相關欄位和值。檢查 transcript、prompt、raw model output、credential、MQTT password、完整 message、tool arguments。將搜尋字串一行一個寫入私有檔案 `BETA_PATTERNS`，對本輪的私有日誌節錄 `BETA_LOG` 執行 `rg -F -f "$BETA_PATTERNS" "$BETA_LOG"`。檢查純文字、結構化欄位及跳脫後的表示，依命中上下文判讀是否包含實際內容。loopback 設定使用匿名連線，憑證類以本輪日誌中有無明文欄位值判讀。

**通過條件**

本輪已操作路徑的產品日誌沒有上述受禁內容。公開證據只記涵蓋結果、違規數量與類別或穩定錯誤碼。對話、通知、原始日誌與命中內容留在 Pi 私有目錄。

## 3. Verify 與交付判定

- Developer 依實際差異列出必要的回歸測試與具體產品風險，Verify 在 Pi 執行相應命令與上述實機操作。命令使用 timeout 並保留結果。例如啟動入口變更可執行 `timeout --kill-after=15s 10m "$BETA_TEST_PYTHON" -m pytest tests/test_app_launcher.py tests/test_app_install.py`；開關機動畫變更執行 `BETA-T-004` 第 5 點的 `tests/milestones/test_m7_display_ux.py` 與 Pi 實機開關機觀察，不重測無關 BETA 功能或重開已 Accepted 的 M7 證據。適用測試的 skip／xfail 不算通過。
- 核對已在 Pi 驗證的安裝內容含可執行的 `run.sh` 與啟停說明。檢查 Beta inventory 對本輪納入的組件有版本、來源、授權與已知限制。記錄 inventory 路徑與啟動流程量測結論。
- 保留本輪已驗證內容與 Pi 結果的定位、實際執行的命令及結果、六個 Test ID 的結果、三個啟動事件時間戳與三段耗時、兩次資源取樣和必要人工判讀。對同一份待提交內容取得所有適用結果後，將結論回報 Designer，供填入 [BETA Evidence Index](../milestones/BETA.md#53-evidence-indexbeta-accepted-時填入)。有 `Fail` 或 `Incomplete` 時將具體失敗或未完成項交回 Developer。BETA 驗收結果獨立於既有 M7 Accepted 紀錄。

## 4. Verify 結果

### 4.1 BETA Verify — PASS（2026-12-06）

- **候選與相同內容核對** — Base `c9288703df2f6a48a227df10998924d39a8d0492` 上之未提交 BETA 工作樹（含 ALSA 收音溢位復原、輸入文字先左向右揭露完成後靠右、CORE 階段 Boot ownership、Boot v2.0 78 幀與 Shutdown v2.0 28 幀）。Tester 以唯讀 `rsync -nrc` 比對工作站所有待提交程式碼、測試與動畫素材對照 Raspberry Pi 5（`aarch64`、CPython `3.13.5`）的 `~/beta-display-align.jaJDGOvy`（其基礎模組／測試符號連結至 `~/beta-dev-c928870-fix1.eAxRpyyW/repo`），確認 **0 bytes 差異**。Pi 上無殘留 App／broker 程序。
- **獨立自動回歸（工作站與 Pi 同內容）** — 工作站（CPython `3.12.3`）`git diff --check`、`sh -n scripts/run-app.sh`、`compileall` 通過，受影響 BETA 套件（14 個測試檔 `-m 'not rpi'` 共 180 項＋`test_m5m_integration.py` 兩項 loopback）**182 passed、1 deselected、0 failed、0 skipped**。Tester 於 Pi 5（`pytest 8.4.2`、`~/beta-dev-c928870-fix1.eAxRpyyW/app/.venv/bin/python`）對相同內容獨立重跑 `compileall` 與同一 16 模組套件：**182 passed、1 deselected、0 failed、0 skipped（14.93 s）**，日誌保存於 Pi `~/beta-display-align.jaJDGOvy/tester-verify-20261206.log`（另涵蓋開發端原生 ALSA 溢位實測 `native-capture-overrun.log`：`real_capture_overrun_recovered=true`、`same_stream_and_reopen_passed=true`）。排除的 1 項 `rpi` 互動測項由實體 App 開關機觀察與 USER 判讀接續。
- **六項 Test ID 判定**：
  - `BETA-T-001` **PASS** — Pi 隔離安裝 `install.log`／`launcher-help.log` 列出隔離安裝根目錄 `run.sh`、任意目錄啟動、待命按鈕操作與日誌位置；由 `/tmp` 啟動完成第一輪原聲對話；缺設定案例（`missing-config.vpyLdA0P`）stderr 輸出 `ERROR: config file is missing; provide --config FILE.` 且 exit `2`。
  - `BETA-T-002` **PASS** — Pi loopback peer 錄得 `valid_mqtt_commands=1`，USER 確認僅聽一次「已送出。」；`broker_offline_logged=True` 期間完成 Session 3 語音對話；重啟同一 broker 後送出通知，USER 確認播報一次且含「外部通知：」標示（`peer.log`、`manual-public-summary.log`）。
  - `BETA-T-003` **PASS（Look 場景經 USER 免重測）** — Pi 共同單調時鐘量測（`startup-timing.log`）：App 至按鈕就緒 **51.133 s**（`button_armed_offset_ns=51,132,766,782`）、Vision 至 READY **4.164 s**（`vision_received_offset_ns=6,763,701,288`）、黑圖暖機 **2.239 s**（`warmup_complete_offset_ns=6,763,530,993`），`ordered=True`。Vision 約佔總等待 8%，**決議維持現行循序啟動與單次黑圖暖機**（其餘等待未細分定位）。自動回歸與實機啟動確認 Boot v2.0 不延後按鈕就緒。Look 辨識杯子與筆電均在取景內，USER 指示免重測單杯場景。
  - `BETA-T-004` **PASS** — Pi 主輪操作確認對話可讀、中斷停止揭露且回待機清除未漏至 Session 3、60 秒待機黑屏後短按喚亮、`display_degradation_count=0`、停止後全黑；新開關機動畫輪（`~/beta-display-align.jaJDGOvy`，`boot-v2-app.exit`／`boot-v2-app-replay.exit`／`boot-v2-recording.exit` 均為 `0`）由 USER 實機觀看並錄影確認 Boot v2.0（78 幀 3D 流星→Snowboard 飛出→水平雪山循環→待命）、輸入打字靠右與 Shutdown v2.0（28 幀入袋拖離至全黑）無問題；受影響自動回歸 26 passed／1 deselected 在工作站與 Pi 均通過。
  - `BETA-T-005` **PASS** — 同一 App 完成三個連續 Session（含播音中斷無遲到播音）與正常停止／同入口重啟問答（`normal_exit_count=2`、`app-second.exit=0`、`app-restart.exit=0`）；實機復原 3 次 ALSA 溢位且 `capture_fatal_count=0`。資源取樣：`MemAvailable` 前 `2,542,800 kB` → 後 `1,934,656 kB`；CPU 溫度前 `49.6 °C` → 後 `54.0 °C`（`resources-before.log`、`resources-after.log`）。
  - `BETA-T-006` **PASS** — Pi 私有掃描涵蓋本輪產品日誌與兩份終端輸出（`privacy_log_files_covered=3`），涵蓋啟動、語音、MQTT 派發、broker 離線與重連通知，`privacy_violation_count=0`；原始日誌僅留於 Pi 私有目錄（`manual-public-summary.log`）。
- **交付檢查與保留觀察** — `run.sh` 與操作說明、啟動流程決策及 [Beta inventory](../status/development.md#beta-inventory) 皆已核對完整（Core 與自有素材持有人授權聲明依既有記錄待確認；inventory 可於收尾同步註記 Boot／Shutdown v2.0）。既有「準備中」纜車偶發卡幀依 USER 指示保留為觀察，未列為已修復；`tests/test_m3_aud_001_002_003_004.py` 末尾輸出驗證段雖縮排於 `test_beta_repeated_capture_overrun_releases_stream_without_retry_loop` 內，但仍實際執行並通過，不構成產品缺陷。本結果獨立於既有 M7 Accepted 紀錄。
- **證據定位** — Pi `~/beta-display-align.jaJDGOvy/tester-verify-20261206.log`、`boot-v2-regression.log`、`boot-v2-recording.exit` 與 `~/beta-dev-c928870-fix1.eAxRpyyW/{startup-timing.log,resources-before.log,resources-after.log,manual-public-summary.log,portable.log,native-capture-overrun.log,install.log,launcher-help.log,peer.log,missing-config.vpyLdA0P/}`。

**Disposition — BETA Verify PASS（`BETA-T-001`–`BETA-T-006`）。** 下一步由 **Designer** 填入 [BETA Evidence Index](../milestones/BETA.md#53-evidence-indexbeta-accepted-時填入)、更新 `docs/status/current.md` 並依 [`docs/roles/git.md`](../roles/git.md) 準備提交草案供 USER 核准（Tester 不直接修改 `current.md`）。

## 5. Beta-ext Voice R1 增量 Test Spec（2026-12-07）

**Disposition：B+C Verify PASS（2026-12-07）；正式結果見 §5.5。**
依 [BETA §6.1](../milestones/BETA.md#61-beta-ext-voice-r1)、
[Ch 10 TTSConfig](../implement/ch10_config.md) 與
[TTS §6.4](../implement/ch_m4a_audio_production.md#64-beta-ext-voice-r1-增量2026-12-07)。
本節是目前 Voice R1 工作包的測試權威，與 §1–4 已 Accepted 的 `BETA-T-001`–`006` 結果分開。
不重跑 BETA 全矩陣，不開新訓練／音質排名或 Deploy 測試；不增加 review／freeze／互簽。
Designer 可依本節 Ready disposition 同步 current routing；不需要另一次文件核准才交 Developer。

### 5.1 價值、風險與執行準備

| Test ID | 要防止的產品失敗 | 執行環境 |
| --- | --- | --- |
| `VR1-A-001` | 原聲設定不相容、錯選音色、錯配被接受、設定工具破壞其他能力 | 工作站與 Pi 的受影響自動測試 |
| `VR1-A-002` | R1 固定生成設定遺漏、重複增益或削波造成音量失真 | 工作站與 Pi 的受影響自動測試 |
| `VR1-P-001` | 共用 factory／adapter／worker 改動導致原聲無法完成對話 | Pi 正式 App、實體音訊 |
| `VR1-P-002` | R1 未接入正式對話、中斷仍播舊音、下一輪無聲或明顯資源影響 | Pi 正式 App、實體按鍵及音訊 |
| `VR1-P-003` | R1 缺件仍 READY、靜默換音色、無法切回原聲 | Pi 代表缺件與原聲復原 |

只追加對上述風險有判定價值的 assertions。中斷測試直接確認舊播音停止與下一輪可用，不附加
通用 owner 清單或每個 case 的關機矩陣。若實作另外改到錯誤收斂或 worker 終止路徑，再加入
直接對應的現有回歸；不得僅因沿用模板要求全量 lifecycle 測試。

執行準備：

- 使用 BETA Accepted 基礎加上本次 Voice R1 增量，從同一待驗內容建立 Pi 隔離安裝。
  本節編寫時尚無 Developer candidate；正式 Verify 前由 Developer 提供實際版本／工作樹
  定位、啟動與測試命令及 Pi 位置。未實作或無法定位時不執行產品驗收，也不填 PASS。
- 設 `VR1_APP` 為該安裝的絕對路徑，`VR1_PYTHON` 為其測試用 Python，`VR1_REPO` 為待驗
  checkout；`VR1_BASE_CONFIG` 是保留的目前原聲產品設定，省略 `voice_profile`；
  `VR1_CONFIG` 為工具從該設定另存的 R1 設定。兩份設定均使用目前 Core 的真實 ASR／LLM／
  TTS／音訊及按鍵，僅改本次 TTS 必要欄位。資產使用 BETA §6.1.2 的明確路徑，不套舊 POC
  整份設定；資產及原始設定保留 Pi 私有目錄，不進 Git。
- Pi 已有 R1 資產，測原聲時也保留它們，用來發現錯誤的自動選用。原聲與 R1 App 依序執行，
  不同時占用按鍵與音訊。若另一條線在同機運行服務，由 operator 先停止該服務；本線不修改
  Deploy 設計或設定。
- 使用同一 `run.sh` 以 `--config` 切換設定。正常對話每次 App 上限 15 分鐘，到限正常停止，
  未完成項目記 `Incomplete`；各產品階段沿用現行 timeout。缺件啟動外層上限 180 秒，測試
  套件上限 300 秒；外層逾時不是產品正常退出，也不是 PASS。
- 沿用產品既有私有日誌位置，記下本輪範圍。移轉內容如確實需要核對，由 operator 在邊界
  獨立做一次；測項及 App startup 不計算或驗證 source／patch／config／model／artifact／
  evidence／text digest。

### 5.2 自動測試

#### `VR1-A-001` 設定相容、選用及保存

透過正式 `load_config()`／factory 與設定工具執行，native engine 可使用能觀察實際載入參數的
替身；不以固定回傳成功的 mock 代替設定解析或 profile 分派。

1. 同一有效原聲設定，分別省略及明寫 `voice_profile: baseline`，均選
   `matcha-zh-en-default-sid-0` 與原聲模型。即使 R1 資產存在，factory 仍建立原聲路徑。
   這兩次是預設相容與顯式選擇的同一測試，不另開全產品案例。
2. 明選 `r1`、`matcha-r1-sid-0`、`artifact_lock_path: null` 及有效資產路徑，factory
   將 R1 選擇傳到 adapter／worker；不讀原聲 lock、不搜尋 POC 路徑、不載入原聲模型。
   不以 wire 欄位或類別內部形狀相同作 assertion，只驗證實際選用。
3. 各用一例不支援的 profile、`baseline` 配 R1 voice ID、`r1` 配原聲 voice ID，以及
   `mock`／`null` 配 `r1`。要求正式解析／validation 拒絕並指出相應欄位；不得先載入 native
   模型。原聲及 mock／null 其餘行為只跑實作直接影響的既有測試。
4. 由含至少一個非 TTS 相對路徑的測試產品設定生成 R1 設定。直接比較原設定前後實值，原檔
   不變；用正式 loader 載入兩份設定，非 TTS 欄位的有效值與解析後路徑一致。R1 設定只改
   設計要求的 TTS 欄位；不將私有設定內容或路徑輸出到公開結果。

**PASS**：上述有效選擇與拒絕分支全部成立，且設定工具保留原聲與其他能力設定。

#### `VR1-A-002` R1 生成 profile 與增益

1. 使用能捕捉 native engine 建構／生成參數的替身，經實際 worker 合成路徑確認
   `model-steps-6.onnx`、指定 Vocos、noise `0`、sid `0`、speed `1`、length scale `1`、
   CPU `2` threads、max one sentence、silence scale `0.2`。ODE6 由模型選擇表達，
   不新增可調 ODE 設定或檢查模型 digest。重用同一實際設定傳遞測試確認 baseline 仍用原聲
   參數，不強制測試數量或逐欄 snapshot。
2. 對實際增益／PCM 轉換路徑各輸入一段靜音、低峰值及會觸發限幅的已知 float 樣本。
   非靜音參考倍率為 `10 ** (7.7033 / 20)`；若放大後峰值超過 `0.95`，用
   `0.95 / max(abs(samples))` 作整句倍率。靜音保持靜音；其餘樣本以同一倍率縮放，
   S16_LE 量化與參考值差不超過一個 LSB，峰值不超過 `0.95` 加一個 LSB。
   以實際輸出樣本驗證未重複增益、未逐樣本硬削波、未加入 EQ／壓縮。
3. 驗實際輸出為非空 `16 kHz mono S16_LE`、byte 數可整除 2；不在本測項重測 Audio HAL
   已 Accepted 的格式轉換，真實出聲由 Pi 情境覆蓋。

**USER 選定 B+C 的增量（2026-12-07）**：前述增益 oracle 仍驗證 EQ 前的整句倍率；在實際 worker 合成路徑另用已知混合頻率訊號驗證 R1 EQ：20 Hz 相對 2500 Hz 的能量下降、2500 Hz 相對 400 Hz 提升，非限幅案例的整段 RMS 保持在量化容差內，峰值不超過 0.95 加一個 LSB；全零不產生噪音。只驗有實際產品價值的頻帶與音量邊界，不逐個係數作 snapshot。確認原聲實際合成路徑不套 EQ。Pi 的 `VR1-P-002` 改用帶此 EQ 的 worker，R1 測試設定明確設 `core.audio.output.volume_percent: 35`；原聲保留原設定。這是 USER 授權的非 TTS 音量例外，設定工具本身仍須保留非 TTS 有效值。重跑本次直接影響的自動測試與 Pi 三情境，先前未帶 EQ 的 run 不作 B+C 通過證據。新增 EQ 在 TTS child 執行，不可造成舊片段在中斷後送出；沿用本輪中斷／下一輪驗證即可，不擴充全量 lifecycle 矩陣。

**PASS**：profile 正確傳遞，增益及輸出滿足上述條件。這些是產品參數與失真邊界，不能以
聽感偏好取代。R1 悶糊／英文／數字前端限制不另立音質升級門檻。

Developer 將上述測試納入既有 config 與 TTS 測試模組，若工具需獨立測試可加直接對應模組。
適用套件的最小命令形式如下；在工作站及 Pi 各執行一次，先將變數設為實際路徑：

```bash
cd "$VR1_REPO"
PYTHONPATH=src timeout 300s "$VR1_PYTHON" -m pytest -q \
  tests/test_config.py tests/test_m4a_tts_001.py tests/test_m4a_tts_002.py
```

若另有本工作包的工具測試模組，在同一次命令附加該模組；Developer 必須提供最後的完整命令。
適用案例全數通過，不能以 skip／xfail 代替。此處只是執行規格，未執行也不宣稱現有套件已覆蓋 R1。

### 5.3 Pi 正式產品情境

#### `VR1-P-001` 原聲設定向後相容

1. 保留已存在的 R1 資產，從安裝目錄外，用省略 `voice_profile` 的原聲設定啟動正式 App：

   ```bash
   cd /tmp
   "$VR1_APP/run.sh" --config "$VR1_BASE_CONFIG"
   ```

2. 待機後短按，透過麥克風問「請問大象有幾條腿？」或其他能正常回答的簡短問題，聽完回答。
   由實際模型選擇的 runtime 值確認使用原聲，並實聽喇叭輸出；不以 voice ID 日誌單獨代替
   真實選用與出聲。正常停止 App。

**PASS**：既有設定可啟動，真實 ASR／LLM／TTS 完成一次語意相符且可聽的原聲回答；未因 R1
資產存在而改選 R1。既有 BETA 證據不替代這次共用程式修改後的原聲回歸。

#### `VR1-P-002` R1 對話、中斷、下一輪及資源觀察

1. 用同一安裝入口指定 `VR1_CONFIG` 啟動，透過實際載入值確認 R1 模型與固定生成 profile。
   在待機時記一次整機 `MemAvailable`。短按並透過麥克風提問，聽完一輪 R1 回答。
2. 在這一輪回答記錄單調時鐘的 Speak 開始，以及 AudioOutput 第一次成功向實際 HAL 寫入
   非空音訊的時間，兩者差為本輪首個音訊輸出等待。它包含整段合成等路徑，不能拿 worker
   首 PCM 或 POC `0.56–0.97 s` 冒充；HAL 寫入時間也不宣稱等於人耳聽到首聲的時間。
3. 再問一個會出聲的問題，在喇叭正播放回答時短按中斷。觀察舊回答停止，依現有按鍵流程
   進入下一輪一般問答，確認可再次出聲，且沒有舊回答延後混入。復原若重建 worker，確認
   新 worker 實際仍選 R1；不額外故障注入以強迫每次都重建。
4. 從 TTS READY 至上述下一輪結束，收集這段期間實際使用的 TTS 子程序 `VmHWM`，如因
   中斷重建則涵蓋前後兩個程序；記錄各程序的 RSS 高水位及其中最大值，不將單程序值稱為
   整機峰值。整機在待機、第一輪合成期間及下一輪後各取一次 `MemAvailable`，保留取樣階段
   與數字，不將離散樣本稱為整機最低值。正常停止 App。

**PASS**：正式 R1 對話可聽、中斷後舊回答停止、下一輪能再出聲且仍用 R1；有可解釋的首聲
等待與記憶體觀察。POC `236–244 MiB` 僅為 TTS 參考，不是 PASS 上限。不得自行新增延遲／
記憶體數值門檻。若產品已 timeout、無聲或崩潰，對應行為直接 Fail；若觀察到其他能力明顯
受影響，將具體受影響行為交 Designer 確定追加範圍或門檻後再結案，不擴為全量 Look／MQTT。
無法取得所需量測時，行為可分別記錄，但本 Test ID 為 Incomplete。

#### `VR1-P-003` 代表缺件失敗與原聲復原

1. 從有效 R1 設定另存測試設定，僅把 `vocoder_path` 改成新建空目錄下不存在的檔案。
   不移動／刪除正式 R1 或原聲資產。設 `VR1_BAD_CONFIG` 為該測試設定路徑、`VR1_CASE` 為
   Pi 私有結果目錄；記下本次 App 日誌起點。

   ```bash
   timeout --signal=INT --kill-after=60s 180s \
     "$VR1_APP/run.sh" --config "$VR1_BAD_CONFIG" \
     >"$VR1_CASE/stdout" 2>"$VR1_CASE/stderr"
   VR1_EXIT=$?
   ```

2. 保留退出碼，檢查本輪終端與產品日誌。錯誤須能定位 TTS vocoder 缺件；TTS 不報 READY，
   不改載原聲、不進入可用對話。App 須主動非零退出，`124`／`137` 或 operator 強制停止
   不算產品正確退出。
3. 不刪 R1 資產，也不重裝原聲，立即用同一 `run.sh` 指定保留的 `VR1_BASE_CONFIG` 重啟。
   短按、麥克風提問並聽完一輪原聲回答，再正常停止。

**PASS**：代表缺件清楚失敗而無靜默 fallback；改回既有原聲設定即可重啟及真實出聲。
其他必要資產的缺件只有實作走不同且有風險的路徑才追加，不逐檔建立 Pi 矩陣。

### 5.4 判定與交付

- `VR1-A-001`–`002` 與 `VR1-P-001`–`003` 的本次執行結果見 §5.5；本節不改寫 BETA Accepted。
- 正式 Verify 以同一待驗內容完成適用自動及 Pi 情境後，逐 ID 記 PASS／Fail／Incomplete。
  任一適用 Fail 回 Developer；缺實機、量測或人工出聲觀察為 Incomplete，不得寫 Accepted。
- 證據僅記待驗內容及 Pi run 的必要定位、完整測試命令、結果與本節要求的量測，原始資料留在
  Pi 私有目錄。公開結果不含 transcript／TTS text／raw model output／PCM／credential／
  私有設定內容；以 stable error code、選用正確與出聲等 boolean、必要 count 及時間／記憶體
  數字表達結果。日誌隱私檢查只掃本輪產品新增路徑，與本輪私有測試文字直接比較，不算 digest。
- 全部適用情境 PASS 且設計要求的資源影響已處理，才向 Designer 回報可記錄
  **Beta-ext Voice R1 Accepted**；原聲仍為預設，保留已知聽感限制。Pi 上待提交內容與回工作站
  後內容一致才可依 Git 規則準備 commit；本次未 commit。


### 5.5 B+C Verify — PASS（2026-12-07）

- **範圍／內容**：Base `1ad1570f7435358f2a84c62ba84ff9bb399c0652` 上的 Voice R1 工作樹，包含 USER 選定的 B EQ；R1 整合設定明確選 `voice_profile: r1`、播放音量 35%。原聲預設與原聲設定保留。此結論不取代 BETA Accepted，也不表示 Deploy 已驗證。
- **Pi run**：`~/voice-r1-core-dev-20261207.jg8YoceR/bc1`；`repo/` 為待驗 source、`app/` 為獨立安裝、`verification/` 為本輪正式產品操作與觀察。未帶 EQ 的前輪只作開發觀察，不拼入本次結果。

| Test ID | 結果 | 本輪證據與判定 |
| --- | --- | --- |
| `VR1-A-001` | PASS | 工作站 Python 3.12.3 與 Pi Python 3.13.5 的 8 個受影響模組各 99 passed，涵蓋原聲省略／顯式 profile、錯配拒絕、R1 factory、設定工具與相對路徑保留；`/tmp/voice-r1-bc-workstation-tests.log`、Pi `pi-tests.log`。完整命令見 Developer status，無 skip／xfail。 |
| `VR1-A-002` | PASS | 同一套件驗固定生成參數、增益、R1 EQ 頻帶與 RMS／峰值邊界、原聲不套 EQ及全零輸出。移轉邊界另以實值比較 source／測試／工具與 installed source，差異 0；整合 EQ 與 USER 選定 B 波形比較，sample count 相同、最大差異 0 LSB，均非 startup 或每測項的 digest assertion。 |
| `VR1-P-001` | PASS | 同一 B+C 候選由保留原聲設定正式重啟、實體麥克風問答與喇叭出聲；USER 回報「原聲測試沒有什麼問題」。`app/logs/application.log`、`verification/restore.stdout.log`、`restore.exit`（0）；TTS failure／ERROR／CRITICAL count 皆 0。 |
| `VR1-P-002` | PASS | 依 §5.3 的正式對話／播音中斷／下一輪操作指示完成 B+C 主輪，USER 回報「好了，測試完成」；使用整輪完成回報，不額外要求逐項口述簽核。`r1.application.log`、`r1-observations.jsonl`、`r1.exit`（0）；已確認 live R1 與音量 35%，14 次 Speak begin→成功首個 HAL write，等待 310.929–1026.371 ms（不是 14 個對話輪），TTS 單程序 VmHWM 246,736 kB；未觀察到需追加其他能力驗證的資源失敗。 |
| `VR1-P-003` | PASS | 只將 R1 vocoder 指向不存在的測試檔，App 主動 exit 2、錯誤定位 `action.tts.vocoder_path`，未啟動產品 logger／硬體或靜默 fallback；之後保留 R1 資產，改回原聲設定完成 P-001 同次重啟與麥克風對話，不重裝。`missing.stdout.log`、`missing.exit` 與上述 restore 證據。 |

- **資源與隱私觀察**：TTS READY 的 MemAvailable 2,838,928 kB；首寫入的離散樣本 2,066,032–2,118,480 kB；process exit 3,686,208 kB。不把離散樣本稱作整機峰值，也不以 POC 數字當門檻。R1 主輪 TTS failure／ERROR／CRITICAL count 均 0；本輪已知測試文字在產品日誌命中 0。公開結果不含對話、PCM 或私有設定。
- **本輪 MQTT 附帶診斷**：起初缺少本機測試 broker，故一次 `MQTT_SEND_NOT_CONNECTED`；補啟 loopback broker／empty peer 後 App 重連、合法命令接收 1。`mqtt-status.json`、`mqtt-fixture.log`。這是 fixture 設置修正，不是 R1 音訊失敗或實際遠端服務驗收。
- **收尾與限制**：R1 及原聲 App 都正常 exit 0，臨時 broker／peer 已停止。保留 R1 悶糊／字音／英文／數字前端及 USER 指出的回音感觀察；原聲也有回音感，本次不宣稱去混響或音質全面升級。原始結果總表為 `verification/developer-result.json`，程式與私有設定／模型分開。交 Designer 記錄 Beta-ext Voice R1 Accepted；未 commit／push。
