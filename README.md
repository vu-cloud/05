# AI-05-Personalized-Follow-Up-Composer-HKDN2026
Hệ thống AI-05: Trợ lý soạn thảo thông điệp chăm sóc khách hàng cá nhân hóa cho công ty Song Nhật - Kiến trúc bảo mật, giới hạn AI, phân quyền 3 Actors và nạp CSV định kỳ.

## API Gói Nháp

Yêu cầu Python 3.11+, PostgreSQL và khóa công khai RS256 của bên phát JWT. Đặt
`DATABASE_URL` trỏ tới PostgreSQL và `JWT_PUBLIC_KEY` chứa khóa PEM trước khi chạy app.

```powershell
python -m pip install -r requirements.txt
$env:JWT_PUBLIC_KEY = Get-Content -Raw -LiteralPath 'path/to/public.pem'
psql $env:DATABASE_URL -v ON_ERROR_STOP=1 -f migrations/001_create_drafts.sql
python -m uvicorn main:app
```

Các route dùng Bearer JWT với `tenant_id`, `user_id`, `role` và `exp`.
`user_id` có thể là chuỗi hoặc số nguyên. `exp` là Unix timestamp tính bằng giây.
OpenAPI nằm tại `/docs`. `POST /drafts` nhận `use_case` và có thể nhận
`customer_content`, `internal_evidence`. Gửi `version` từ phản hồi gần nhất
trong body khi PATCH, hoặc qua query string khi DELETE. Nếu dữ liệu đã
đổi, API trả `409`. Trang danh sách nhận `limit` và `offset`.

| Thao tác | Quyền |
|---|---|
| Đọc danh sách hoặc chi tiết | Composer, Reviewer, Administrator |
| Tạo, sửa hoặc xóa mềm gói đang chuẩn bị | Composer |
| Sửa gói đang duyệt | Reviewer |
| Đưa vào `needs_information` từ `draft` hoặc gửi gói có nội dung vào `under_review` | Composer |
| Trả về `needs_information` hoặc chuyển sang `approved` từ `under_review` | Reviewer |
| Lấy nội dung qua `GET /drafts/{id}/export` và xác nhận xuất bằng trạng thái `exported` | Composer, Reviewer |
| Chuyển từ `exported` sang `superseded` khi có bản thay thế đã duyệt cùng tenant | Reviewer |

Gửi `status` tới `PATCH /drafts/{id}/status`, kèm `reason` nếu yêu cầu bổ
sung thông tin hoặc `replacement_id` nếu đánh dấu thay thế. Endpoint xuất
trả về trường `customer_content`.

### Kiểm thử tích hợp

Đặt `DRAFTS_TEST_DATABASE_URL` tới cơ sở dữ liệu kiểm thử PostgreSQL. Tài
khoản kiểm thử cần được tạo schema. Bộ kiểm thử tự áp dụng migration
trong schema riêng.

```powershell
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```
