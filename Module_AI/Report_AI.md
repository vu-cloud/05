# Báo cáo kết quả: Chuyển đổi AI module sang Gemini 3.5 Flash-Lite

**Dự án:** SongNhat – Personalized Follow Up Composer  
**Thời điểm hoàn thành:** 2026-11-22  
**Model chính thức:** `gemini-3.5-flash-lite`

## 1. Tổng quan

### Mục tiêu Tuần 1

- Kết nối Google AI Studio bằng SDK `google-genai`.
- Sử dụng model `gemini-3.5-flash-lite`.
- Hoàn thiện ba prompt template: `meeting_recap`, `quote_follow_up`,
  `service_progress`.
- Giữ output tiếng Việt, ngắn gọn, tự nhiên và xưng hô trung tính.
- Chỉ sử dụng dữ kiện được cung cấp.
- Chạy toàn bộ unit tests và kiểm thử live API.
- Cập nhật README, dependency và cấu hình.

## 2. Lý do đề xuất thay đổi model

- Model ban đầu trong đợt kiểm thử trước: `gemini-2.5-flash`.
- Kiểm thử trước đó: request live không thành công do HTTP 404 trên tài khoản
  kiểm thử; kết quả lúc đó là NOT VERIFIED.
- Khi liệt kê model bằng API Key hiện có, kết quả trả về có
  `models/gemini-3.5-flash-lite`.
- Model này thuộc danh sách model Flash có thể truy cập của API Key và phù hợp
  với tác vụ sinh follow-up ngắn bằng SDK `google-genai`.
- Đây là đề xuất dựa trên khả năng truy cập thực tế và phạm vi đồ án. Báo cáo
  không khẳng định mức chất lượng cao hơn 2.5 Flash vì chưa chạy benchmark.
- Không có dữ liệu Free Tier hoặc hạn mức từ dashboard Google AI Studio trong
  lượt kiểm thử này.

## 3. Thay đổi kiến trúc

- Provider: Google AI Studio.
- SDK: `google-genai`.
- Model: `gemini-3.5-flash-lite`.
- API Key đọc từ `GEMINI_API_KEY`.
- Model đọc từ `GEMINI_MODEL`, mặc định là `gemini-3.5-flash-lite`.
- Request bất đồng bộ qua `client.aio.models.generate_content`.
- Input tối đa giữ ở 6.000 tokens.
- Output tối đa giữ ở 900 tokens.
- Unicode output được chuẩn hóa NFC.
- Không sử dụng provider hoặc SDK của Azure/OpenAI.
- Không có cơ chế tự động chuyển sang provider khác.

## 4. Danh sách file

### File tạo mới

- Không tạo file implementation mới trong lượt chuyển đổi này.
- `ai/tests/test_gemini_pipeline.py`: File pipeline test đã được chuẩn hóa tên
  Gemini ở giai đoạn chuyển đổi trước.

### File chỉnh sửa

- `ai/config.py`: Đổi model mặc định sang `gemini-3.5-flash-lite`.
- `ai/client.py`: Đổi tham chiếu model mặc định sang
  `gemini-3.5-flash-lite`.
- `.env`: Cập nhật `GEMINI_MODEL=gemini-3.5-flash-lite`.
- `.env.example`: Cập nhật model mẫu.
- `ai/tests/test_gemini_client.py`: Cập nhật toàn bộ expectation theo model
  chính thức.
- `ai/README.md`: Cập nhật model, cấu hình và hướng dẫn kiểm thử.
- `requirements.txt`: Giữ dependency `google-genai` và loại dependency OpenAI
  ở giai đoạn chuyển đổi trước.

### File đổi tên

- `ai/tests/test_azure_client.py` → `ai/tests/test_gemini_pipeline.py`.

### File loại bỏ

- Không phát hiện file implementation/provider cũ riêng cần loại bỏ trong AI
  module. Không xóa contract hoặc file của module ngoài AI module.
- Không phát hiện reference Azure/OpenAI còn hoạt động trong source AI hiện tại.

## 5. Kết quả triển khai

### Gemini client

- Khởi tạo `google.genai.Client` bằng `GEMINI_API_KEY`.
- Kiểm tra thiếu API Key bằng `AIConfigurationError`.
- Gọi model bất đồng bộ qua SDK.
- Mapping lỗi timeout, cấu hình, rate limit và lỗi provider.
- Không giữ implementation provider cũ.

### Ba prompt template

- `meeting_recap`: Tóm tắt cuộc họp và nêu bước tiếp theo đã xác nhận.
- `quote_follow_up`: Theo dõi báo giá dựa trên dữ liệu được cung cấp.
- `service_progress`: Cập nhật tình trạng dịch vụ và nêu dữ kiện còn thiếu.
- Các template yêu cầu không tự tạo thông tin và không suy diễn khi thiếu dữ kiện.

