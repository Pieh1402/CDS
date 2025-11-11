# Cập nhật: Dự báo 3 năm theo khoa cụ thể

## Ngày: 2025-11-11

## Tính năng mới

### 1. Dự báo theo một hoặc nhiều khoa cụ thể
- Thêm checkbox "Dự báo theo khoa cụ thể" trong phần dự báo
- Hiển thị danh sách các khoa để người dùng chọn (hỗ trợ chọn nhiều khoa)
- Tự động load danh sách khoa từ dữ liệu lịch sử

### 2. Giao diện người dùng (Frontend)

#### Thay đổi trong `templates/index.html`:
- Thêm checkbox "Dự báo theo khoa cụ thể"
- Thêm container để hiển thị danh sách khoa với checkbox
- Container có scroll khi danh sách khoa dài

#### Thay đổi trong `static/main.js`:
- **`setupEventListeners()`**: Thêm event listener cho checkbox dự báo theo khoa
- **`loadDepartmentList()`**: Cập nhật để populate danh sách khoa cho phần dự báo
- **`populateForecastKhoaList(departments)`**: Hàm mới tạo checkbox cho mỗi khoa
- **`toggleForecastKhoaMode()`**: Hàm mới toggle hiển thị/ẩn danh sách khoa
- **`handleForecast()`**: Cập nhật để thu thập danh sách khoa đã chọn và gửi lên server
- **`displayForecastResults(data, selectedKhoa)`**: Cập nhật để hiển thị thông tin khoa đã chọn
- **`updateForecastTable(scenarios, selectedKhoa)`**: Cập nhật để hiển thị mã khoa trong bảng kết quả

### 3. Backend API

#### Thay đổi trong `app.py`:
- **`/forecast-3y` endpoint**: 
  - Kiểm tra tham số `khoa_list` trong request
  - Nếu có `khoa_list`, gọi `forecaster.forecast_3_years_by_khoa()`
  - Nếu không, gọi `forecaster.forecast_3_years()` như cũ

#### Thay đổi trong `services/forecaster.py`:
- **`forecast_3_years_by_khoa(current_year, khoa_list)`**: 
  - Hàm mới dự báo cho các khoa cụ thể
  - Lọc dữ liệu lịch sử theo danh sách khoa
  - Sử dụng cùng logic AI/fallback như dự báo tổng thể
  - Thêm thông tin `khoa_list` vào kết quả để frontend hiển thị

## Cách sử dụng

### Dự báo cho toàn bộ trường (như trước):
1. Nhập năm học hiện tại
2. Không chọn checkbox "Dự báo theo khoa cụ thể"
3. Nhấn nút "Dự báo 3 năm"

### Dự báo cho một hoặc nhiều khoa cụ thể:
1. Nhập năm học hiện tại
2. Chọn checkbox "Dự báo theo khoa cụ thể"
3. Danh sách các khoa sẽ hiện ra
4. Chọn một hoặc nhiều khoa muốn dự báo (có thể tick nhiều checkbox)
5. Nhấn nút "Dự báo 3 năm"

## Kết quả

### Hiển thị:
- Tiêu đề thay đổi để hiển thị số khoa đang dự báo
- Biểu đồ hiển thị tổng hợp của các khoa đã chọn
- Bảng kết quả hiển thị danh sách khoa dưới mỗi năm học

### Ví dụ:
- Nếu chọn 2 khoa (CNTT, NN):
  - Tiêu đề: "Kết quả dự báo 3 năm cho 2 khoa"
  - Dưới mỗi năm học sẽ hiển thị: "CNTT, NN"

## Lưu ý kỹ thuật

1. **Tương thích ngược**: Nếu không chọn khoa, hệ thống hoạt động như cũ (dự báo cho toàn bộ)
2. **Validation**: Kiểm tra phải chọn ít nhất 1 khoa khi bật chế độ dự báo theo khoa
3. **Performance**: Danh sách khoa được load 1 lần khi trang khởi động
4. **UI/UX**: Container khoa có max-height và scroll để xử lý danh sách dài

## Files đã thay đổi

1. `app/templates/index.html` - Thêm UI cho chọn khoa
2. `app/static/main.js` - Logic xử lý chọn khoa và gửi request
3. `app/app.py` - API endpoint xử lý request dự báo theo khoa
4. `app/services/forecaster.py` - Logic dự báo theo khoa cụ thể

## Testing

Để test tính năng mới:
1. Khởi động ứng dụng: `python app/app.py`
2. Truy cập http://localhost:5000
3. Thử cả 2 chế độ:
   - Dự báo toàn bộ (không chọn checkbox)
   - Dự báo theo khoa (chọn checkbox và chọn 1-2 khoa)
4. Kiểm tra kết quả hiển thị đúng

## Cải tiến trong tương lai

1. Thêm nút "Chọn tất cả" / "Bỏ chọn tất cả" cho danh sách khoa
2. Thêm tìm kiếm/filter trong danh sách khoa
3. Lưu lựa chọn khoa của người dùng (localStorage)
4. Hiển thị biểu đồ riêng cho từng khoa (không chỉ tổng hợp)
5. Export kết quả dự báo theo khoa ra Excel với sheet riêng
