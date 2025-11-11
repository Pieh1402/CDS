# Hệ thống Tính toán Phòng học Trường Đại học

Ứng dụng web hỗ trợ tính toán nhu cầu phòng học năm hiện tại và dự báo nhiều năm tới (mặc định 3 năm) dựa trên dữ liệu lịch sử và thuật toán dự báo (Gemini AI + phương pháp dự phòng). README này đã được cập nhật để phản ánh đúng cấu trúc thư mục thực tế (`result/app`) và các API hiện đang triển khai.

## 🎯 Tính năng chính

- **Tính toán năm hiện tại** (`POST /calc-current`): Tính số phòng cần thiết từ số SV ra trường + tân sinh (toàn trường hoặc theo khoa)
- **Dự báo nhiều năm** (`POST /forecast-3y`): Sinh dự báo theo các kịch bản (base / low / high / all) bằng AI hoặc fallback thống kê
- **Quản lý dữ liệu lịch sử**: Thêm / sửa / xóa / bulk import / import Excel / truy vấn phân trang
- **Cấu hình động** (`/admin/config`): Điều chỉnh tham số (utilization, số ca học/ngày, tỷ lệ lớp lớn, thực hành CNTT…)
- **Phân tích ca học** (`GET /api/classroom-shift-summary`): Tổng hợp phân bổ phòng theo ca 1 / ca 2
- **Kiểm tra kết nối Gemini** (`GET /api/test-gemini`)
- **Seed dữ liệu mẫu** (`POST /api/seed-data`)
- **Xuất CSV kết quả** (`GET /download.csv?scenario=...`)
- **Giao diện web**: Trang chính, trang cấu hình, trang dữ liệu lịch sử

## 🏗️ Kiến trúc hệ thống

Thư mục mã nguồn web nằm trong `result/app` (đường dẫn tương đối so với root repo).

```
result/
└── app/
  ├── app.py                 # Flask application chính + khai báo routes
  ├── services/
  │   ├── calculator.py      # Logic tính toán năm hiện tại (quy tắc phòng)
  │   ├── forecaster.py      # Sinh dự báo (AI + fallback)
  │   ├── gemini_ai.py       # Tích hợp Gemini (nếu dùng key bên ngoài)
  │   └── repository.py      # Tương tác SQLite, config, seed, CRUD lịch sử
  ├── models/
  │   └── schemas.py         # Pydantic schema: CurrentYearInput*, ForecastInput, Historical*
  ├── static/                # JS/CSS frontend (Chart, fetch API)
  ├── templates/             # Jinja2 HTML: index, admin_config, historical_data, test_simple
  ├── migrations/
  │   └── init.sql           # Schema gốc (fallback nếu thiếu sẽ tự tạo trong code)
  └── data/
    └── seed.csv           # (Tùy chọn) dữ liệu mẫu nếu tồn tại
university.db                   # SQLite DB tạo ở root khi chạy
```

Nếu `migrations/init.sql` không tìm thấy, hệ thống sẽ tạo schema fallback (xem `repository.py`).

## 🚀 Cài đặt & Chạy Nhanh (Windows PowerShell)

### Yêu cầu hệ thống

- Python 3.11 trở lên
- Pip package manager

### Bước 1: Lấy mã nguồn

Clone repository hoặc copy thư mục vào máy:

```powershell
# Ví dụ nếu đã có folder CDS
cd d:\VsCode\Python\CDS
```

### Bước 2: Tạo virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Thoát môi trường:

```powershell
deactivate
```

### Bước 3: Cài đặt dependencies

```powershell
pip install -r result/requirements.txt
```

### Bước 4: (Khuyến nghị) Thiết lập Gemini AI

Để sử dụng dự báo AI thông minh, cần cấu hình API key:

1. Lấy API key từ [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Cấu hình biến môi trường:

```powershell
$env:GEMINI_API_KEY="your_api_key_here"
```

Hiện tại trong `app.py` có giá trị key hard-coded (cần thay thế bằng biến môi trường trong triển khai thực tế). Bạn có thể sửa `app.py` để lấy từ `os.getenv("GEMINI_API_KEY")`.

**Lưu ý**: Nếu không cấu hình API key, hệ thống sẽ sử dụng phương pháp dự báo dự phòng.

### Bước 5: Khởi tạo database

Chạy ứng dụng lần đầu sẽ tự tạo `university.db`. Nếu muốn ép tạo thủ công:

```powershell
python -c "import sqlite3; f=open('result/app/migrations/init.sql','r',encoding='utf-8'); import pathlib; conn=sqlite3.connect('university.db'); conn.executescript(f.read()); conn.close(); print('Schema loaded')"
```

### Bước 6: (Tuỳ chọn) Nạp dữ liệu mẫu

```powershell
python -c "from result.app.services.repository import DatabaseRepository; r=DatabaseRepository(); r.seed_data_from_csv('result/app/data/seed.csv'); print('✅ Seed OK')"
```

### Bước 7: Chạy ứng dụng

Development (Flask CLI):

```powershell
$env:FLASK_APP="result/app/app.py"
python -m flask run --debug
```

Hoặc chạy trực tiếp:

```powershell
python result/app/app.py
```

Truy cập: http://localhost:5000

## 📊 Ghi chú về dữ liệu mẫu

Nếu `seed.csv` tồn tại nó sẽ được dùng để tạo dữ liệu lịch sử ban đầu. Cấu trúc tối thiểu cần các cột: `nam_hoc,khoa,ten_khoa,tong_sv` và (tùy chọn) `lop_lon,lop_nho,si_so_tb_to,si_so_tb_nho,sv_tan_sinh,sv_ra_truong,is_language,is_cntt`.

## 🎛️ Cấu hình hệ thống (Bảng `config`)

Truy cập `/admin/config` để điều chỉnh các tham số:

### Tham số phòng học
- `max_si_so_phong_to`: 60 (sĩ số tối đa phòng lớn)
- `max_si_so_phong_nho`: 35 (sĩ số tối đa phòng nhỏ)  
- `max_si_so_language`: 35 (sĩ số tối đa khoa ngôn ngữ)

### Tham số tính toán
- `utilization`: 0.7 (hệ số sử dụng phòng)
- `so_ca_hoc_trong_ngay`: 2 (số ca học trong 1 ngày - mặc định 2 ca/ngày)
- `p_lop_lon_mac_dinh`: 0.6 (tỷ lệ lớp lớn mặc định)
- `pct_thuc_hanh_cntt`: 0.5 (tỷ lệ thực hành CNTT cần phòng máy)
- `default_dropout_rate`: 0.0 (tỷ lệ rời bỏ mặc định)

## 🔧 API Documentation (Hiện có)

### 1. Tính toán năm hiện tại

**POST** `/calc-current`

#### Input tổng trường:
```json
{
  "nam_hoc": "2025-2026",
  "sv_ra_truong": 2200,
  "sv_tan_sinh": 2500
}
```

#### Input theo khoa:
```json
{
  "nam_hoc": "2025-2026",
  "by_khoa": [
    {"khoa": "CNTT", "sv_ra_truong": 500, "sv_tan_sinh": 650},
    {"khoa": "NN", "sv_ra_truong": 400, "sv_tan_sinh": 550}
  ]
}
```

#### Response (ví dụ, rút gọn):
```json
{
  "nam_hoc": "2025-2026",
  "sv_tong": 10300,
  "phong_may": 22,
  "phong_thuong": 273,
  "tong_phong": 295,
  "by_khoa": [
    {
      "khoa": "CNTT",
      "ten_khoa": "Công nghệ thông tin",
      "sv": 1550,
      "phong_may": 12,
      "phong_thuong": 40,
      "tong_phong": 52
    }
  ],
  "params": {
    "utilization": 0.7,
    "p_lop_lon": {"CNTT": 0.62, "NN": 0.45, "_default": 0.6}
  }
}
```

### 2. Dự báo 3 năm

**POST** `/forecast-3y`

#### Input:
```json
{
  "scenario": "base",
  "nam_hoc_hien_tai": "2025-2026"
}
```

Scenarios: `"low"` | `"base"` | `"high"` | `"all"`

#### Response (scenario="all"):
```json
{
  "scenarios": {
    "low": [
      {"nam_hoc": "2025-2026", "sv": 10100, "phong_may": 21, "phong_thuong": 268, "tong_phong": 289},
      {"nam_hoc": "2026-2027", "sv": 10220, "phong_may": 21, "phong_thuong": 271, "tong_phong": 292}
    ],
    "base": [...],
    "high": [...]
  }
}
```

### 3. Tải CSV

**GET** `/download.csv?scenario=base`

Parameters:
- `scenario`: `base` | `low` | `high` | `all`

Trả về file CSV với columns: `nam_hoc, scenario, tong_sv, phong_to, phong_nho, phong_may, tong_phong`

### 4. APIs khác

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| GET | `/api/departments` | Danh sách khoa + thuộc tính |
| GET | `/api/historical-summary` | Tổng quan dữ liệu lịch sử |
| GET | `/api/test-gemini` | Kiểm tra kết nối Gemini |
| POST | `/api/seed-data` | Seed dữ liệu mẫu lịch sử |
| GET | `/api/historical-data` | Phân trang dữ liệu lịch sử (`page`,`per_page`,`search`) |
| POST | `/api/historical-data` | Thêm 1 bản ghi lịch sử |
| POST | `/api/historical-data/bulk` | Thêm nhiều bản ghi |
| PUT | `/api/historical-data/<id>` | Cập nhật bản ghi |
| DELETE | `/api/historical-data/<id>` | Xóa bản ghi |
| POST | `/api/import-excel` | Import từ file Excel/CSV |
| GET | `/api/classroom-shift-summary` | Tổng hợp ca học (nếu có kết quả gần nhất) |

## 🧮 Mô hình tính toán (Năm hiện tại)

### Công thức tính sinh viên năm nay

```
SV_now_total = floor((SV_prev_total - sv_ra_truong) * (1 - dropout_rate)) + sv_tan_sinh
```

### Quy tắc phân bổ phòng

1. **Sĩ số mục tiêu theo khoa:**
   - Khoa ngôn ngữ: `max_si_so_language` (35)
   - Khoa khác: trung bình có trọng số từ lịch sử hoặc `max_si_so_phong_to`

2. **Số lớp:** `ceil(tong_sv / si_so_muc_tieu)`

3. **Phòng máy CNTT:** 
   ```
   ceil((so_lop * pct_thuc_hanh_cntt) / (utilization * so_ca_hoc_trong_ngay))
   ```
   - Với 2 ca học/ngày, mỗi phòng có thể phục vụ 2 lớp trong 1 ngày

4. **Phòng thường:** 
   ```
   ceil(so_lop / (utilization * so_ca_hoc_trong_ngay)) - phong_may
   ```
   - Với 2 ca học/ngày, số phòng cần thiết giảm 50% so với 1 ca/ngày

### Ví dụ tính toán

Với 100 lớp học, `utilization = 0.7`, `so_ca_hoc_trong_ngay = 2`:

- **Cách tính 1 ca/ngày:** `100 / 0.7 = 142.86` → cần **143 phòng**
- **Cách tính 2 ca/ngày:** `100 / (0.7 × 2) = 71.43` → cần **72 phòng**
- **Tiết kiệm:** 71 phòng (50%)

### Thuật toán dự báo (Forecaster)

1. **Holt-Winters Exponential Smoothing** (nếu ≥6 năm dữ liệu)
   - Trend: additive
   - Seasonal: None (dữ liệu năm)
   - Damped trend: True

2. **CAGR (Compound Annual Growth Rate)** (nếu <6 năm)
   ```
   CAGR = (end_value / start_value)^(1/periods) - 1
   ```

3. **Kịch bản điều chỉnh:**
   - **Low**: -2% tuyển sinh, +0.5% dropout
   - **Base**: Không thay đổi
   - **High**: +3% tuyển sinh, -0.5% dropout

## 📈 Giao diện Web

### Trang chính (/)

1. **Thống kê tổng quan** - Cards hiển thị số liệu cơ bản
2. **Form nhập liệu** - Chọn tổng trường hoặc theo khoa
3. **Tính toán năm nay** - Hiển thị kết quả + biểu đồ cột
4. **Dự báo 3 năm** - Chọn kịch bản + biểu đồ line/bar
5. **Xuất CSV** - Download kết quả theo kịch bản

### Trang Admin (/admin/config)

1. **Cấu hình tham số** - Điều chỉnh các hệ số tính toán
2. **Quản lý dữ liệu** - Load/refresh dữ liệu mẫu
3. **Thống kê hệ thống** - Tổng quan database

## 🧪 Kiểm thử

### Manual Testing Checklist

- [ ] Load dữ liệu mẫu thành công
- [ ] Tính toán năm nay (mode tổng): input 2200 ra trường, 2500 tân sinh
- [ ] Tính toán năm nay (mode theo khoa): nhập CNTT, NN
- [ ] Dự báo base scenario hiển thị 4 năm
- [ ] Dự báo all scenarios hiển thị 3 curves
- [ ] Export CSV download được
- [ ] Admin config lưu thành công
- [ ] Charts render đúng dữ liệu

### Unit Test Areas

```python
# services/calculator.py
- test_compute_current_year_total()
- test_compute_current_year_by_khoa()
- test_language_department_rules()
- test_cntt_computer_lab_calculation()
- test_utilization_boundary_values()

# services/forecaster.py  
- test_holt_winters_forecast()
- test_cagr_fallback()
- test_scenario_adjustments()
- test_insufficient_data_handling()
```

## 🐛 Troubleshooting & Gợi ý Debug

### Lỗi thường gặp

1. **ModuleNotFoundError: statsmodels**
   ```bash
   pip install statsmodels
   ```

2. **Database locked error**
   ```bash
   # Xóa file university.db và tạo lại
   rm university.db
   python -c "import sqlite3; conn=sqlite3.connect('university.db'); conn.executescript(open('app/migrations/init.sql', 'r', encoding='utf-8').read()); conn.close()"
   ```

3. **Lỗi encoding UTF-8**
  - Kiểm tra file CSV có BOM hay không; thử `encoding='utf-8-sig'` nếu lỗi ký tự đầu.

4. **Chart không hiển thị**
  - Mở DevTools > Console, xem lỗi fetch API (thường do CORS hoặc 500 server).

5. **Dự báo trả về 0**
  - Chưa có dữ liệu trong bảng `historical` hoặc giá trị `tong_sv` bằng 0.
  - Kiểm tra `forecaster.forecast_3_years()` log và Gemini fallback.

6. **Kết nối Gemini thất bại**
  - Gọi `GET /api/test-gemini` để xem method đang dùng (`fallback` nếu lỗi).

7. **Thiếu cột khi import Excel**
  - Đảm bảo các cột bắt buộc: `nam_hoc,khoa,ten_khoa,tong_sv`. Các cột khác sẽ mặc định null/0.

## 🔐 Bảo mật & Thực hành tốt

- Không commit API key thật vào `app.py`. Sử dụng biến môi trường và validate khi khởi tạo `Forecaster`.
- Sao lưu `university.db` định kỳ nếu dùng thật — SQLite phù hợp prototyping.
- Thêm rate-limit hoặc auth (ví dụ JWT) nếu mở public.

## 📝 Changelog

### v1.1.0 (2025-10-15)

**✨ Tính năng mới:**
- ✅ **Tính toán theo nhiều ca học trong ngày** - Hỗ trợ tính toán số phòng học cho 1-4 ca/ngày
- ✅ Thêm tham số cấu hình `so_ca_hoc_trong_ngay` (mặc định: 2 ca/ngày)
- ✅ Logic tính toán phòng máy và phòng thường tối ưu cho nhiều ca học
- ✅ Giao diện admin cho phép điều chỉnh số ca học trong ngày

**🔧 Cải tiến:**
- Giảm 50% số phòng cần thiết khi sử dụng 2 ca/ngày so với 1 ca/ngày
- Linh hoạt điều chỉnh từ 1-4 ca học/ngày theo nhu cầu thực tế
- Schema database được cập nhật với config mới

### v1.0.0 (2025-01-14)

**✨ Tính năng chính:**
- ✅ Tính toán phòng học năm hiện tại
- ✅ Dự báo 3 năm với Holt-Winters/SARIMA  
- ✅ Giao diện web responsive với TailwindCSS
- ✅ Biểu đồ Chart.js interactive
- ✅ Export CSV với multiple scenarios
- ✅ Admin interface cho configuration
- ✅ Quy tắc nghiệp vụ phức tạp (ngôn ngữ, CNTT, utilization)

**🛠️ Kỹ thuật:**
- Flask backend với modular architecture
- SQLite database với proper schema
- Pydantic validation
- Time series forecasting algorithms
- RESTful API design

## 🤝 Đóng góp

1. Fork the project
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📄 License

MIT License - xem file LICENSE để biết thêm chi tiết.

## 👥 Tác giả

- **AI Assistant** - Initial development
- **Your Name** - Project requirements & specifications

---

**🎓 Hệ thống Tính toán Phòng học Trường Đại học** – Giải pháp thông minh, linh hoạt và có thể mở rộng cho quản lý phòng học.

---

> Phiên bản README này được cập nhật để phản ánh đúng mã nguồn hiện tại. Nếu bạn thêm service mới (ví dụ caching, auth), hãy bổ sung vào phần Kiến trúc & API.

