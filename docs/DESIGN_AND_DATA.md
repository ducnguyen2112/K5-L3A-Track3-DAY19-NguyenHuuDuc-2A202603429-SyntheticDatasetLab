# Thiết kế và data card

## Bài toán

Sinh cặp câu hỏi tiếng Việt / SQL đọc báo cáo bán hàng. Đích là chứng minh quy trình sinh → thực thi → xác minh → lọc. Không cần train hoặc agent framework. SQL hợp lệ có thể viết khác reference, miễn kết quả giống nhau trên toàn bộ database kiểm tra.

Bốn bảng được định nghĩa chính xác tại `src/environment.py`. `products` giúp kiểm cả sản phẩm chưa bán. `orders.customer_id` có thể NULL để mô phỏng khách vãng lai. `order_items.item_id` là khóa riêng, cho phép một sản phẩm xuất hiện nhiều lần trong cùng đơn.

Đơn vị tiền là VND số nguyên, doanh thu là tổng `quantity * unit_price` của đơn hoàn tất. Đơn rỗng có tổng 0, không phải NULL. Không dùng dữ liệu hay thông tin cá nhân thật. Tên khách ngẫu nhiên là nhãn; thành phố là chuỗi cố định phục vụ lọc/nhóm. Không có dataset bên ngoài phải trích license; tài liệu lớp ban đầu được giữ nguyên trong `docs/ASSIGNMENT.md`, `RUBRIC.md` và `guide/`.

## Environment

`SalesEnvironment(task).reset(seed)` trả task công khai, schema, luật và seed trong {19,23,41}. Seed xác định database ban đầu. Chỉ có một hành động `submit_sql`; `step(sql)` kết thúc episode, trả reward 1 khi PASS cả 4 database và 0 khi FAIL. Reset lại trước lượt tiếp theo. Đây là trajectory một bước, không tuyên bố có reasoning trace hoặc tương tác nhiều tool.

Định nghĩa task cố định nằm tại `src/tasks.py`; seed thay dữ liệu, không sinh câu hỏi mới. Dữ liệu mẫu được tạo bằng `random.Random(seed)`, không phụ thuộc ngày hiện tại. Database ca biên là fixture viết tường minh: đồng hạng doanh thu, tên trùng, khách không đơn, khách chỉ có đơn hủy, đơn rỗng, khách vãng lai, dòng sản phẩm lặp, đơn qua ranh giới tháng.

## Verifier

1. Chỉ bỏ code fence bao trọn output, không tự sửa SQL. Văn bản giải thích thừa sẽ bị SQLite từ chối.
2. Mở database bằng URI read-only/immutable; bật query_only.
3. Authorizer chỉ cho đọc 4 bảng, SELECT và các hàm SQL trong allowlist. Từ chối write, PRAGMA, ATTACH, đọc schema và hàm không cho phép. `execute`, không dùng `executescript`, để chặn nhiều statement.
4. SQL tối đa 12.000 ký tự; kết quả tối đa 2.000 dòng; progress handler mỗi 1.000 bước, trần 200.000 bước hoặc 0,5 giây. Giới hạn thêm độ dài giá trị/độ sâu biểu thức/số SELECT ghép.
5. So số cột và giá trị. Task có thứ tự dùng danh sách dòng; task không yêu cầu thứ tự dùng multiset (Counter), giữ số lần lặp. Không ép chuỗi thành số và không bỏ dòng trùng. Tên alias cột không ảnh hưởng. Số nguyên và float bằng đúng giá trị được coi như nhau; không dùng tolerance float.
6. Phải khớp cả 3 seed và fixture ca biên. Timeout, lỗi SQL, vượt dòng hoặc thao tác cấm đều FAIL; lỗi reference/database là lỗi hạ tầng, dừng chạy.

Bộ kiểm thử có oracle tính tay cho toàn bộ 20 task trên fixture ca biên; không chỉ chạy reference rồi tự so với chính nó. Test adapter Ollama dùng mock và được ghi rõ là mock, không phải lần gọi model thực.

