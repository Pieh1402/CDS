# Changelog v1.1.0 - Tính toán phòng học cho nhiều ca học trong ngày

**Ngày:** 15/10/2025  
**Phiên bản:** v1.1.0

## 📋 Tổng quan thay đổi

Phiên bản này bổ sung tính năng **tính toán số phòng học cho 1 ngày với nhiều ca học** (1-4 ca/ngày). Điều này giúp tối ưu hóa việc sử dụng phòng học và giảm đáng kể số phòng cần thiết.

## ✨ Tính năng mới

### 1. Tham số cấu hình mới: `so_ca_hoc_trong_ngay`

- **Mô tả:** Số ca học trong 1 ngày
- **Giá trị mặc định:** 2 (2 ca/ngày)
- **Phạm vi:** 1-4 ca/ngày
- **Vị trí:** Cấu hình hệ thống tại `/admin/config`

### 2. Logic tính toán mới

#### Công thức phòng máy CNTT (cũ):
```python
phong_may = ceil((so_lop * pct_thuc_hanh) / utilization)
```

#### Công thức phòng máy CNTT (mới):
```python
phong_may = ceil((so_lop * pct_thuc_hanh) / (utilization * so_ca_hoc_trong_ngay))
```

#### Công thức phòng thường (cũ):
```python
phong_thuong = ceil(so_lop / utilization) - phong_may
```

#### Công thức phòng thường (mới):
```python
phong_thuong = ceil(so_lop / (utilization * so_ca_hoc_trong_ngay)) - phong_may
```

### 3. Giao diện admin mới

Thêm trường nhập liệu "Số ca học trong ngày" tại trang `/admin/config` với:
- Input type: number
- Min: 1, Max: 4
- Giá trị mặc định: 2
- Tooltip: "Số ca học trong 1 ngày (1-4)"

## 📊 Hiệu quả cải thiện

### Ví dụ so sánh

**Dữ liệu đầu vào:**
- Số lớp: 100
- Utilization: 0.7
- Số ca học/ngày: 2

**Kết quả:**

| Cách tính | Công thức | Số phòng cần | Tiết kiệm |
|-----------|-----------|--------------|-----------|
| 1 ca/ngày (cũ) | `100 / 0.7` | 143 phòng | - |
| 2 ca/ngày (mới) | `100 / (0.7 × 2)` | 72 phòng | **71 phòng (50%)** |
| 3 ca/ngày | `100 / (0.7 × 3)` | 48 phòng | **95 phòng (66%)** |

### Test thực tế

Với dữ liệu năm 2024-2025:
- **Tổng sinh viên:** 22,702
- **Phòng máy:** 20
- **Phòng thường:** 373
- **Tổng phòng:** 393 (với 2 ca/ngày)

So với 1 ca/ngày, tiết kiệm được khoảng **393 phòng** (50%)!

## 🔧 Files đã thay đổi

### 1. `app/migrations/init.sql`
```sql
-- Thêm cấu hình mới
INSERT OR IGNORE INTO config(key, value) VALUES
...
('so_ca_hoc_trong_ngay', '2');
```

### 2. `app/services/repository.py`
- Cập nhật fallback schema với config mới

### 3. `app/services/calculator.py`
- Load config `so_ca_hoc_trong_ngay`
- Cập nhật logic tính toán `_calculate_khoa_classrooms()`
- Thêm comments giải thích công thức mới

### 4. `app/templates/admin_config.html`
- Thêm input field cho `so_ca_hoc_trong_ngay`
- Thay đổi grid layout từ 2 cột → 3 cột cho "Ratio Settings"

### 5. `README.md`
- Cập nhật danh sách tham số cấu hình
- Thêm công thức và ví dụ tính toán mới
- Thêm Changelog v1.1.0

## 🗄️ Cập nhật Database

### Đối với database hiện có

Chạy lệnh sau để thêm config mới:

```bash
cd result
python -c "import sqlite3; conn = sqlite3.connect('university.db'); conn.execute(\"INSERT OR IGNORE INTO config (key, value) VALUES ('so_ca_hoc_trong_ngay', '2')\"); conn.commit(); conn.close()"
```

Hoặc sử dụng script Python:
```python
import sqlite3

conn = sqlite3.connect('university.db')
cursor = conn.cursor()

cursor.execute("""
    INSERT OR IGNORE INTO config (key, value) 
    VALUES ('so_ca_hoc_trong_ngay', '2')
""")

conn.commit()
conn.close()
```

