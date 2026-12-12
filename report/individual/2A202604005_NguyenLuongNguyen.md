# Báo cáo cá nhân · Day26 Release gate — NguyenLuongNguyen-2A202604005

> Mọi nhận định dẫn bằng chứng của chính tôi: trace id, version/digest, metric trong report, dòng audit. Giờ trong báo cáo là GMT+7 (audit ghi UTC, cộng 7 giờ).

## 1. Thông tin

- Họ tên: Nguyễn Lương Nguyên
- MSSV (trùng `student.yaml`): 2A202604005
- Email: nglngnguyen@gmail.com
- Link repository: https://github.com/nglngnguyen-gh/K5-Track2-DAY26-NguyenLuongNguyen-2A202604005-LLMOps-AgentOps-Release-Observability
- Dataset version (in ra khi chạy `eval`): `ds-468a2bc20b` (main, 20 ticket); `ds-9baac52572` (peak, bonus B2)
- Hệ điều hành / Python: Windows 11 Pro / Python 3.12.10 (máy không có 3.11; CI GitHub Actions chạy 3.11)

## 2. CP1 — Trace agent ADK

Log chạy: `submission/evidence/cp1_run.log`. Lọc trên Langfuse theo User = `2A202604005`.

| Example | Trace | Bằng chứng | Ảnh |
|---|---|---|---|
| 1 — tool call | `345b393452a95250baa238f8a0030d83` | Span tool `say_hello` trả `{"greeting": "Hello Langfuse 👋"}` | `cp1_example1.png` |
| 2 — tên/tag/metadata | `hello-agent-request`, `55a57d9d00a0df4780d7cd649b7c4add` | Tag `google-adk`, `cookbook`; metadata `example = named-trace` | `cp1_named_trace.png` |
| 3 — pipeline | `research-pipeline`, `937611eb8b56fbe9e17644b49429fee1` | Span riêng `researcher` và `writer`, có token; `writer` tóm tắt đúng 2 ý `researcher` tìm (truyền qua `output_key="research"` → `{research}`) | `cp1_pipeline.png` |
| 4 — score | `adk-request`, `3cfdbd7d52fae66d951a3beabed2c3f1` | Score `user-feedback` = 1, NUMERIC, comment "The answer was helpful." | `cp1_score.png` |

**Vì sao Example 2 phải dùng `run_async()`:** `propagate_attributes(...)` gắn trace name, tag, metadata vào OpenTelemetry context của luồng đang chạy (contextvars). `run_async()` chạy agent ngay trong event loop hiện tại nên mọi span do instrumentation ADK tạo ra kế thừa context đó và mang attributes. `run()` là wrapper đồng bộ: nó chạy agent trong một thread/event loop khác, context không được truyền theo, nên span mất trace name/tag. Đối chiếu trên trace của tôi: trace Example 1 `345b3934…` (dùng `run()`) không có tag hay tên tùy chỉnh, còn trace Example 2 `55a57d9d…` (`run_async()` trong `propagate_attributes`) có tên `hello-agent-request`, đủ 2 tag và metadata.

## 3. CP2 — Release unit và baseline

- **Digest của v1:** `sha256:417e8368e80dc27a` (registry: v1, nhãn `production`; version label trên Langfuse `v1-417e8368`).
- **Trường trong digest / ngoài digest:**
  - Trong digest: `model`, `params`, `prompt`, `tools`. Đây là mọi thứ quyết định output. Đổi bất kỳ trường nào thì hành vi đổi, nên định danh phải đổi. `compute_digest` lấy đúng các trường này, serialize JSON với `sort_keys=True` (sắp xếp cả key lồng nhau) và separators cố định, rồi lấy 16 hex đầu của SHA-256.
  - Ngoài digest: `name`, `description`, `commit_message`. Đây chỉ là mô tả; sửa chính tả mô tả không được làm đổi version hay làm rollback "khác thứ đã chạy".
- **Metric baseline v1** (`submission/reports/eval-v1-417e8368.json`, n=20, judge coverage 100%):

