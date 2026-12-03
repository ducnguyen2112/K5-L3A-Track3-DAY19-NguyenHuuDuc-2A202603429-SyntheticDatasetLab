# Kịch bản demo khoảng 3 phút

1. **Bài toán và nguồn (30 giây).** Database bán hàng do code tự sinh, không dùng dữ liệu thật. Model nhận schema và câu hỏi tiếng Việt, chỉ trả SQL. Dataset nộp là SQL đã qua verifier; database giả là môi trường kiểm tra.

2. **Mở một mẫu (30 giây).** Xem T04 trong `data/tasks.public.jsonl`: khách chưa có đơn hoàn tất. SQL đúng dùng NOT EXISTS hoặc LEFT JOIN. Mở `data/runs.jsonl` để xem mẫu và kết quả trên 4 database. Giải thích vì sao customer_id NULL của khách vãng lai làm NOT IN dễ sai.

3. **Chạy lại (30 giây).** Chạy `python -m src.lab all`. Nêu số thực: 20 SQL của phiên, 20 PASS, 0 FAIL, 20 mẫu được giữ. Đây không phải 20 lần gọi model độc lập; assistant đã cùng ngữ cảnh viết reference, chưa đánh giá mù.

4. **Thử lừa và sửa (45 giây).** Mở ca `snapshot_constant` trong `reports/redteam.jsonl`. Một SQL trả số cố định đúng với seed 19 đã qua v1; v2 kiểm các seed khác nên loại. Mở thêm `not_in_null` hoặc `distinct_loses_duplicates`. Có 22 ca sai tự viết, 2 đối chứng đúng, đếm riêng và database không đổi.

5. **Chứng minh và giới hạn (45 giây).** Chạy test. Chỉ ra oracle tính tay trong `tests/test_lab.py`, không chỉ so reference với chính nó. Nêu 4 database chưa chứng minh SQL đúng cho mọi dữ liệu; chưa có task cả PASS/FAIL, nên bước tiếp theo là pilot 10 task × 3 lượt bằng model độc lập. Nhánh Ollama có code và mock test nhưng chưa gọi live trong phiên. Không tuyên bố đã train hoặc đã tạo dữ liệu DPO hữu ích.