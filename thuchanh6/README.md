# Bài 6 – Kết nối và kiểm thử quy trình bán hàng

Tải toàn bộ repo FlaskAPI vì bài 6 dùng lại mã bài 2–5. Mở PowerShell tại thư mục FlaskAPI và cài thư viện lần đầu bằng các lệnh sau.

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r thuchanh6/requirements.txt
```

Dừng các dịch vụ chạy riêng trên cổng 5000–5004 trước khi chạy.

```powershell
.\venv\Scripts\python.exe .\thuchanh6\run.py
```

Mở http://127.0.0.1:5004 và đăng nhập bằng admin / 123456. Dùng Ctrl+C để dừng.
Bài 6 chạy lại mã các bài 2–5 với SQLite riêng trong thuchanh6/data.
Bốn sản phẩm mẫu được thêm khi bảng sản phẩm trống.

## Kiểm thử trên trình duyệt với kho ban đầu

1. Chọn 2 sổ tay và 3 bút gel. Tổng tiền là 126.000 ₫.
2. Nhập tên và email, bấm Đặt hàng. Kho còn 18 sổ và 47 bút. Đơn chờ xử lý chưa có doanh thu.
3. Giả định đã nhận tiền và giao hàng, bấm Xác nhận hoàn tất. Giá vốn là 81.000 ₫ và lợi nhuận là 45.000 ₫.
4. Trong Báo cáo, bấm mã đơn hoặc tên sản phẩm để xem chi tiết. Tạo lại báo cáo không tăng số lượng bán.

## Các lời gọi HTTP

- 5000 POST / cấp token. Client gửi Authorization Bearer cho các API tiếp theo.
- 5001 GET /products lấy giá và tồn kho. Client kiểm tra số lượng trước khi ghi.
- 5002 POST /orders nhận customer_name, customer_email và items chứa dòng đầu tiên theo yêu cầu bài 4. POST /order_items thêm từng dòng còn lại với order_id, product_id, quantity, unit_price. Dịch vụ tự tra giá bán.
- 5001 PUT /products/{id} ghi số lượng còn lại.
- 5002 PUT /orders/{id} chuyển status sang completed.
- 5003 POST /reports/orders nhận order_id. POST /reports/products nhận product_id cho từng sản phẩm. Bài 5 tự tính total_sold, revenue, cost và profit từ dòng đơn và giá vốn hiện tại.
- 5003 GET /reports/orders và GET /reports/products lấy danh sách. Thêm /{id} để tra theo mã đơn hoặc mã sản phẩm.

## Kiểm thử tự động

Dừng run.py rồi chạy lệnh sau với dữ liệu tạm độc lập.

```powershell
.\venv\Scripts\python.exe .\thuchanh6\test_flow.py
```

Kết quả mong đợi là PASS. Chỉ dùng cho thực hành cục bộ. Khóa xử lý đơn chỉ áp dụng trong một tiến trình client. Nếu mất kết nối giữa lúc ghi, cần đối chiếu đơn và tồn kho trước khi đặt lại.