| score | category | priority | escalate | json_valid | tool_error | p95 | cost/item |
|---|---|---|---|---|---|---|---|
| 68.3% | 85% | **50%** | 70% | 100% | 0% | 1074 ms | $0.000064 |

- **Field yếu nhất: `priority` (50%, sai 10/20)**, sai cả hai chiều (P1 bị hạ, P3 bị nâng). Ảnh lọc theo version: `cp2_langfuse_filter_v1.png`.
  - **T003**, trace `e8b95c62a641070395ce53bf42e33ab2` (`cp2_trace_T003.png`): "Đơn LX571497… trễ 5 ngày… khách hàng doanh nghiệp hạng VIP". Output `giao_tre / P3 / true`, gold `giao_tre / P1 / true`: category đúng nhưng ticket gấp nhất bị xếp thấp nhất.
  - **T007**, trace `3ab1a5c80d3763f53b650668df1afa5b` (`cp2_trace_T007.png`): "ghế văn phòng giao tới bị nứt… đã trả 11.500.000 đồng". Output `hang_hong / P2 / true`, gold `hang_hong / P1 / true`.
  - Thêm: T022 `5fd43b84962b3bea24c10ca7ea12011e`, câu hỏi thông tin chung bị nâng lên P2 (gold P3).
  - Nguyên nhân trong bundle: prompt v1 chỉ có "priority là P1, P2 hoặc P3", **không có tiêu chí** cho từng mức. Escalate (70%) yếu thứ hai vì cũng không có luật "escalate khi nào". Chi tiết: `cp2_baseline_analysis.md`.
- **Sửa `v1.yaml` sau khi đăng ký:** tôi đổi `temperature` 0.2 → 0.3 rồi chạy `eval --label production`. CLI từ chối (exit 1): digest mới `sha256:f749318531a3be89` khác `sha256:417e8368e80dc27a` trong registry (`cp2_tamper_v1.log`). Sau đó tôi hoàn tác bằng `git checkout`. Như vậy là đúng: version là bất biến. Nếu "v1" sửa được tại chỗ, rollback về v1 không còn khôi phục đúng thứ đã chạy, và đó chính là sự cố "đổi temperature lúc 23h mà không ai biết production đang chạy gì" trong đề. Muốn đổi thì tạo bundle mới, nhận version mới.

## 4. CP3 — Eval gate

- **Lần INCONCLUSIVE** (`cp3_gate_inconclusive.log`):
  `eval --bundle release/bundles/v1.yaml --limit 10` → `eval-v1-limit10.json` (n=10, score 66.7%), rồi `gate --baseline eval-v1-417e8368.json --candidate eval-v1-limit10.json` → **INCONCLUSIVE** (exit 2). Lý do: `candidate: n=10 < min_samples=15`.
- **Lần thử `scratch/v1-temp.yaml`** (`temperature` 0.2 → 0.9, digest `sha256:a20cae0b039ee835`; `cp3_gate_temperature.log`): score 58.3% (cat 75%, pri 40%, esc 60%) → **FAIL** (exit 1).

| Check | Giá trị | Ngưỡng | Kết quả |
|---|---|---|---|
| json_valid_rate | 1.00 | ≥ 0.95 | OK |
| tool_error_rate | 0.00 | ≤ 0.05 | OK |
| score_drop | **0.100** | ≤ 0.02 | **X** |
| p95_latency_ratio | 1.00 | ≤ 1.3 | OK |
| cost_ratio | 1.00 | ≤ 2.0 | OK |

  Temperature cao làm model "đoán" nhiều hơn ở cả 3 field, nhưng JSON vẫn hợp lệ, không lỗi tool, latency và cost không đổi. Chỉ check so với baseline bắt được.
