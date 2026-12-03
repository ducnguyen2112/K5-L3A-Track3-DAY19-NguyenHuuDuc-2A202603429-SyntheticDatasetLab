# Kết quả chạy LAB 19

Báo cáo sinh từ `data/runs.jsonl`; mẫu thử lừa được đếm riêng trong `reports/redteam_summary.json`.

| Chỉ số | Giá trị |
|---|---:|
| Task đã thử | 20 |
| Lượt sinh/nhập | 20 |
| Lỗi gọi model | 0 |
| PASS | 20 |
| FAIL | 0 |
| Mẫu giữ sau dedupe | 20 |
| Task có cả PASS và FAIL | 0 |
| Cặp preference | 0 |
| Pass rate trên bộ đầu vào này | 100.00% |

## Nguồn và giới hạn

Nguồn: `{"assistant_session": 20}`.

Có SQL do Codex sinh trực tiếp trong phiên xây bài. Không có lần gọi API/local model độc lập cho phần này; model đã thấy ngữ cảnh viết reference. Không biết temperature hay exact model ID. Đây là dữ liệu minh họa pipeline, không phải đánh giá mù hoặc ước lượng năng lực model.

Chưa có task vừa PASS vừa FAIL. Cần chạy nhiều lượt bằng một model độc lập hoặc tăng độ khó để tạo dữ liệu preference có tín hiệu. Không trộn mẫu sai tự viết vào số FAIL của model.

## Theo task

| Task | Độ khó | Lượt | PASS |
|---|---|---:|---:|
| T01 | easy | 1 | 1 |
| T02 | easy | 1 | 1 |
| T03 | medium | 1 | 1 |
| T04 | medium | 1 | 1 |
| T05 | medium | 1 | 1 |
| T06 | medium | 1 | 1 |
| T07 | medium | 1 | 1 |
| T08 | hard | 1 | 1 |
| T09 | medium | 1 | 1 |
| T10 | medium | 1 | 1 |
| T11 | hard | 1 | 1 |
| T12 | medium | 1 | 1 |
| T13 | medium | 1 | 1 |
| T14 | medium | 1 | 1 |
| T15 | hard | 1 | 1 |
| T16 | hard | 1 | 1 |
| T17 | hard | 1 | 1 |
| T18 | hard | 1 | 1 |
| T19 | hard | 1 | 1 |
| T20 | easy | 1 | 1 |
