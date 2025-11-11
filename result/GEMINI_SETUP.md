# Hướng dẫn cấu hình Gemini AI

## Bước 1: Lấy API Key

1. Truy cập [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Đăng nhập bằng tài khoản Google
3. Tạo API key mới
4. Sao chép API key

## Bước 2: Cấu hình API Key

### Cách 1: Biến môi trường (Khuyến nghị)

```bash
# Windows (PowerShell)
$env:GEMINI_API_KEY="your_api_key_here"

# Windows (Command Prompt)
set GEMINI_API_KEY=your_api_key_here

# Linux/Mac
export GEMINI_API_KEY="your_api_key_here"
```

### Cách 2: Tạo file .env

Tạo file `.env` trong thư mục gốc:

```
GEMINI_API_KEY=your_api_key_here
```

## Bước 3: Kiểm tra kết nối

1. Chạy ứng dụng: `python app.py`
2. Truy cập: `http://localhost:5000/api/test-gemini`
3. Kiểm tra kết quả trả về

## Lưu ý

- Nếu không có API key, hệ thống sẽ sử dụng phương pháp dự báo dự phòng
- API key cần được bảo mật, không chia sẻ công khai
- Có thể có giới hạn về số lượng request miễn phí

