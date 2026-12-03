# Gợi ý điền TEAM.md — cần thành viên tự xác nhận

Không tự nhận đây là đóng góp cá nhân của bạn. Điền họ tên/MSSV/tên nhóm thật và sửa nội dung theo việc bạn đã đọc, chạy, kiểm tra và giải thích được.

## Task nhóm chọn

SalesSQL: sinh dataset câu hỏi tiếng Việt → SQL đọc báo cáo bán hàng giả; verifier thực thi và so kết quả trên nhiều database.

## Phần việc và bằng chứng kỹ thuật có sẵn

- Environment: `src/environment.py`; 4 bảng SQLite, seed 19/23/41 và fixture ca biên, reset và hành động submit_sql.
- Task/verifier: `src/tasks.py`, `src/verifier.py`; 20 câu hỏi, so bảng kết quả trên 4 database, giữ số lần lặp, chặn thao tác ngoài phạm vi và giới hạn thực thi.
- Sinh/lọc/báo cáo: `src/lab.py`; nhập SQL đã lưu hoặc gọi Ollama, ghi raw output và provenance, lọc PASS, đếm từ log.
- Thử lừa: `src/redteam.py`, `reports/redteam.jsonl`; v1 nhận nhầm hằng số theo snapshot, v2 chặn khi kiểm nhiều database. 22 ca sai bị loại; 2 đối chứng đúng được nhận.
- Dataset hiện tại: 20 SQL trong phiên assistant, 20 PASS, 0 FAIL; không phải đánh giá mù, không có 20 API call độc lập. Chưa có cặp preference. Mẫu sai tự viết được lưu riêng.
- Kiểm thử: `tests/test_lab.py`; đáp án tính tay cho 20 task trên fixture và kiểm hồi quy quyền truy cập, timeout, multiset, thống kê, API adapter bằng mock.

Dòng khai báo AI có thể dùng sau khi kiểm tra nội dung:

> Có sử dụng Codex để hỗ trợ viết code, SQL minh họa và tài liệu. Kết quả verifier được chạy lại và lưu trong reports. [Điền những phần bản thân đã kiểm tra và có thể giải thích.]

Lệnh tái kiểm tra:

```powershell
python -m src.lab all
python -m unittest discover -s tests -v
python -m src.lab stats
```

Phần chưa chạy: chưa gọi Ollama/API độc lập trên máy trong phiên; nhánh API chỉ kiểm bằng mock. Chưa train model; không bắt buộc theo đề.