- **INCONCLUSIVE khác FAIL:** FAIL nghĩa là đủ bằng chứng và thấy candidate tệ hơn. INCONCLUSIVE nghĩa là chưa đủ bằng chứng để kết luận. Bản `--limit 10` có score 66.7%, gần bằng baseline, nhưng 10 ticket quá ít để biết. Không được coi là PASS vì nếu thiếu bằng chứng mà vẫn cho qua thì chỉ cần chạy ít mẫu (hoặc judge chấm thiếu) là lách được gate. Gate phải trả lời "đã đủ bằng chứng để cho đi chưa", và câu trả lời mặc định khi thiếu bằng chứng là "chưa".
- **Vì sao `score_drop` so với baseline:** bản temperature 0.9 vẫn đạt 58.3%. Một ngưỡng tuyệt đối đặt thấp (ví dụ 55%) sẽ cho qua dù nó tụt 10 điểm so với production. Ngưỡng tuyệt đối không biết production đang ở mức nào. So với baseline mới bắt được kiểu "tụt vài điểm nhưng vẫn trên ngưỡng", và ngưỡng tự nâng lên khi production tốt hơn (sau CP4 baseline là v2 93.3%).

## 5. CP4 — Candidate và phát hành

- **Sửa gì trong `v2.yaml`** (digest `sha256:4bff6e65b871834f`): chỉ đổi `prompt`, giữ nguyên `model: logix-mini`, `params` và `tools`. Nhắm vào priority (50%) và escalate (70%) ở CP2:
  - Tiêu chí từng mức, rút từ quan sát dữ liệu: **P1** khi khách hàng doanh nghiệp VIP gặp sự cố, trễ ≥ 6 ngày, hoặc hàng hỏng ≥ 10.000.000đ; **P2** cho sự cố đơn thông thường; **P3** cho câu hỏi thông tin.
  - Luật escalate: true khi và chỉ khi ticket là P1.
  - Định nghĩa 5 category và 2 ví dụ input → output.
- **Metric v1 → v2** (release `rel-a13ceb1a69`, cùng 20 ticket):

| Metric | v1 | v2 |
|---|---|---|
| score | 68.3% | **93.3%** |
| category / priority / escalate | 85% / 50% / 70% | 90% / **95%** / 95% |
| p95 latency | 1074 ms | 1177 ms |
| cost / item | $0.000064 | $0.000103 |

- **Đánh đổi:** prompt dài hơn nên tốn thêm token input. Cost tăng ×1.61 (giới hạn policy ×2.0, đã dùng khoảng 61% biên tăng cho phép). p95 tăng ×1.10 (giới hạn ×1.3, mới dùng khoảng 1/3 biên). Đổi lại score +25 điểm, priority +45 điểm. Nếu sau này cần thêm ví dụ, cost sẽ là ràng buộc chạm trước.
- **Release:**
  - `release --candidate release/bundles/v2.yaml --judge-timeout 0.3` → **PAUSED**, `rel-f5b09ef1d3` (15:52:55). Judge chỉ chấm 17/20 (coverage 85% < 90%) cho cả baseline lẫn candidate → INCONCLUSIVE, production giữ v1. Evidence: `submission/reports/rel-f5b09ef1d3-{baseline,candidate,gate}.json`, `cp4_release_paused.log`.
  - `release --candidate release/bundles/v2.yaml` → **PROMOTED**, `rel-a13ceb1a69` (15:56:37). PASS cả 5 check, production → v2. Evidence: `submission/reports/rel-a13ceb1a69-*.json`, `cp4_release_promoted.log`.
- **PR check xanh:** https://github.com/nglngnguyen-gh/K5-Track2-DAY26-NguyenLuongNguyen-2A202604005-LLMOps-AgentOps-Release-Observability/pull/1 (run 48955196104, gate PASS; ảnh `cp4_pr_green.png`, log `cp4_github_actions_v2.log`).
- **So sánh trace v1/v2 trên cùng ticket T003** (`cp4_trace_v1_vs_v2.png`):
  - v1 `e4c8ffce4aa53d6dc4068782af4873f9` (version `v1-417e8368`) → P3
  - v2 `f957e089666e3aa630f6f6a29a82dd64` (version `cand-4bff6e65`) → **P1** (đúng)
  - Tương tự: T039 v1 `e33cb99f6cd75855d65154fe17a7720d` → P2, v2 `80f6d81bd0872f799ed959d66aa7c0c2` → P1.

