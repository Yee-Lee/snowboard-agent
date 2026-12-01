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

暖機拖慢整機就緒或被延到首次 Look，或正式相機、辨識與原問題接續失敗。

1. 在 `BETA-T-001` 的首次正常啟動記錄下表三段耗時，統一以秒呈現。量測點由待驗內容提供。App 與 Vision 子程序使用同一台 Pi 的共同單調時鐘（例如 `CLOCK_MONOTONIC`），保留同一次啟動中黑圖 `predict()` 成功返回、App 收到 Vision `READY`、App 開放按鈕輸入這三個事件的時間戳。可以記原始時間戳，或記相對同一 App 啟動點的偏移。用 Session 1 的實際短按確認輸入可用，人工按下前的反應時間不計入。

   | 量測 | 起點 → 終點 |
   | --- | --- |
   | App 啟動 | 新 App process 啟動 → App 已可接受按鈕輸入 |
   | Vision 啟動 | 本輪 Vision 子程序啟動 → App 收到該子程序的 Vision `READY` |
   | 黑圖暖機 | Vision 子程序內呼叫本輪黑圖 `predict()` 前 → 呼叫成功返回 |

2. 第一個一般回答播畢、同一 Session 回到聆聽後，在相機正前方的素面背景放一個可清楚辨識的杯子，畫面內只放這一個目標。問「請看一下，前面有什麼？」。聽到準備語後保持安靜，觀察 `觀看` 及隨後的語音回答。完成後短按回待機。

**通過條件**

用同一次啟動的共同時間軸核對三個事件點，順序須為「單次黑圖暖機完成 → App 收到 Vision `READY` → App 開放按鈕輸入」。真相機與 YOLO26s 取得本次場景，App 不需下一次語音輸入便接續回答杯子，且未加上場景中沒有的物件。依三段耗時記錄 YOLO 對整體啟動等待的影響，以及維持流程或評估優化的理由。若改動啟動流程，補驗直接受影響的首次 Look 等待、能力可用性及失敗時的資源清理。[BETA §1.2](../milestones/BETA.md#12-固定化要求) · [既有 Vision 契約](../model_spec.md#7-m6-look--yolo26s-design-selection-2026-10-31)

### `BETA-T-004` OLED 顯示與待機保護

**風險**

上一個 Session 的畫面在中斷後仍更新，或待機保護與停止留下殘影或使下一輪無法喚醒。

1. 看實體 SSD1351 從開機畫面進入待命。Session 1 問答期間確認 StatusBar 活動和 Main 當輪文字可讀。
2. 在 Session 2 播音中短按時一併看 Main。中斷被接受後舊回答停止揭露，回待機時清除；Session 3 不再出現上一輪文字或更新。
3. 從 Session 2 真正回待機開始計時，60 秒不觸發新對話，觀察 OLED 全黑。此時以 Session 3 的短按喚亮，確認畫面切到本次準備或聆聽，並完成該輪對話。
4. 在第一次正常停止 App 後觀察螢幕全黑。

**通過條件**

現場操作員確認實體 OLED 從開機進入待命、問答可讀、中斷清除舊畫面、黑屏後可喚亮，以及停止後全黑。[M7 顯示與保護契約](../display_spec.md#73-權威活動投影與-main)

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

- Developer 依實際差異列出必要的回歸測試與具體產品風險，Verify 在 Pi 執行相應命令與上述實機操作。命令使用 timeout 並保留結果。例如啟動入口變更可執行 `timeout --kill-after=15s 10m "$BETA_TEST_PYTHON" -m pytest tests/test_app_launcher.py tests/test_app_install.py`；其餘路徑依實際變更選用既有測項。適用測試的 skip／xfail 不算通過。
- 核對已在 Pi 驗證的安裝內容含可執行的 `run.sh` 與啟停說明。檢查 Beta inventory 對本輪納入的組件有版本、來源、授權與已知限制。記錄 inventory 路徑與啟動流程量測結論。
- 保留本輪已驗證內容與 Pi 結果的定位、實際執行的命令及結果、六個 Test ID 的結果、三個啟動事件時間戳與三段耗時、兩次資源取樣和必要人工判讀。對同一份待提交內容取得所有適用結果後，將結論回報 Designer，供填入 [BETA Evidence Index](../milestones/BETA.md#53-evidence-indexbeta-accepted-時填入)。有 `Fail` 或 `Incomplete` 時將具體失敗或未完成項交回 Developer。BETA 驗收結果獨立於既有 M7 Accepted 紀錄。
