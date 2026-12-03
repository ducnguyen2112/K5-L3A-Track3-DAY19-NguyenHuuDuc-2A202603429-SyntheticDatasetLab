# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng):
- Lớp: `L3A`
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được):[github.com/ducnguyen2112/K5-L3A-Track3-DAY19-NguyenHuuDuc-2A202603429-SyntheticDatasetLab](https://github.com/ducnguyen2112/K5-L3A-Track3-DAY19-NguyenHuuDuc-2A202603429-SyntheticDatasetLab)
- Task nhóm chọn: SalesSQL — sinh SQL từ câu hỏi tiếng Việt trên dữ liệu bán hàng giả, chấm bằng verifier nhiều database.

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên       | MSSV        | Vai        |
| --: | ------------------ | ----------- | ---------- |
|   1 | Nguyễn Hữu Đức | 2A202603429 | all in one |
|   2 |                    |             |            |
|   3 |                    |             |            |

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## NguyenHuuDuc-2A202603429

### Phần việc phụ trách

Phụ trách cả hai phần của bài lab SalesSQL: xây dựng environment và verifier; tổ chức sinh, chấm, lọc dataset và báo cáo kết quả. Bài toán là chuyển câu hỏi tiếng Việt thành truy vấn SQLite để đọc báo cáo trên dữ liệu bán hàng giả lập.

Các phần triển khai gồm:

- **Environment:** `src/environment.py` — tạo database, định nghĩa schema và luật nghiệp vụ, hỗ trợ `reset(seed)` và hành động `step(sql)`.
- **Task và verifier:** `src/tasks.py`, `src/verifier.py` — định nghĩa 20 câu hỏi cùng SQL tham chiếu; thực thi và trả PASS/FAIL kèm lý do.
- **Sinh, chấm, lọc dữ liệu:** `src/lab.py` — nhập SQL đã lưu hoặc gọi Ollama, lưu nguồn sinh và đầu ra, lọc mẫu PASS, loại trùng và tính thống kê.
- **Thử lừa và kiểm thử:** `src/redteam.py`, `tests/test_lab.py` — kiểm tra ca biên, khả năng lách verifier và tính nhất quán của kết quả.
- **Tài liệu:** `README.md`, `docs/USAGE.md`, `docs/DESIGN_AND_DATA.md` — hướng dẫn chạy, mô tả dữ liệu, cách chấm và các giới hạn.

### Đóng góp cụ thể

**1. Xây dựng dữ liệu và môi trường có thể tái tạo.** Dữ liệu bán hàng được tự sinh bằng Python, không lấy dữ liệu khách hàng thật từ bên ngoài. Schema gồm bốn bảng `customers`, `products`, `orders`, `order_items`. Có ba database theo seed 19, 23, 41 và một database ca biên viết tường minh. Các trường hợp kiểm tra gồm khách chưa có đơn, khách trùng tên, khách vãng lai có `customer_id` NULL, đơn hủy, đơn không có dòng hàng và sản phẩm lặp trong cùng đơn. Doanh thu chỉ tính đơn `completed`, bằng tổng `quantity * unit_price`.

**2. Xây dựng task và verifier thực thi được.** Bộ bài có 20 câu hỏi từ đếm, tổng hợp doanh thu đến truy vấn khách chưa mua hàng, đồng hạng, doanh thu cộng dồn và trung vị. Verifier so kết quả thực thi với SQL tham chiếu trên cả bốn database, kiểm số cột, giá trị và số lần lặp của dòng; kiểm thứ tự khi câu hỏi yêu cầu. SQL được chạy qua kết nối chỉ đọc, có kiểm soát quyền truy cập và giới hạn thực thi. Lỗi SQL, thao tác cấm, vượt số dòng hoặc vượt giới hạn bước/thời gian đều bị loại. SQL tham chiếu còn được đối chiếu với đáp án tính tay cho cả 20 task trên database ca biên.

**3. Thử lừa verifier và ghi nhận cách sửa.** Với task tổng doanh thu, một SQL trả hằng số đúng của database seed 19 đã được verifier v1 chấp nhận khi chỉ chấm một snapshot. Khi chấm cùng SQL bằng verifier v2 trên nhiều database, mẫu bị loại vì không khớp các bộ dữ liệu còn lại. Bộ thử lừa còn kiểm tra `NOT IN` gặp NULL, `INNER JOIN` làm mất khách doanh thu 0, `DISTINCT` làm mất dòng trùng, sai thứ tự, lệnh ghi dữ liệu, nhiều statement và truy vấn đệ quy không kết thúc. Kết quả thực tế: loại đúng 22/22 mẫu sai tự viết, nhận đúng 2/2 mẫu đúng đối chứng; hash các database không thay đổi sau khi thử.

**4. Tạo và lọc bộ dữ liệu ban đầu, báo số đúng nguồn.** Đầu vào gồm 20 câu SQL do Codex sinh trực tiếp trong phiên xây bài, mỗi task một mẫu. Sau khi chạy verifier, có 20 PASS, 0 FAIL và giữ 20 mẫu sau loại trùng SQL chính xác theo task. File FAIL của batch hiện rỗng. Có 22 mẫu sai tự viết được lưu riêng với nhãn `manual_adversarial`; không cộng chúng vào số FAIL hay mẫu sinh của model. Hiện chưa có task vừa PASS vừa FAIL và chưa có cặp preference.

**Khai báo sử dụng AI:** Tôi sử dụng Codex để hỗ trợ viết code, SQL minh họa và tài liệu. Các kết quả chấm và kiểm thử nêu trên có log thực thi lưu trong bài. Assistant đã thấy ngữ cảnh xây dựng SQL tham chiếu, vì vậy 20 mẫu SQL này không phải đánh giá mù và không được tính thành 20 lần gọi API độc lập. Exact model ID và temperature không được cung cấp cho bộ đầu vào trong phiên.

### Bằng chứng

| Nội dung                                              | File bằng chứng                                                                                          |
| ------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------- |
| Seed, số dòng và hash database                      | [data/database_manifest.json](data/database_manifest.json)                                                  |
| 20 câu hỏi và prompt công khai                     | [data/tasks.public.jsonl](data/tasks.public.jsonl), [data/prompts.jsonl](data/prompts.jsonl)                 |
| SQL gốc và thông tin nguồn sinh                    | [inputs/session_candidates.jsonl](inputs/session_candidates.jsonl)                                          |
| Toàn bộ mẫu đã chấm và kết quả từng database | [data/runs.jsonl](data/runs.jsonl)                                                                          |
| 20 mẫu được giữ; FAIL thực của batch            | [data/accepted.jsonl](data/accepted.jsonl), [data/rejected.jsonl](data/rejected.jsonl)                       |
| Các mẫu sai tự viết, tách khỏi batch model       | [data/adversarial_rejected.jsonl](data/adversarial_rejected.jsonl)                                          |
| Chi tiết thử lừa và kết quả v1/v2                | [reports/redteam.jsonl](reports/redteam.jsonl), [reports/redteam_summary.json](reports/redteam_summary.json) |
| Thống kê và cấu hình/hash lần chấm              | [reports/summary.json](reports/summary.json), [reports/run_manifest.json](reports/run_manifest.json)         |
| Kết quả 14 kiểm thử đều qua                      | [reports/validation.txt](reports/validation.txt)                                                            |

Các lệnh để người khác chạy lại và tính lại số liệu, thực hiện tại thư mục bài lab:

```powershell
python -m src.lab all
python -m unittest discover -s tests -v
python -m src.lab stats
```

Lệnh `all` tạo lại database và tái chấm SQL đã lưu, không gọi lại model. Kết quả bộ hiện tại là 20 mẫu đầu vào, 20 PASS, 0 FAIL, 20 mẫu giữ lại; bộ thử lừa đếm riêng 22 mẫu sai và 2 mẫu đúng đối chứng.