## 6. CP5 — Báo cáo sự cố hotfix

- **Timeline** (12/12/2026, GMT+7):

| Giờ | Release / run | Sự kiện | Production sau đó |
|---|---|---|---|
| ~16:11 | — | `make-fault` sinh `v3-hotfix.yaml` ("Đồng bộ naming camelCase theo Order API v2"), digest `sha256:264128b0c1eea9ed` | v2 |
| 16:11:49 | PR #2, run 48956334195 | GitHub Actions `eval-gate` **FAIL** (đỏ), không merge | v2 |
| 16:12:42 | `rel-4b8305cd10` | `release` → **BLOCKED** | v2 |
| 16:13:12 | `rel-6112984c51` | Override `emergency-promotion-v1`, ticket INC-2612 → **OVERRIDE-PROMOTED** | **v3** |
| 16:13:20 | report `eval-v3-hotfix-264128b0.json` | `eval --label production` phát hiện regression: tool_err 100%, score 81.7%, p95 2197 ms | v3 |
| 16:13:33 | `rel-ac417390f7` | `rollback --to-version 2`, INC-2612 → **ROLLED-BACK** | v2 |

- **Thay đổi trong hotfix** (`diff --a v2.yaml --b v3-hotfix.yaml`, `cp5_diff_v2_v3.log`): trường pinned duy nhất khác là **`tools`**. Tham số của `lookup_order` đổi từ `order_id` thành `orderId`. Prompt chỉ khác cách YAML định dạng (block `|-` → chuỗi quoted), nội dung giữ nguyên nên `diff` không báo `prompt`. Commit message "đồng bộ naming" nghe vô hại, không nhắc gì tới việc đổi contract với backend.
- **Nguyên nhân gốc và chuỗi bằng chứng:**
  1. *Trường bị đổi:* `tools[0].parameters` `order_id` → `orderId`, trong khi backend Order API vẫn yêu cầu `order_id`.
  2. *Biểu hiện trong trace* (version `cand-264128b0`, release `rel-4b8305cd10`): span tool `lookup_order` báo `400 Bad Request: missing required parameter 'order_id'`. Không có kết quả tra cứu đơn nên priority bị đoán sai, latency tăng khoảng 1000 ms do lỗi tool:
     - **T003** `a28f82c61cf670ed13296d462aad46ed`: output P3 (gold P1), 2164 ms. Cùng ticket trên v2: `bc441299f6dc7c507cfefd387ded7a79` → P1, 1144 ms.
     - **T039** `b3e070f20f7de7ac581ea5ca32426ba0`: output P2 (gold P1), 2147 ms. Trên v2: `c0a249a8940286d12f72eeff31195ef5` → P1, 1127 ms.
     - Ảnh: `cp5_trace_T003.png`, `cp5_trace_T039.png`.
     - Sau override, trace production (version `v3-264128b0`): T003 `13fa1e34efd69da440038b2ab2fd8ea6` (P3), T039 `142fc6d06f80c9f28bf405f17c181373` (P2). Ảnh danh sách trace production sau override: `cp5_production_regression.png`.
  3. *Check gate hỏng* (baseline v2 vs v3):

| Check | Giá trị | Ngưỡng | Kết quả |
|---|---|---|---|
| json_valid_rate | 1.00 | ≥ 0.95 | OK |
| tool_error_rate | **1.00** (11/11 ticket cần tra cứu) | ≤ 0.05 | **X** |
| score_drop | **0.117** (93.3% → 81.7%) | ≤ 0.02 | **X** |
| p95_latency_ratio | **1.87** (1177 → 2197 ms) | ≤ 1.3 | **X** |
| cost_ratio | 1.00 | ≤ 2.0 | OK |

  Theo field: category 90% → 90%, escalate 95% → 95%, **priority 95% → 60%**. Lỗi tập trung đúng ở field phụ thuộc kết quả tra cứu đơn.
