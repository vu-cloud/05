# Module AI soạn thảo SongNhat

Module AI tạo bản nháp follow-up tiếng Việt cho dự án
**SongNhat – Personalized Follow Up Composer**. Module hỗ trợ ba template:
`meeting_recap`, `quote_follow_up` và `service_progress`.

## Công nghệ

- Provider: Google AI Studio
- SDK: `google-genai`
- Model: `gemini-3.5-flash-lite`
- Ngôn ngữ đầu ra: Tiếng Việt
- Cấu trúc dữ liệu: Pydantic
- Kiểm thử: pytest

## Cấu trúc thư mục

- `ai/client.py`: Khởi tạo và gọi Gemini client.
- `ai/config.py`: Đọc cấu hình model và giới hạn sinh nội dung từ `.env`.
- `ai/generator.py`: Chọn template, kiểm tra đầu vào và chuẩn hóa Unicode.
- `ai/prompt_templates.py`: Định nghĩa ba prompt template.
- `ai/schemas.py`: Contract đầu vào `DraftContext`.
- `ai/exceptions.py`: Các lỗi nghiệp vụ của module AI.
- `ai/tests/`: Unit test logic và mock API.
- `ai/demo_drafts.py`: Chạy demo bằng stub, không gọi API thật.

## Cài đặt dependencies

Tại thư mục gốc repository:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux:         source .venv/bin/activate
pip install -r requirements.txt
```

Sao chép `.env.example` thành `.env`, sau đó cấu hình tên biến:

```env
GEMINI_API_KEY=<Google AI Studio API key>
GEMINI_MODEL=gemini-3.5-flash-lite
MAX_INPUT_TOKENS=6000
MAX_OUTPUT_TOKENS=900
AI_TIMEOUT_SECONDS=20.0
```

Không commit `.env` hoặc ghi API key vào source code.

## Chạy module

```python
import asyncio

from ai.generator import generate_draft
from ai.schemas import DraftContext

context = DraftContext(
    purpose="meeting_follow_up",
    event_summary="Hai bên đã trao đổi về giải pháp quản lý kho.",
)

draft = asyncio.run(generate_draft("meeting_recap", context))
print(draft)
```

`generate_draft` là hàm bất đồng bộ và trả về bản nháp để nhân viên rà soát;
module không gửi nội dung tự động. `python ai/demo_drafts.py` chạy demo stub,
không phải integration test với Gemini.

## Chạy unit tests

```bash
python -m pytest ai/tests/ -v
```

Các unit test dùng stub/mock và không yêu cầu gọi API thật.

## Kiểm tra kết nối Gemini

Có thể chạy một script kiểm thử thật sau khi đã cấu hình `.env`:

```bash
python -c "import asyncio; from ai.client import ModelClient; print(asyncio.run(ModelClient().generate([{'role':'user','content':'Trả lời ngắn bằng tiếng Việt.'}])))"
```

Chỉ ghi nhận live integration PASS khi request thực tế được chấp nhận và trả
nội dung từ Gemini. Không đưa API key vào lệnh, log hoặc tài liệu.

## Ba template

- `meeting_recap`: Tóm tắt cuộc họp và ghi nhận bước tiếp theo đã xác nhận.
- `quote_follow_up`: Theo dõi báo giá đã được phê duyệt.
- `service_progress`: Cập nhật tiến độ yêu cầu dịch vụ.

Các template chỉ sử dụng dữ kiện trong context, xưng hô trung tính và yêu cầu
làm rõ thay vì tự đoán khi thiếu thông tin.

## Giới hạn Tuần 1

- Tối đa 6.000 input tokens và 900 output tokens cho mỗi request.
- Bản nháp được chuẩn hóa Unicode NFC.
- Cấu hình token input hiện sử dụng tiktoken nếu có, với encoding dự phòng cho
  model Gemini; kết quả không thay thế bộ đếm token phía Gemini.
- Tuần 1 chưa triển khai locked fact tokenizer, evidence mapping, PII masking,
  cơ chế fallback provider, hay tối ưu thuộc giai đoạn sau.
