# Bonus B1 + B2 (MSSV 2A202604005)

## B1 — Canary sticky theo session
- `src/lab/canary.py`: `assign` gán cohort một lần rồi trả lại cohort đã lưu; `abort` đặt aborted, canary_percent = 0,
  trả danh sách session canary đang mở (sắp xếp) để drain.
- `tests/test_my_canary.py`: 4 test (ramp 5→25→50% không đổi cohort; session mới theo tỉ lệ hiện tại ~25%;
  abort drain đúng danh sách, session cũ giữ cohort, session mới đi stable; ticket mở lại sau end_session).
- Kiểm chứng test có ý nghĩa: thay `assign` bằng bản bốc thăm lại mỗi lượt (không lưu assignment) →
  2/4 test **fail** (`test_ramp_up_never_moves_open_sessions`, `test_abort_drains...`).
- Vì sao hash ổn định theo session_id chưa đủ: bucket cố định, nhưng nếu mỗi lượt so bucket với tỉ lệ *hiện tại*
  thì session có bucket trong [5, 25) là stable ở 5% rồi thành canary khi tăng lên 25% — ticket đổi bundle giữa
  hội thoại (khác prompt/tool, trả lời mâu thuẫn). Phải lưu cohort lúc gán lần đầu.

## B2 — Drift đầu vào (PSI theo category)
`python src/run.py drift` (log: `b2_drift.log`)

| category | bộ của tôi (main, 20) | cao điểm (peak) |
|---|---|---|
| giao_tre | 40.0% | 57.5% |
| hang_hong | 15.0% | 5.0% |
| sai_dia_chi | 15.0% | 17.5% |
| hoan_tien | 25.0% | 10.0% |
| khac | 5.0% | 10.0% |

PSI = **0.3493 → drift** (> 0.2). Đóng góp lớn nhất: hang_hong (15→5%) và hoan_tien (25→10%), giao_tre tăng 17.5 điểm.

`eval --label production --dataset peak` cùng bundle v2 (`sha256:4bff6e65b871834f`), report `eval-v2-4bff6e65.json`:

| metric | main (rel-a13ceb1a69) | peak (ds-9baac52572) |
|---|---|---|
| score | 93.3% | **78.3%** |
| category | 90% | 70% |
| priority | 95% | 85% |
| escalate | 95% | 80% |
| json_valid | 100% | **90%** (P012, P015: `"priority": P3"` thiếu ngoặc kép) |
| p95 | 1177 ms | 1184 ms |

Bundle không đổi nhưng metric production tụt 15 điểm và json_valid xuống dưới ngưỡng 0.95: drift đầu vào đủ
làm production xấu đi mà không có release nào. Lưu ý trung thực: n=20 nên một phần chênh lệch là nhiễu mẫu
(mock rút ngẫu nhiên theo ticket id); muốn kết luận chắc cần mẫu lớn hơn hoặc chạy lặp.

Trace ví dụ trên peak: P012 `7b3a58b541a9eefa50eee9a61deee1fc` (JSON hỏng), P001 `07ee34afd09e21beaf8ee0e2160c5299`
(giao_tre bị xếp hoan_tien).

### Đặt cảnh báo để không báo động giả
- Tính PSI trên cửa sổ trượt đủ lớn (ví dụ ≥ 200 ticket/ngày), không theo từng giờ với vài chục ticket.
- 2 mức: PSI 0.1–0.2 → `watch` (chỉ log/dashboard); PSI > 0.2 **liên tục 2 cửa sổ** → alert.
- Chỉ page khi drift đi kèm metric chất lượng tụt (score/json_valid trên mẫu có nhãn hoặc judge online), vì
  drift phân phối mà chất lượng giữ nguyên thì không cần đánh thức ai.
- Mùa cao điểm đã biết trước: dùng baseline theo mùa (peak năm trước) để không alert theo lịch.