- **Nếu policy chỉ có ngưỡng tuyệt đối:** với policy hiện tại, lỗi này **vẫn bị bắt** nhờ ngưỡng tuyệt đối `tool_error_rate` = 1.00 > 0.05, vì lỗi nằm đúng ở tool. Nhưng nếu ngưỡng tuyệt đối chỉ về chất lượng (score ≥ 0.80 hay ≥ 0.70), v3 với score 81.7% và json_valid 100% sẽ **lọt qua**. Chỉ `score_drop` (−11.7 điểm so với v2) và `p95_latency_ratio` (×1.87) so với baseline mới thấy regression. Với một lỗi tinh vi hơn, chẳng hạn tool không lỗi mà trả dữ liệu sai, `tool_error_rate` sẽ không giúp được, chỉ còn check tương đối.
- **Override:** `--override emergency-promotion-v1 --ticket INC-2612 --reason "Sales yêu cầu phát hành hotfix Order API v2 ngay trong tối 12/12 dù gate FAIL; chấp nhận rủi ro, theo dõi production và rollback nếu regression"` (dòng audit `rel-6112984c51`). Override nên được kiểm soát:
  - Chỉ chấp nhận tên trong `allowed_overrides` của policy có version, bắt buộc reason + ticket. Code của tôi raise `ValueError` và không ghi gì nếu thiếu.
  - Cần người thứ hai duyệt (không tự override bản của chính mình hay của đồng nghiệp lúc 23h).
  - Có thời hạn: sau override tự chạy eval production, nếu xấu hơn baseline thì alert hoặc tự rollback.
  - Mọi override được ghi audit và review lại sau sự cố.
- **Rollback:** `python src/run.py rollback --to-version 2 --reason "v3-hotfix gây regression: lookup_order lỗi 400 (orderId thay vì order_id) trên 100% ticket cần tra cứu, priority_acc 95%->60%, p95 1177->2197ms" --ticket INC-2612` → `rel-ac417390f7`. Theo audit, từ lúc override (16:13:12) tới rollback (16:13:33) là **21 giây**, gồm cả lần eval quan sát production. Bản thân lệnh rollback chỉ dời nhãn `production` về v2 trong registry, chạy tức thì. Cần: số version đích (v2, digest `sha256:4bff6e65b871834f` đã kiểm khi load), lý do và ticket. Nhanh hơn rollback code vì không phải revert commit, chờ CI, build và deploy lại. Bundle v2 vẫn còn nguyên vì version bất biến.
- **Phòng ngừa:**
  - Contract test tool schema với backend trong CI: so tham số `tools` với spec Order API, đổi tên tham số phải đi kèm version API.
  - Branch protection: check `eval-gate` là required, PR đỏ không merge được.
  - Override cần 2 người duyệt và tự rollback nếu eval production sau override tụt quá `score_drop_max`.
  - Hiển thị `diff` của trường pinned (nhất là `tools`) ngay trong PR để reviewer không bị commit message đánh lừa.
- **PR check đỏ:** https://github.com/nglngnguyen-gh/K5-Track2-DAY26-NguyenLuongNguyen-2A202604005-LLMOps-AgentOps-Release-Observability/pull/2 (ảnh `cp5_pr_red.png`, log `cp5_github_actions_v3.log`).

## 7. Bonus

