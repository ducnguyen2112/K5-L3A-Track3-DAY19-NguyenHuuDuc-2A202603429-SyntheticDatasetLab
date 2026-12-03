"""Public task specifications and private reference queries.

References are never included in generation prompts. They are inspected and
cross-checked by fixture expectations in tests/test_lab.py.
"""
from .environment import ROOT, RULES, SCHEMA, write_jsonl

TOTALS = """SELECT o.order_id, o.customer_id, o.order_date,
 COALESCE(SUM(i.quantity*i.unit_price),0) AS amount
 FROM orders o LEFT JOIN order_items i ON i.order_id=o.order_id
 WHERE o.status='completed' GROUP BY o.order_id"""
CUSTOMER_REVENUE = """SELECT c.customer_id,
 COALESCE(SUM(CASE WHEN o.status='completed' THEN i.quantity*i.unit_price ELSE 0 END),0) AS revenue
 FROM customers c LEFT JOIN orders o ON o.customer_id=c.customer_id
 LEFT JOIN order_items i ON i.order_id=o.order_id GROUP BY c.customer_id"""


def task(task_id, question, sql, difficulty="medium", ordered=False):
    return {"task_id": task_id, "question": question, "reference_sql": sql,
            "difficulty": difficulty, "ordered": ordered}


