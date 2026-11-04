# Current handoff

- Updated: 2026-11-03
- Writer: Designer only
- Current milestone: M6 Look
- Current stage: **M6 Developer convergence complete — Tester Verify gate open**。M5 MQTT Verify PASS（Accepted）；證據見 [`test_spec_M5_mqtt.md` §9](../test_spec/test_spec_M5_mqtt.md)。
- Next owner: Tester（M6 Look formal Verify）
- Tester entry: **M6 Verify 已開啟**。先依 2026-11-03 USER delta 將 [`test_spec_M6.md`](../test_spec/test_spec_M6.md) 的 positions 契約改為 `左邊／中間／右邊`，移除顏色／文字人工問題與本次不需重跑的 error／lifecycle follow-up，再對下列 candidate identity 建立全新 verification run。
- Verified baseline: `8a64165b142942219679960277e03989cc99657b` 加上 Pi checkout `m5mqtt-formal-verify-20261027-01` 驗收的 M5 MQTT 變更。

## Exact routing

| Owner | 下一步 | 最小讀取範圍 |
| :--- | :--- | :--- |
| Tester | 對齊 current Test Spec 後，在指定 Pi checkout 以全新 `verification/m6-formal-verify-20261103-01/` 驗證待提交相同 bytes，記錄 Test ID disposition 與 evidence locator | [test_spec_M6.md](../test_spec/test_spec_M6.md)、[development.md §M6](development.md)、[M6 §1–§2、§5](../milestones/M6.md)、[model_spec.md §7](../model_spec.md#7-m6-look--yolo26s-design-selection-2026-10-31)、[candidate-process.md](../roles/candidate-process.md) |

## Candidate identity for Verify

- Base SHA: `e4420e6a0ad13bcbd0a5d62c060f0b28ed8b0158`
- Protected content digest: `b96641a3fde89590ae2034c48fb6bd80cd31d3957be93ed6e7912e3124c0e2f8`
- Pi checkout: `~/m6-dev-20261101/repo`
- Product config: `~/m6-dev-20261101/product.local.yaml`
- Transfer boundary: full protected file-set checksum dry-run against the Pi checkout reported no differences on 2026-11-03.
- This is a pre-commit candidate identity under `candidate-process.md`; no provisional candidate SHA or commit exists.

## Scope boundary

M6 主線是 Camera → YOLO → 確定性結果整理 → 原 Conversation 接續回答；真相機、YOLO runtime
與 Audio／Gemma 在 Pi 共存須實測。成功空偵測與 capture／inference 失敗分開處理，只根據本次
提供的 facts 回答。VLM 兩段式描述是獨立、非阻擋 POC；Wake 與 read／Look 交錯不在本輪。

跨工作站接續時，先讀 `design.md`；它列出 POC 本機資料位置與產品 Verify 待驗範圍。照片、
模型權重、原始結果、逐張判讀及 diagnostic 腳本均未提交，目標工作站必須先取得這些
本機檔案或由同一來源重新準備，不能假定 `git pull` 會帶入它們。