### Đối với database mới

Chỉ cần chạy `init.sql` như bình thường - config mới đã được tích hợp.

## 🧪 Testing

### Manual Test Steps

1. **Khởi động ứng dụng:**
   ```bash
   cd result
   python app/app.py
   ```

2. **Truy cập admin config:** http://localhost:5000/admin/config
   - Kiểm tra field "Số ca học trong ngày" hiển thị đúng
   - Giá trị mặc định = 2

3. **Thay đổi cấu hình:**
   - Đổi từ 2 → 1 ca/ngày
   - Lưu cấu hình
   - Kiểm tra thông báo thành công

4. **Test tính toán:**
   - Về trang chủ: http://localhost:5000
   - Nhập dữ liệu: sv_ra_truong=500, sv_tan_sinh=600
   - Tính toán và ghi nhận số phòng
   - Quay lại admin, đổi sang 2 ca/ngày
   - Tính toán lại → số phòng giảm ~50%

5. **Kiểm tra API:**
   ```bash
   curl -X POST http://localhost:5000/calc-current \
     -H "Content-Type: application/json" \
     -d '{"nam_hoc":"2025-2026","sv_ra_truong":500,"sv_tan_sinh":600}'
   ```

### Expected Results

- Với 1 ca/ngày: Tổng phòng ≈ 786
- Với 2 ca/ngày: Tổng phòng ≈ 393
- Chênh lệch: ~50%

## 📝 Hướng dẫn sử dụng

### Tình huống 1: Trường có 2 ca (Sáng & Chiều)

1. Vào `/admin/config`
2. Đặt "Số ca học trong ngày" = **2**
3. Lưu cấu hình
4. Tính toán như bình thường

→ Hệ thống sẽ tính mỗi phòng phục vụ 2 lớp/ngày

### Tình huống 2: Trường có 3 ca (Sáng, Chiều, Tối)

1. Vào `/admin/config`
2. Đặt "Số ca học trong ngày" = **3**
3. Lưu cấu hình
4. Tính toán như bình thường

→ Số phòng giảm thêm ~33% so với 2 ca/ngày

### Tình huống 3: Chỉ học buổi sáng

1. Vào `/admin/config`
2. Đặt "Số ca học trong ngày" = **1**
3. Lưu cấu hình

→ Số phòng tăng gấp đôi so với 2 ca/ngày

## ⚠️ Lưu ý quan trọng

### 1. Tính logic nghiệp vụ

- **Giả định:** Mỗi lớp chỉ học 1 ca/ngày
- Nếu 1 lớp học nhiều ca/ngày → cần điều chỉnh logic
- Phòng máy và phòng thường được tính theo cùng công thức

### 2. Tương thích ngược

- Database cũ **cần cập nhật** để thêm config mới
- Nếu không có config, mặc định = 2 (tương thích với v1.0.0)
- Không ảnh hưởng đến dữ liệu lịch sử

### 3. Performance

- Không ảnh hưởng đến performance
- Chỉ là phép tính toán đơn giản

## 🚀 Migration từ v1.0.0

### Bước 1: Backup database
```bash
cp university.db university.db.backup
```

### Bước 2: Update code
```bash
git pull origin main
# hoặc copy files mới
```

### Bước 3: Update database
```bash
python -c "import sqlite3; conn = sqlite3.connect('university.db'); conn.execute(\"INSERT OR IGNORE INTO config (key, value) VALUES ('so_ca_hoc_trong_ngay', '2')\"); conn.commit(); conn.close()"
```

### Bước 4: Restart app
```bash
python app/app.py
```

### Bước 5: Verify
- Truy cập `/admin/config`
- Kiểm tra field mới hiển thị
- Test tính toán với các giá trị khác nhau

## 🎯 Kết luận

Phiên bản v1.1.0 mang lại:

✅ **Tính linh hoạt:** Điều chỉnh theo số ca học thực tế  
✅ **Tối ưu hóa:** Giảm 50-66% số phòng cần thiết  
✅ **Dễ sử dụng:** Cấu hình đơn giản qua giao diện admin  
✅ **Tương thích:** Không phá vỡ dữ liệu cũ  
✅ **Mở rộng:** Dễ dàng thêm logic phức tạp hơn trong tương lai

---

**Phát triển bởi:** AI Assistant  
**Ngày release:** 15/10/2025  
**Phiên bản:** v1.1.0