TASKS = [
 task("T01", "Đếm khách hàng có city = 'Hà Nội'. Trả một cột customer_count, một dòng.",
      "SELECT COUNT(*) AS customer_count FROM customers WHERE city='Hà Nội'", "easy"),
 task("T02", "Tổng doanh thu tất cả đơn hoàn tất, kể cả khách vãng lai. Nếu không có doanh thu trả 0. Trả một cột revenue, một dòng.",
      "SELECT COALESCE(SUM(i.quantity*i.unit_price),0) FROM orders o JOIN order_items i ON i.order_id=o.order_id WHERE o.status='completed'", "easy"),
 task("T03", "Với MỌI khách đã đăng ký, kể cả chưa mua hàng, trả customer_id, revenue từ đơn hoàn tất (thiếu là 0). Sắp customer_id tăng dần.",
      CUSTOMER_REVENUE + " ORDER BY c.customer_id", ordered=True),
 task("T04", "Liệt kê customer_id của khách đã đăng ký chưa từng có đơn hoàn tất, kể cả khách chưa có đơn nào. Sắp customer_id tăng dần.",
      "SELECT c.customer_id FROM customers c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id=c.customer_id AND o.status='completed') ORDER BY c.customer_id", ordered=True),
 task("T05", "Tính doanh thu đơn hoàn tất theo thành phố của khách đã đăng ký. Chỉ lấy thành phố có ít nhất một dòng hàng trong đơn hoàn tất; trả city, revenue. Sắp revenue giảm dần rồi city tăng dần.",
      "SELECT c.city, SUM(i.quantity*i.unit_price) AS revenue FROM customers c JOIN orders o ON o.customer_id=c.customer_id JOIN order_items i ON i.order_id=o.order_id WHERE o.status='completed' GROUP BY c.city ORDER BY revenue DESC,c.city", ordered=True),
 task("T06", "Tìm TẤT CẢ khách đã đăng ký đồng hạng doanh thu hoàn tất cao nhất; khách không có doanh thu tính 0. Trả customer_id, revenue, sắp customer_id tăng dần.",
      f"WITH r AS ({CUSTOMER_REVENUE}) SELECT customer_id,revenue FROM r WHERE revenue=(SELECT MAX(revenue) FROM r) ORDER BY customer_id", ordered=True),
 task("T07", "Với mỗi tháng có ít nhất một đơn hoàn tất, kể cả đơn rỗng và khách vãng lai, trả month dạng YYYY-MM, revenue (đơn rỗng tính 0). Sắp month tăng dần.",
      f"WITH t AS ({TOTALS}) SELECT substr(order_date,1,7) AS month,SUM(amount) AS revenue FROM t GROUP BY month ORDER BY month", ordered=True),
 task("T08", "Với MỌI khách đã đăng ký, trả customer_id, order_id của đơn mới nhất thuộc bất kỳ trạng thái. Nếu cùng ngày lấy order_id lớn nhất; chưa có đơn trả NULL. Sắp customer_id tăng dần.",
      "SELECT c.customer_id,(SELECT o.order_id FROM orders o WHERE o.customer_id=c.customer_id ORDER BY o.order_date DESC,o.order_id DESC LIMIT 1) FROM customers c ORDER BY c.customer_id", "hard", True),
 task("T09", "Với MỌI sản phẩm, trả product_id, units là tổng số lượng trong đơn hoàn tất, chưa bán tính 0; kể cả khách vãng lai. Sắp product_id tăng dần.",
      "SELECT p.product_id,COALESCE(SUM(CASE WHEN o.status='completed' THEN i.quantity ELSE 0 END),0) FROM products p LEFT JOIN order_items i ON i.product_id=p.product_id LEFT JOIN orders o ON o.order_id=i.order_id GROUP BY p.product_id ORDER BY p.product_id", ordered=True),
 task("T10", "Liệt kê khách đã đăng ký có ít nhất 2 đơn hoàn tất, kể cả đơn rỗng. Trả customer_id, order_count, sắp customer_id tăng dần.",
      "SELECT customer_id,COUNT(*) FROM orders WHERE status='completed' AND customer_id IS NOT NULL GROUP BY customer_id HAVING COUNT(*)>=2 ORDER BY customer_id", ordered=True),
 task("T11", "Tính trung bình tổng tiền MỖI ĐƠN hoàn tất, kể cả khách vãng lai và đơn không có dòng hàng (tổng 0). Trả một cột average_order_value, làm tròn 2 chữ số thập phân; không có đơn trả NULL.",
      f"WITH t AS ({TOTALS}) SELECT ROUND(AVG(amount),2) FROM t", "hard"),
 task("T12", "Tìm đơn hoàn tất có ít nhất 2 sản phẩm KHÁC NHAU. Trả order_id, distinct_products, sắp order_id tăng dần.",
      "SELECT o.order_id,COUNT(DISTINCT i.product_id) FROM orders o JOIN order_items i ON i.order_id=o.order_id WHERE o.status='completed' GROUP BY o.order_id HAVING COUNT(DISTINCT i.product_id)>=2 ORDER BY o.order_id", ordered=True),
 task("T13", "Tìm khách đã đăng ký có ít nhất một đơn và TẤT CẢ đơn đều cancelled. Trả customer_id, sắp tăng dần.",
      "SELECT c.customer_id FROM customers c JOIN orders o ON o.customer_id=c.customer_id GROUP BY c.customer_id HAVING COUNT(*)=SUM(CASE WHEN o.status='cancelled' THEN 1 ELSE 0 END) ORDER BY c.customer_id", ordered=True),
 task("T14", "Doanh thu tháng 11/2026 của MỌI khách đã đăng ký, chỉ đơn hoàn tất với 2026-11-01 <= order_date < 2026-12-01. Trả customer_id, revenue (thiếu là 0), sắp customer_id tăng dần.",
      "SELECT c.customer_id,COALESCE(SUM(CASE WHEN o.status='completed' AND o.order_date>='2026-11-01' AND o.order_date<'2026-12-01' THEN i.quantity*i.unit_price ELSE 0 END),0) FROM customers c LEFT JOIN orders o ON o.customer_id=c.customer_id LEFT JOIN order_items i ON i.order_id=o.order_id GROUP BY c.customer_id ORDER BY c.customer_id", ordered=True),
 task("T15", "Các cặp sản phẩm được mua cùng ít nhất một đơn hoàn tất. Trả product_a, product_b với a < b, order_count là số ĐƠN KHÁC NHAU chứa cả hai. Kể cả khách vãng lai, không đếm lặp dòng hàng. Sắp a rồi b tăng dần.",
      "SELECT a.product_id,b.product_id,COUNT(DISTINCT o.order_id) FROM orders o JOIN order_items a ON a.order_id=o.order_id JOIN order_items b ON b.order_id=o.order_id AND a.product_id<b.product_id WHERE o.status='completed' GROUP BY a.product_id,b.product_id ORDER BY a.product_id,b.product_id", "hard", True),
 task("T16", "Tìm khách đã đăng ký có tổng doanh thu hoàn tất lớn hơn trung bình doanh thu trên TẤT CẢ khách đã đăng ký (bao gồm khách doanh thu 0). Trả customer_id, revenue, sắp customer_id tăng dần.",
      f"WITH r AS ({CUSTOMER_REVENUE}) SELECT customer_id,revenue FROM r WHERE revenue>(SELECT AVG(revenue) FROM r) ORDER BY customer_id", "hard", True),
 task("T17", "Với mỗi ngày có ít nhất một đơn hoàn tất, kể cả đơn rỗng, trả order_date, daily_revenue, cumulative_revenue là doanh thu cộng dồn theo ngày. Kể cả khách vãng lai. Không bổ sung ngày vắng đơn; sắp ngày tăng dần.",
      f"WITH t AS ({TOTALS}), d AS (SELECT order_date,SUM(amount) AS revenue FROM t GROUP BY order_date) SELECT order_date,revenue,SUM(revenue) OVER (ORDER BY order_date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) FROM d ORDER BY order_date", "hard", True),
 task("T18", "Theo từng thành phố của khách đã đăng ký, xếp hạng sản phẩm theo doanh thu hoàn tất giảm dần bằng DENSE_RANK. Chỉ xét sản phẩm có dòng hàng hoàn tất trong thành phố đó. Giữ hạng <= 2 (giữ mọi đồng hạng). Trả city, product_id, revenue, revenue_rank; sắp city tăng, hạng tăng, product_id tăng.",
      "WITH r AS (SELECT c.city,i.product_id,SUM(i.quantity*i.unit_price) AS revenue FROM customers c JOIN orders o ON o.customer_id=c.customer_id JOIN order_items i ON i.order_id=o.order_id WHERE o.status='completed' GROUP BY c.city,i.product_id), ranked AS (SELECT city,product_id,revenue,DENSE_RANK() OVER (PARTITION BY city ORDER BY revenue DESC) AS revenue_rank FROM r) SELECT city,product_id,revenue,revenue_rank FROM ranked WHERE revenue_rank<=2 ORDER BY city,revenue_rank,product_id", "hard", True),
 task("T19", "Trung vị tổng tiền của TẤT CẢ đơn hoàn tất, kể cả đơn rỗng (0), đơn vãng lai. Số đơn chẵn lấy trung bình hai giá trị giữa. Trả một cột median_order_value, không làm tròn; không có đơn trả NULL. Dùng SQLite chuẩn, không có extension percentile.",
      f"WITH t AS ({TOTALS}), ranked AS (SELECT amount,ROW_NUMBER() OVER (ORDER BY amount,order_id) AS rn,COUNT(*) OVER () AS n FROM t) SELECT AVG(amount) FROM ranked WHERE rn IN ((n+1)/2,(n+2)/2)", "hard"),
 task("T20", "Liệt kê TẤT CẢ khách đã đăng ký (kể cả tên trùng), trả name, city. Không DISTINCT và không GROUP BY. Không yêu cầu thứ tự.",
      "SELECT name,city FROM customers", "easy"),
]
BY_ID = {t["task_id"]: t for t in TASKS}


def public_task(t):
    return {key: t[key] for key in ("task_id", "question", "difficulty", "ordered")}


def messages(t):
    return [{"role": "system", "content": RULES + "\n\nSchema:\n" + SCHEMA},
            {"role": "user", "content": t["question"]}]


def export_tasks():
    write_jsonl(ROOT / "data" / "tasks.public.jsonl", [public_task(t) for t in TASKS])
    write_jsonl(ROOT / "data" / "prompts.jsonl", [
        {"task_id": t["task_id"], "messages": messages(t)} for t in TASKS])