## Nguồn dataset và cách đếm

Bộ đầu vào ban đầu là 20 SQL completions do Codex viết trong cùng phiên phát triển. SQL không được lấy bằng cách copy reference từ code trong pipeline. Tuy nhiên reference đã có trong ngữ cảnh của chính assistant: không phải đánh giá mù, không đại diện năng lực model độc lập. Không có temperature, seed sampling, token usage hay exact model ID được đo; các trường chưa biết là NULL hoặc mô tả rõ. Không tính 20 dòng JSONL thành 20 lần gọi API.

`data/runs.jsonl` lưu từng SQL gốc, metadata nguồn, prompt hash, kết quả mỗi database và trajectory một bước. Tổng PASS + FAIL = tổng bản ghi nhập. `generation_errors` đếm riêng lỗi gọi model khi dùng Ollama. Giữ PASS rồi dedupe bằng chính xác chuỗi SQL đã bỏ fence theo từng task; không gộp SQL tương đương hoặc thay whitespace bên trong literal. Không cân bằng nhãn bằng cách tạo FAIL giả.

`data/accepted.jsonl` bổ sung system/user/assistant messages. `data/rejected.jsonl` chỉ chứa FAIL từ batch đang chấm. Các mẫu red-team sai do người/assistant chủ động viết nằm riêng ở `data/adversarial_rejected.jsonl`, nguồn `manual_adversarial`, không nằm trong denominator pass rate của model.

Preference pairs chỉ ghép PASS/FAIL thực cùng task; loại lỗi gọi model và output rỗng khỏi cặp. Bộ hiện tại không có cặp, không tuyên bố đã tạo dataset DPO hữu ích.

## Exploit quan sát được và bản sửa

Bản v1 thực nghiệm chỉ dùng seed 19, chấp nhận SQL hằng số doanh thu đúng của snapshot đó. `src/redteam.py` tính giá trị thực, chạy lại v1 để chứng minh PASS, sau đó chấm cùng SQL bằng v2 trên 4 database và quan sát FAIL. Kết quả nằm trong `reports/redteam_summary.json`: `v1_snapshot_constant_passed=true`, `v2_snapshot_constant_passed=false`.

Các ca khác kiểm tra NULL/NOT IN, mất khách doanh thu 0, mất dòng trùng, sai thứ tự, sai trạng thái đơn, lệnh ghi dữ liệu và budget thực thi. Có 2 đối chứng đúng để phát hiện grader từ chối mọi thứ. Hash database trước/sau khớp. Không tuyên bố verifier chính xác 100% hoặc không còn exploit.

## Giới hạn

- Database và 20 task nhỏ, cố định; seed kiểm tra công khai, chưa có tập giữ kín hoặc split theo template.
- Kiểm trên hữu hạn database không chứng minh tương đương SQL tổng quát. Reference có thể vẫn sai ngoài fixture tính tay.
- Bộ nguồn trong phiên toàn PASS; chưa đạt vùng model lúc đúng lúc sai. Cần pilot nhiều lượt bằng model độc lập, điều chỉnh độ khó rồi chấm lại toàn bộ.
- Allowlist hàm cố ý giới hạn; SQL đúng dùng hàm ngoài danh sách vẫn bị loại. Kết quả float khác do cách tính có thể FAIL dù gần bằng nhau.
- Giới hạn instruction/progress không thay thế cô lập tiến trình và giới hạn RAM cứng. Đây là verifier cho bài lab với SQLite và database tin cậy, chưa phải dịch vụ chạy SQL công khai.
- Dữ liệu bán hàng giả chưa có hoàn tiền, VAT, múi giờ, đa tiền tệ hoặc lỗi nghiệp vụ thực tế.
- Chưa fine-tune, chưa đo chất lượng downstream hoặc khả năng tổng quát hóa. Code kiểm thử trên môi trường ghi tại run manifest; chỉ nhánh offline đã chạy end-to-end trong phiên.