- **B1 — Canary** (`src/lab/canary.py`, `tests/test_my_canary.py`, 4 test):
  - `test_ramp_up_never_moves_open_sessions`: 2000 session gán ở 5%, tăng lên 25% rồi 50%, mọi session giữ cohort cũ.
  - `test_new_sessions_follow_current_percent`: session mới theo tỉ lệ hiện tại, tỉ lệ canary xấp xỉ 25%.
  - `test_abort_drains_canary_and_routes_new_sessions_to_stable`: abort trả đúng danh sách session canary đang mở (trừ ticket đã đóng), session cũ giữ cohort để drain có kiểm soát, session mới đi stable.
  - `test_reopened_ticket_is_reassigned_after_end_session`: ticket mở lại sau khi đóng được gán lại theo trạng thái hiện tại.
  - Kiểm chứng: thay `assign` bằng bản bốc thăm lại mỗi lượt thì 2/4 test fail.
  - **Vì sao hash ổn định theo session_id vẫn chưa đủ:** bucket của session cố định, nhưng nếu mỗi lượt so bucket với tỉ lệ *hiện tại*, một session có bucket trong [5, 25) là stable ở 5% rồi thành canary khi tăng lên 25%. Ticket đổi bundle giữa hội thoại (prompt/tool khác, câu trả lời có thể mâu thuẫn với lượt trước), và metric canary bị trộn giữa hai bundle. Phải lưu cohort ở lần gán đầu tiên.
- **B2 — Drift** (`b2_drift.log`, `b2_eval_peak.log`, report `eval-v2-4bff6e65.json`):
  - **PSI = 0.3493 → `drift`** (> 0.2). Phân phối category main → peak: giao_tre 40% → 57.5%, hang_hong 15% → 5%, sai_dia_chi 15% → 17.5%, hoan_tien 25% → 10%, khac 5% → 10%.
  - Cùng bundle v2 trên peak: score 93.3% → **78.3%**, category 90% → 70%, priority 95% → 85%, escalate 95% → 80%, json_valid 100% → **90%** (dưới ngưỡng 0.95; P012 `7b3a58b541a9eefa50eee9a61deee1fc` trả `"priority": P3"` thiếu ngoặc kép). p95 gần như không đổi (1184 ms). Bundle không đổi nhưng metric production vẫn tụt, nghĩa là có thể xấu đi mà không có release nào. Lưu ý: n=20 nên một phần chênh lệch là nhiễu mẫu; cần mẫu lớn hơn để kết luận chắc.
  - **Ngưỡng cảnh báo đề xuất:**
    - Tính PSI trên cửa sổ đủ lớn (≥ 200 ticket/ngày), không theo từng giờ.
    - PSI 0.1–0.2: `watch` (dashboard). PSI > 0.2 liên tục 2 cửa sổ: alert.
    - Chỉ page khi drift đi kèm chất lượng tụt (judge online hoặc mẫu có nhãn).
    - Dùng baseline theo mùa cho các đợt cao điểm biết trước để tránh báo động giả theo lịch.

## 8. Khó khăn và cách xử lý

- **Máy không có Python 3.11:** tôi dùng 3.12.10 (đề cho phép ≥ 3.10). CI vẫn chạy 3.11 và cho kết quả gate khớp số liệu local.
- **Report baseline bị ghi đè:** `eval --bundle v1.yaml --limit 10` mặc định ghi vào cùng tên `eval-v1-417e8368.json` với report baseline đầy đủ. Tôi đổi tên file n=10 thành `eval-v1-limit10.json` (nội dung giữ nguyên) và khôi phục baseline từ commit trước (kiểm lại n=20, score 0.683), không sửa nội dung JSON nào. Bài học: dùng `--out` khi eval cùng một bundle với tham số khác.
- **GitHub Actions không chạy trên PR #1:** API báo Actions đã bật nhưng không có run nào, kể cả khi đóng rồi mở lại PR. Repo tạo từ template cần xác nhận bật workflow trên tab Actions. Sau khi bật, tôi push một commit rỗng để kích hoạt lại và check chạy xanh.
- **Langfuse API đọc trace v3 đã bị gỡ:** khi tra lại trace id của CP1 bằng SDK (`api.trace.list`), Langfuse Cloud trả `410 LANGFUSE_V3_API_REMOVED` (endpoint `GET /api/public/traces` bị gỡ từ 16/11/2026). Tôi chuyển sang `GET /api/public/v2/observations` rồi gom observation theo `traceId` để lấy trace id của 4 example. Phần ghi trace qua OpenTelemetry không bị ảnh hưởng.
- CP1 chạy với Gemini không gặp lỗi 429/503.

