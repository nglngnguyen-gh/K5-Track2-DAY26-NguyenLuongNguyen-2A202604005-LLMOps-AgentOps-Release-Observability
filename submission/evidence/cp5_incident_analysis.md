# CP5 — Phân tích sự cố v3-hotfix (MSSV 2A202604005)

## Timeline (UTC, theo audit_log.jsonl)
| Thời điểm | Release | Sự kiện | Production sau đó |
|---|---|---|---|
| — | — | `make-fault` sinh `v3-hotfix.yaml` ("Đồng bộ naming camelCase theo Order API v2"), digest `sha256:264128b0c1eea9ed` | v2 |
| ~09:10 | PR #2 | GitHub Actions `eval-gate` **FAIL** (đỏ), run 48956334195 | v2 |
| 09:12:42 | rel-4b8305cd10 | `release` → **BLOCKED** (gate FAIL) | v2 |
| 09:13:12 | rel-6112984c51 | Override `emergency-promotion-v1`, ticket INC-2612 → **OVERRIDE-PROMOTED** | **v3** |
| ~09:13 | — | `eval --label production` quan sát: tool_err 100%, score 81.7% | v3 |
| 09:13:33 | rel-ac417390f7 | `rollback --to-version 2`, ticket INC-2612 → **ROLLED-BACK** | v2 |

## Nguyên nhân gốc
`diff v2 v3-hotfix`: trường pinned duy nhất thay đổi là `tools`.
Tham số của `lookup_order` đổi từ `order_id` thành `orderId`, nhưng backend vẫn yêu cầu `order_id`.
Mọi lần gọi tool trả `400 Bad Request: missing required parameter 'order_id'`. Prompt chỉ khác cách YAML
định dạng (block → quoted), nội dung không đổi, nên diff không báo `prompt`.

## Gate (rel-4b8305cd10, baseline v2 vs candidate v3)
| Check | Giá trị | Ngưỡng | Kết quả |
|---|---|---|---|
| json_valid_rate | 1.00 | ≥ 0.95 | OK |
| tool_error_rate | **1.00** (11/11 ticket cần tra cứu) | ≤ 0.05 | **X** |
| score_drop | **0.1167** (93.3% → 81.7%) | ≤ 0.02 | **X** |
| p95_latency_ratio | **1.87** (1177 → 2197 ms) | ≤ 1.3 | **X** |
| cost_ratio | 1.00 | ≤ 2.0 | OK |

Metric theo field: category 90% → 90%, **priority 95% → 60%**, escalate 95% → 95%.
Mất kết quả tra cứu đơn → model đoán sai priority (thường hạ mức); retry tool lỗi làm latency +~1000 ms mỗi ticket.

## Trace minh họa (version `cand-264128b0`, release rel-4b8305cd10)
| Ticket | v3-hotfix trace | v3 output | v2 trace (cùng lần chạy) | v2 output | Gold |
|---|---|---|---|---|---|
| T003 | a28f82c61cf670ed13296d462aad46ed | P3, tool lỗi, 2164 ms | bc441299f6dc7c507cfefd387ded7a79 | P1, 1144 ms | P1 |
| T039 | b3e070f20f7de7ac581ea5ca32426ba0 | P2, tool lỗi, 2147 ms | c0a249a8940286d12f72eeff31195ef5 | P1, 1127 ms | P1 |
| T001 | 530748406fedddd94ad02f81851b9bfe | P3, tool lỗi | f096f8142437cd3c347e915501ae4aa9 | P2 | P2 |

Trace production sau override (version `v3-264128b0`, report `eval-v3-hotfix-264128b0.json`):
T003 `13fa1e34efd69da440038b2ab2fd8ea6` (P3), T039 `142fc6d06f80c9f28bf405f17c181373` (P2).

## Chỉ có ngưỡng tuyệt đối thì có bắt được không?
- Policy có 2 ngưỡng tuyệt đối: json_valid ≥ 0.95 và tool_error ≤ 0.05. Lỗi này **vẫn bị bắt** nhờ
  `tool_error_rate` = 1.00, vì lỗi nằm đúng ở tool.
- Nhưng nếu chỉ có ngưỡng tuyệt đối về chất lượng (ví dụ score ≥ 0.80 hay ≥ 0.70) thì v3 với score 81.7%
  **lọt qua**: json hợp lệ 100%, score vẫn trên ngưỡng. Chỉ `score_drop` (−11.7 điểm so với v2) và
  `p95_latency_ratio` (×1.87) so với baseline mới thấy regression.

## Rollback
Rollback chỉ dời nhãn `production` trong registry về v2 (bất biến, digest `sha256:4bff6e65b871834f` đã kiểm),
không chạy eval, không build hay deploy lại. Override → rollback cách nhau 21 s theo audit. Cần:
version đích, lý do và ticket. Nhanh hơn rollback code vì không phải revert commit, chờ CI, build, deploy.

## Phòng ngừa
- Override cần người thứ hai duyệt, chỉ dùng tên trong `allowed_overrides`, bắt buộc reason + ticket, có hạn
  dùng và tự động alert hoặc rollback nếu production eval xấu đi sau override.
- Contract test tool schema với backend (Order API) trong CI; đổi tên tham số phải đi kèm version API.
- Branch protection: check `eval-gate` là required, không merge khi đỏ.
