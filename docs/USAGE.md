# Cách chạy và nộp

Mở PowerShell tại thư mục bài lab. Dùng Python 3.10 trở lên. Không có thư viện ngoài cần cài.

## Tái tạo toàn bộ kết quả có sẵn

```powershell
python -m src.lab all
python -m unittest discover -s tests -v
```

`all` tạo lại 4 database, xuất 20 task/prompt công khai, chấm đầu vào `inputs/session_candidates.jsonl`, xuất dataset, thống kê và bộ thử lừa. Lệnh không gọi model hoặc cần Internet. Thay đổi timestamp đánh giá là bình thường; SQL đầu vào được giữ nguyên.

Tách từng công đoạn:

```powershell
python -m src.lab build
python -m src.lab evaluate --input inputs/session_candidates.jsonl
python -m src.lab redteam
python -m src.lab stats
```

`stats` đếm lại từ `data/runs.jsonl`, không lấy số có sẵn trong README. `evaluate` cần database đã tạo bởi `build`. Nếu reference hỏng hoặc database thiếu, chương trình báo lỗi hạ tầng thay vì biến thành FAIL của model.

## Sinh nhiều lượt với Ollama

Nhánh này cần bạn đã cài Ollama, tải model và chạy server. Chưa có Ollama trên máy lúc xây bài; các lệnh bên dưới là cách chạy tiếp, không phải bằng chứng đã chạy live.

Tên model phải khớp model bạn đã tải (`ollama list`). Thay `TEN_MODEL_DA_CO` bằng tên đó:

```powershell
python -m src.lab build
python -m src.lab generate --model TEN_MODEL_DA_CO --limit 10 --attempts 3 --temperature 0.8 --output inputs/ollama-pilot.jsonl
python -m src.lab evaluate --input inputs/ollama-pilot.jsonl
python -m src.lab stats
```

Mỗi lượt có prompt riêng, không gửi reference SQL hoặc đáp án; seed sinh = 1900 + chỉ số task × số lượt + chỉ số lượt. Mỗi response được lưu ngay, kèm request, response gốc, thời điểm và model. Lỗi kết nối được ghi `generation_error`, không tạo SQL giả để thay thế. Không ghi đè file sinh đã có: dùng tên file mới cho batch tiếp theo.

Xem `reports/summary.json`: nếu tất cả PASS, tăng độ khó hoặc đổi model; nếu tất cả FAIL, kiểm reference và nguyên nhân FAIL trước. Khi pilot có độ khó phù hợp, bỏ `--limit 10` để chạy đủ 20 task. Thay `--base-url` nếu Ollama ở địa chỉ khác; mặc định `http://localhost:11434`. Nếu model sinh chậm, tăng `--timeout` (mặc định 180 giây/lượt).

`evaluate` thay thế dataset/báo cáo hiện tại bằng batch được chọn. Đầu vào gốc trong `inputs/` vẫn còn. Chạy lại `all` mặc định để khôi phục báo cáo bộ phiên ban đầu. Không cộng lẫn các batch hoặc bộ red-team vào số model.

API tham chiếu: [Ollama Chat API](https://docs.ollama.com/api/chat), [tài liệu chính thức trên GitHub](https://github.com/ollama/ollama/blob/main/docs/api.md). Bản tích hợp sử dụng `POST /api/chat`, `stream: false`, `options.temperature`, `options.seed`; không dùng SDK ngoài.

## Nhập SQL từ model khác

Bạn có thể dùng các prompt trong `data/prompts.jsonl`, lưu kết quả thành JSONL (mỗi dòng là một object):

```json
{"candidate_id":"batch1-T01-1","task_id":"T01","attempt":1,"source_kind":"external_model","model":"TEN_MODEL_THUC_TE","raw_output":"SELECT COUNT(*) FROM customers WHERE city='Hà Nội'","temperature":0.8}
```

Lưu thêm response/request ID hoặc log gốc nếu có. Các trường model/cấu hình phải phản ánh lần chạy thực tế. Không gắn `external_model` cho câu sai tự viết. ID phải duy nhất và task phải thuộc T01–T20.

```powershell
python -m src.lab evaluate --input inputs/my-model.jsonl
```

## Mở dữ liệu và kiểm bằng chứng

- `data/database_manifest.json`: seed, số dòng từng bảng, hash database.
- `data/tasks.public.jsonl`: câu hỏi, độ khó và yêu cầu thứ tự.
- `data/prompts.jsonl`: system/user prompt, không có reference.
- `inputs/session_candidates.jsonl`: 20 SQL do AI trong phiên xây bài viết, không phải API benchmark.
- `data/runs.jsonl`: đầu vào, một bước trajectory, PASS/FAIL, lý do trên từng database.
- `data/accepted.jsonl`: mẫu PASS, có `messages` dùng được làm đầu vào SFT sau khi đánh giá thêm.
- `data/rejected.jsonl`: mẫu FAIL thực từ batch; bộ phiên hiện tại không có FAIL nên file rỗng.
- `data/adversarial_rejected.jsonl`: 22 mẫu sai tự viết, nguồn `manual_adversarial`, phục vụ minh họa lỗi verifier.
- `data/preference_pairs.jsonl`: chỉ ghép cùng task từ batch model khi có cả PASS/FAIL; hiện rỗng.
- `reports/summary.json`, `reports/RESULTS.md`: thống kê sinh tự động.
- `reports/run_manifest.json`: hash đầu vào, reference/spec, verifier, environment và database.
- `reports/redteam.jsonl`: cả ca sai và đối chứng đúng; không trộn vào model dataset.

JSONL là UTF-8, có thể mở bằng VS Code. Khi viết tiếng Việt qua PowerShell, ưu tiên lưu file UTF-8; pipeline console cũ có thể biến dấu thành `?`.

## Thông tin nộp

Điền tên nhóm, họ tên, MSSV và đóng góp thực tế trong `TEAM.md`. Phần đóng góp cá nhân phải do thành viên xác nhận; `docs/TEAM_DRAFT.md` là gợi ý kỹ thuật, không tự nhận thay bạn. Không cần train model hoặc dựng giao diện web.

Giữ cả code, inputs, data và reports khi nộp để người chấm tái tính được số. Không nộp `.git`, `.env`, API key hay cache Python. Đề gốc ghi khung nộp 12:45–13:00; kiểm tra lịch giảng viên nếu nộp ngoài buổi.