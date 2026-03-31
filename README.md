# Hạ Tầng TCTT Manager 2026

Ứng dụng web quản lý hạ tầng IT chuyên nghiệp bằng Python + Flask. Giao diện Bootstrap 5 hiện đại, hỗ trợ Dark Mode. Database sử dụng Google Sheets.

## Yêu cầu hệ thống
- Python 3.8+
- Tài khoản Google Cloud (để tạo Service Account truy cập Google Sheets)
- Nmap (nếu muốn dùng tính năng Quét mạng)

## Cấu trúc thư mục
```
IT_Inventory_Manager/
│
├── app.py                 # File chính của ứng dụng Flask
├── requirements.txt       # Danh sách các thư viện Python cần thiết
├── start.bat              # Script khởi động tự động cho Windows
├── users.json             # File lưu trữ tài khoản (passwords đã được hash)
├── credentials.json       # (BẠN CẦN TỰ THÊM) File JSON Service Account của Google
│
├── static/
│   ├── css/
│   │   └── style.css      # CSS tùy chỉnh và Dark Mode
│   └── js/
│       └── main.js        # JavaScript xử lý giao diện, Dark Mode, Select2
│
└── templates/             # Các file giao diện HTML (Jinja2)
    ├── base.html          # Layout chính
    ├── login.html         # Trang đăng nhập
    ├── dashboard.html     # Trang tổng quan
    ├── module.html        # Trang hiển thị danh sách thiết bị/cáp quang
    ├── trace.html         # Trang Trace tuyến cáp quang + Sơ đồ
    └── nmap.html          # Trang quét mạng
```

## Hướng dẫn cài đặt và thiết lập Google Sheets

### 1. Chuẩn bị file Excel / Google Sheets
1. Tạo một file Google Sheets có tên **"Hạ Tầng TCTT - 2026"**.
2. Tạo các Sheet sau và điền các cột tương ứng trên dòng đầu tiên (Header):
   - **CQ**: ID, ĐIỂM, PORT, TÊN THIẾT BỊ, VỊ TRÍ TỦ, ĐIỂM ĐẾN, TÊN ODF, TÌNH TRẠNG, GHI CHÚ, Converter
   - **AP**: TÊN THIẾT BỊ, IP, LOẠI THIẾT BỊ, TÌNH TRẠNG
   - **Camera**: TÊN THIẾT BỊ, IP, VỊ TRÍ, HÃNG, SERIAL, TÌNH TRẠNG
   - **Handheld**: TÊN THIẾT BỊ, IP, Mã TOPX, SERIAL, LOẠI THIẾT BỊ, TÌNH TRẠNG
   - **PTP**: TÊN THIẾT BỊ, IP, VỊ TRÍ, HÃNG, SERIAL, TÌNH TRẠNG
   - **Wifi**: TÊN THIẾT BỊ, IP, LOẠI THIẾT BỊ, TÌNH TRẠNG
   - **Thông tin tài khoản Admin**: (có thể bỏ qua nếu dùng `users.json`)

### 2. Thiết lập Google API và Service Account
1. Truy cập [Google Cloud Console](https://console.cloud.google.com/).
2. Tạo một Project mới.
3. Kích hoạt **Google Sheets API** và **Google Drive API** cho Project đó.
4. Truy cập **IAM & Admin** > **Service Accounts**. Tạo một Service Account mới.
5. Tạo Key cho Service Account đó (định dạng **JSON**), tải file này về.
6. Đổi tên file tải về thành `credentials.json` và đặt nó vào thư mục gốc của dự án (`IT_Inventory_Manager/credentials.json`).
7. **QUAN TRỌNG:** Mở file Google Sheets đã tạo ("Hạ Tầng TCTT - 2026"), nhấn nút **Chia sẻ** (Share) và chia sẻ quyền **Editor** (Người chỉnh sửa) cho địa chỉ email của Service Account (có dạng `xxx@yyy.iam.gserviceaccount.com` tìm thấy trong file JSON).

### 3. Cài đặt môi trường mạng (Để quét Nmap)
- Tải [Nmap tại đây](https://nmap.org/download.html) và cài đặt.
- Đảm bảo trong quá trình cài đặt, bạn tick chọn thêm Nmap vào biến môi trường PATH của Windows.

## Hướng dẫn khởi chạy

### Trên Windows
Chỉ cần click đúp vào file `start.bat`. Hệ thống sẽ tự động tự tạo môi trường ảo (virtual environment), cài đặt các thư viện (nếu chưa có) và khởi động server.
Sau khi lên server, mở trình duyệt truy cập: `http://localhost:5000`

### Chạy thủ công (Bất kỳ HĐH nào)
1. Cài đặt thư viện: `pip install -r requirements.txt`
2. Chạy app: `python app.py`

## Tài khoản đăng nhập mặc định
(Dữ liệu đọc từ file `users.json`)

- **Admin** (Toàn quyền):
  - User: `admin`
  - Pass: `admin`

- **User** (Chỉ xem):
  - User: `user`
  - Pass: `user`

## Tính năng Trace Tuyến Quang
- Click vào TÊN THIẾT BỊ ở bất kỳ bảng thiết bị nào, hệ thống sẽ mở ra sơ đồ vẽ các node liên kết các port và ODF theo thông tin tại sheet **CQ**.
- Yêu cầu cấu trúc dữ liệu trên Sheet CQ phải tuân thủ việc khai báo thiết bị nguồn và điểm kết nối (ĐIỂM ĐẾN) chuẩn xác để thuật toán Graph có thể tìm đường đi liên tục.

## Backup và Audit Log
- Hệ thống hỗ trợ in log ra console CLI. Log thông tin về các hoạt động sửa/xóa/truy cập đều được ghi lại.
- Dữ liệu hoàn toàn lưu trên Google Sheets nên tận dụng được lịch sử chỉnh sửa (Version History) của Google Sheets.
