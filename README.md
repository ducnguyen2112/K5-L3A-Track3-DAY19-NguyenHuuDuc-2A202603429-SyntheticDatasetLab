# LAB 19 · SalesSQL Synthetic Dataset

Tạo dữ liệu text-to-SQL tiếng Việt: câu hỏi → SQL do model sinh → chạy trên SQLite → verifier → dataset đã lọc. Database bán hàng hoàn toàn giả lập, không lấy dữ liệu khách hàng thật. Đề gốc được giữ tại [docs/ASSIGNMENT.md](docs/ASSIGNMENT.md); cách chấm tại [RUBRIC.md](RUBRIC.md).

**Chạy lại** bằng Python 3.10+; chỉ dùng thư viện chuẩn, không cần pip, GPU, API key hay kết nối mạng để tái chấm:

```powershell
python -m src.lab all
python -m unittest discover -s tests -v
python -m src.lab stats
```

**Environment và verifier.** Có 20 task, 4 bảng (`customers`, `products`, `orders`, `order_items`); `reset(seed)` chọn dữ liệu, `step(sql)` là một hành động kết thúc. Mỗi SQL phải khớp reference trên 3 database seed 19/23/41 và 1 database ca biên. So số cột và giá trị, giữ số lần lặp dòng; xét thứ tự khi đề yêu cầu. Kết nối read-only, authorizer chặn sửa dữ liệu/đọc bảng hệ thống/hàm ngoài danh sách; có giới hạn bước, thời gian, dòng trả về. Reference được đối chiếu với đáp án tính tay cho cả 20 task trên database ca biên.

**Nguồn sinh và số liệu thực tế.** Bộ ban đầu gồm 20 câu SQL do Codex viết trong phiên xây bài (1 mẫu/task), đã lưu nguyên nội dung tại `inputs/session_candidates.jsonl`. Model cùng ngữ cảnh đã thấy phần viết reference; không có đánh giá mù, không gọi model local/API độc lập, không biết exact model ID hay temperature. Các con số dưới đây là kết quả chạy verifier thật trên bộ đầu vào đã lưu, không phải 20 lần gọi API hay ước lượng năng lực model.

| Chỉ số | Kết quả |
|---|---:|
| Task / mẫu SQL đã nhập | 20 / 20 |
| PASS / FAIL của mẫu trong phiên | 20 / 0 |
| Giữ sau dedupe SQL chính xác theo task | 20 |
| Task có cả PASS và FAIL / cặp preference | 0 / 0 |
| Mẫu sai tự viết bị loại, đếm riêng | 22 / 22 |
| Mẫu đúng đối chứng được nhận, đếm riêng | 2 / 2 |

**Thử lừa.** Verifier v1 chỉ chấm một snapshot đã nhận nhầm `SELECT <doanh_thu_seed_19>`. Bản v2 kiểm cả 4 database đã chặn. Bộ ca còn có NULL làm sai `NOT IN`, mất khách doanh thu 0, `DISTINCT` làm mất dòng trùng, đảo thứ tự, DELETE/CTE, nhiều statement, extension và vòng lặp vô hạn. Hash database trước/sau không đổi. Chi tiết từng ca và lý do ở `reports/redteam.jsonl`.

**Ba thứ nộp:** code trong `src/`; dataset `data/accepted.jsonl`, toàn bộ lượt `data/runs.jsonl`, FAIL thực `data/rejected.jsonl` (hiện rỗng), cùng mẫu sai tự viết có nhãn riêng `data/adversarial_rejected.jsonl`; README này. Số liệu sinh lại từ log tại [reports/RESULTS.md](reports/RESULTS.md), cấu hình/hash tại `reports/run_manifest.json`.

**Giới hạn và bước tiếp theo.** 20 task cố định, database nhỏ, chưa có train/test split, chưa có model độc lập sinh cả đáp án đúng lẫn sai. Chưa train model. Kiểm 4 database không chứng minh SQL tương đương trên mọi dữ liệu; allowlist hàm có thể loại một số SQL hợp lệ. Cần chạy nhiều lượt bằng model độc lập/điều chỉnh độ khó trước khi dùng cho DPO hoặc kết luận về năng lực. Không trộn mẫu sai tự viết vào FAIL của model.

**Chạy model thật qua Ollama:** xem [docs/USAGE.md](docs/USAGE.md). Bộ có sẵn chỉ tái chấm offline; nhánh Ollama đã kiểm thử bằng mock, chưa chạy live trên máy này. Có dùng Codex để viết code, SQL và tài liệu; người nộp cần đọc hiểu verifier và điền thông tin/đóng góp thực tế tại [TEAM.md](TEAM.md).