### Generator và cấu hình

- `generate_draft()` giữ nguyên contract đầu vào/đầu ra.
- Messages system/user được xây dựng theo template hiện có.
- Token input được kiểm tra trước provider call.
- Output được chuẩn hóa Unicode NFC.

### Dependencies và tài liệu

- `google-genai>=1.0.0` là dependency Gemini chính.
- `ai/README.md` đã được viết bằng tiếng Việt.
- `.env.example` không chứa API Key thật.

## 6. Kết quả kiểm thử

### Unit tests

- Lệnh: `python -m pytest ai/tests/ -q`
- Kết quả thực tế: **64 passed, 0 failed**.
- Unit test đã bao phủ:
  - Khởi tạo Gemini client.
  - Đọc API Key và model.
  - Thiếu API Key.
  - Mock request và giới hạn output.
  - Mapping provider error.
  - Ba template.
  - Unicode NFC.
  - Kiểm tra token limit.

### Live API integration test

- Lệnh: request thật qua `ModelClient().generate(...)`.
- Kết quả: **PASS**.
- API Key được nạp thành công từ `.env`.
- Model `gemini-3.5-flash-lite` có thể truy cập và gọi thành công.
- Response live trả về hợp lệ, với độ dài 11 ký tự.
- Không ghi hoặc log API Key.

### Kết quả từng template

- Unit test 3 template: PASS.
- Test pipeline end-to-end bằng stub: PASS.
- Live API chưa được chạy riêng cho từng template; chỉ chạy connectivity test
  đơn giản. Kết quả sinh output của từng template vẫn được chứng minh bằng unit
  test/mock, không được tuyên bố là live integration template test.

## 7. Đối chiếu DoD Tuần 1

| Yêu cầu | Kết quả | Trạng thái | Bằng chứng |
|---|---|:---:|---|
| Provider Google AI Studio, SDK `google-genai` | Đã cấu hình và gọi SDK | PASS | Live request thành công |
| Model duy nhất `gemini-3.5-flash-lite` | Mặc định code, `.env`, test và docs đã đồng bộ | PASS | Tìm kiếm model/provider cuối cùng |
| API Key đọc an toàn từ `.env` | Dùng `GEMINI_API_KEY` | PASS | Live call thành công, không log key |
| Ba prompt template hoạt động | Meeting, quote và service đều được test | PASS | `ai/tests/` |
| Đầu ra tiếng Việt, xưng hô trung tính | Prompt và test đều có quy tắc tương ứng | PASS | Unit tests |
| Không bịa dữ kiện | Prompt cấm suy diễn và yêu cầu làm rõ | PASS | Prompt templates và test |
| Input 6.000 / output 900 được giữ nguyên | Cấu hình và test token/output | PASS | Unit tests |
| Toàn bộ unit tests pass | 64 tests pass | PASS | Lệnh pytest thực tế |
| Live API integration | Request thật thành công | PASS | `LIVE_API_PASS`, HTTP không lỗi |
| Không còn provider/model cũ trong AI module | Không tìm thấy implementation/provider cũ | PASS | Tìm kiếm lần cuối |
| README tiếng Việt | README hoàn chỉnh | PASS | `ai/README.md` |
| Không triển khai Tuần 2 | Không thêm locked fact, evidence, PII hoặc fallback | PASS | Phạm vi source không thay đổi |

## 8. Vấn đề còn tồn tại

- Chưa chạy live integration riêng cho cả ba template.
- Chưa kiểm tra dashboard Free Tier hoặc hạn mức API thực tế.
- Chưa chạy benchmark chất lượng so với model 2.5 Flash.

## 9. Đề xuất và kiến nghị

- Giữ `gemini-3.5-flash-lite` làm model chính thức cho Tuần 1.
- Giữ SDK `google-genai`.
- Theo dõi quota, latency và lỗi HTTP trên Google AI Studio trong triển khai
  thực tế.
- Khi cần live-test từng template, chạy ba request có dữ kiện kiểm soát và
  rà soát output bằng quy trình nhân sự.

## 10. Kết luận

Tuần 1 đã đạt điều kiện bàn giao theo bằng chứng hiện tại:

- **Unit tests:** 64 passed, 0 failed.
- **Live connectivity:** PASS.
- **Model/provider:** `gemini-3.5-flash-lite` qua Google AI Studio.
- **Tài liệu:** README và Report bằng tiếng Việt.
- Không triển khai các tính năng thuộc Tuần 2.
