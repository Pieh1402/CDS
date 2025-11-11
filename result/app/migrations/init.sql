PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS historical (
  id INTEGER PRIMARY KEY,
  nam_hoc TEXT NOT NULL,          -- ví dụ "2023-2024"
  khoa TEXT,                      -- mã khoa
  ten_khoa TEXT,
  tong_sv INTEGER NOT NULL,
  lop_lon INTEGER,
  lop_nho INTEGER,
  si_so_tb_to INTEGER,            -- nếu NULL, dùng cấu hình chung
  si_so_tb_nho INTEGER,
  sv_tan_sinh INTEGER,
  sv_ra_truong INTEGER,
  is_language INTEGER DEFAULT 0,  -- 1 nếu khoa ngôn ngữ
  is_cntt INTEGER DEFAULT 0       -- 1 nếu khoa CNTT
);

CREATE TABLE IF NOT EXISTS config (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

INSERT OR IGNORE INTO config(key, value) VALUES
('max_si_so_phong_to', '60'),
('max_si_so_phong_nho', '35'),
('max_si_so_language', '35'),
('p_lop_lon_mac_dinh', '0.6'),
('utilization', '0.7'),
('pct_thuc_hanh_cntt', '0.5'),
('default_dropout_rate', '0.0'),
('so_ca_hoc_trong_ngay', '2');

CREATE TABLE IF NOT EXISTS forecast_inputs (
  id INTEGER PRIMARY KEY,
  nam_hoc TEXT NOT NULL,
  sv_ra_truong_total INTEGER NOT NULL,
  sv_tan_sinh_total INTEGER NOT NULL,
  by_khoa_json TEXT,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS results (
  id INTEGER PRIMARY KEY,
  nam_hoc TEXT NOT NULL,
  scenario TEXT NOT NULL,       -- low/base/high
  tong_sv INTEGER NOT NULL,
  phong_to INTEGER,
  phong_nho INTEGER,
  phong_may INTEGER,
  tong_phong INTEGER NOT NULL,
  by_khoa_json TEXT,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

