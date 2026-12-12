# CP2 — Baseline v1 (MSSV 2A202604005)

- Bundle: v1 `sha256:417e8368e80dc27a`, version_label trên Langfuse: `v1-417e8368`
- Dataset: `ds-468a2bc20b`, n=20, judge coverage 100%
- Report: `submission/reports/eval-v1-417e8368.json`

| Metric | v1 |
|---|---|
| score | 68.3% |
| category_acc | 85.0% |
| **priority_acc** | **50.0%** (yếu nhất: 10/20 ticket sai) |
| escalate_acc | 70.0% |
| json_valid | 100% |
| tool_error | 0% |
| p95 latency | 1074 ms |
| cost/item | $0.000064 |

## Trace minh họa lỗi priority (output so với gold)

| Ticket | Trace id | Output | Gold | Nhận xét |
|---|---|---|---|---|
| T003 | e8b95c62a641070395ce53bf42e33ab2 | giao_tre / **P3** / esc=true | giao_tre / **P1** / true | Trễ 5 ngày + khách VIP doanh nghiệp mà xếp thấp nhất |
| T007 | 3ab1a5c80d3763f53b650668df1afa5b | hang_hong / **P2** / true | hang_hong / **P1** / true | Hàng hỏng giá trị 11.500.000đ bị hạ ưu tiên |
| T021 | f4b0302e4c3e256af99671d87dd51f07 | hang_hong / **P3** / true | hang_hong / **P1** / true | Tủ lạnh vỡ 11.500.000đ xếp P3 |
| T039 | 71d49958b85992835f143e69ee17ee78 | giao_tre / **P2** / true | giao_tre / **P1** / true | Trễ 6 ngày + VIP |
| T022 | 5fd43b84962b3bea24c10ca7ea12011e | khac / **P2** / false | khac / **P3** / false | Câu hỏi thông tin chung bị đẩy lên P2 |
| T002 | 36cd139d7e6cc56a87e0405da3290a87 | sai_dia_chi / **P3** / false | sai_dia_chi / **P2** / false | Hàng đang bị giữ ở bưu cục |

Category phân loại đúng hầu hết, nhưng priority lệch cả hai chiều (P1 bị hạ, P3 bị nâng).
Nguyên nhân trong bundle: prompt v1 chỉ có dòng "priority là P1, P2 hoặc P3" mà **không có tiêu chí
cho từng mức**, nên model đoán. Escalate (70%) yếu thứ hai, cũng vì không có luật "escalate khi nào".

## Thử sửa v1.yaml sau khi đăng ký
Sửa temperature 0.2 -> 0.3 rồi `eval --label production` -> bị chặn (exit 1): digest `sha256:f749318531a3be89`
khác `sha256:417e8368e80dc27a` trong registry. Log: `cp2_tamper_v1.log`. Đã hoàn tác bằng `git checkout`.