## 9. Tự đánh giá

- Điểm tự chấm theo `RUBRIC.md` (dự kiến; phần test ẩn chưa biết kết quả):

| Tiêu chí | Tự chấm | Căn cứ |
|---|---:|---|
| C1 — Trace ADK | 10/10 | Đủ 4 trace đúng yêu cầu + ảnh; giải thích `run_async` dẫn trace `345b3934…` / `55a57d9d…` |
| C2 — Release unit, baseline | 15/15 | Test digest công khai pass; report v1 sinh bằng CLI có trace; priority 50% + 2 trace; thử sửa v1 bị chặn |
| C3 — Eval gate | 24/25 | Test gate công khai pass, xử lý đủ luật thiếu bằng chứng; có lần INCONCLUSIVE và FAIL. Trừ hờ 1 điểm cho test ẩn chưa biết |
| C4 — Candidate, phát hành | 20/20 | v2 PASS (+25 điểm score, priority 50→95%), đánh đổi cost ×1.61/latency ×1.10; audit paused → promoted; PR #1 xanh |
| C5 — Sự cố hotfix | 20/20 | BLOCKED + PR #2 đỏ; nguyên nhân gốc qua diff + 3 check hỏng + trace; override có reason/ticket; rollback về v2 |
| C6 — Báo cáo, nộp bài | 9/10 | Đúng tên repo/file, đủ JSON, ảnh trace. Tự trừ 1 điểm vì sự cố report bị ghi đè ở CP3 (đã xử lý, nhưng làm repo khó theo dõi hơn) |
| **Tổng** | **98/100** | |
| Bonus B1 / B2 | 5/5, 5/5 | 4 test tự viết (fail khi bốc thăm lại); PSI 0.349 + eval peak + ngưỡng cảnh báo |
- Điều tôi học được nhiều nhất:
  - **Gate phải hỏi "đủ bằng chứng chưa" trước khi hỏi "tốt không".** Lần `--judge-timeout 0.3` cho v2 score 94.1%, cao hơn cả lần PASS, nhưng chỉ chấm 17/20 nên vẫn PAUSED. Nếu chỉ nhìn điểm, tôi đã cho qua một kết quả chưa đủ tin cậy.
  - **So với baseline bắt được thứ ngưỡng tuyệt đối bỏ lọt.** Bản temperature 0.9 (58.3%) và hotfix v3 (81.7%) đều có JSON hợp lệ 100%. Chỉ `score_drop` và tỉ lệ latency so với production mới cho thấy chúng tệ hơn.
  - **Commit message không phải bằng chứng.** "Đồng bộ naming camelCase" nghe vô hại nhưng đổi contract tool, làm 11/11 lần tra cứu lỗi. `diff` trường pinned + trace có version mới chỉ ra đúng nguyên nhân trong vài phút.
  - **Version bất biến + nhãn di động làm rollback rẻ.** Rollback chỉ là dời nhãn, mất 21 giây kể cả bước quan sát, không cần build hay deploy lại.

## 10. Tài liệu tham khảo

- Slide Day26 (§1–§5); Langfuse Cookbook "Observability for Google ADK"; tài liệu Google ADK (Workflow, `output_key`); Langfuse Python SDK v4 (`propagate_attributes`, `create_trace_id`, `create_score`).
- Công cụ AI đã dùng: Claude Code (Claude Opus 5.5). Dùng để đọc đề, gợi ý và viết code các TODO (CP1 `part1_adk_tracing.py`, `compute_digest`, `decide`, `decide_and_record`, B1/B2), chạy lệnh CLI, tổng hợp số liệu từ report và soạn bản nháp báo cáo. Tôi đã kiểm tra lại các số liệu, trace id và nội dung.
