"""
Calculator service for computing classroom requirements
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
import math
from .repository import DatabaseRepository


class UniversityCalculator:
    """Calculator for university classroom requirements"""
    
    def __init__(self, repository: DatabaseRepository):
        self.repo = repository
        self.config = self._load_config()
    
    def _load_config(self) -> Dict:
        """Load configuration from database"""
        config_dict = self.repo.get_config()
        
        # Convert string values to appropriate types
        return {
            'max_si_so_phong_to': int(config_dict.get('max_si_so_phong_to', '60')),
            'max_si_so_phong_nho': int(config_dict.get('max_si_so_phong_nho', '35')),
            'max_si_so_language': int(config_dict.get('max_si_so_language', '35')),
            'p_lop_lon_mac_dinh': float(config_dict.get('p_lop_lon_mac_dinh', '0.6')),
            'utilization': float(config_dict.get('utilization', '0.7')),
            'pct_thuc_hanh_cntt': float(config_dict.get('pct_thuc_hanh_cntt', '0.3')),
            'default_dropout_rate': float(config_dict.get('default_dropout_rate', '0.0')),
            'so_ca_hoc_trong_ngay': int(config_dict.get('so_ca_hoc_trong_ngay', '2'))
        }
    
    def compute_current_year(self, nam_hoc: str, sv_ra_truong_total: Optional[int] = None,
                           sv_tan_sinh_total: Optional[int] = None, 
                           by_khoa_data: Optional[List[Dict]] = None) -> Dict:
        """
        Compute classroom requirements for current year
        
        Args:
            nam_hoc: Academic year (e.g., "2025-2026")
            sv_ra_truong_total: Total graduating students
            sv_tan_sinh_total: Total new students
            by_khoa_data: List of department-specific data
        
        Returns:
            Dictionary with calculation results
        """
        # Get historical data
        hist_df = self.repo.get_historical_data()
        
        if hist_df.empty:
            raise ValueError("Không có dữ liệu lịch sử để tính toán")
        
        # Get latest year data for baseline
        latest_year = self.repo.get_latest_historical_year()
        if not latest_year:
            raise ValueError("Không tìm thấy dữ liệu năm gần nhất")
        
        latest_data = self.repo.get_historical_by_year(latest_year)
        
        # Calculate current year student numbers
        if by_khoa_data:
            # Department-specific calculation
            current_year_data = self._calculate_by_khoa(latest_data, by_khoa_data, nam_hoc)
        else:
            # Total university calculation
            current_year_data = self._calculate_total_university(
                latest_data, sv_ra_truong_total, sv_tan_sinh_total, nam_hoc
            )
        
        # Calculate classroom requirements
        results = self._calculate_classrooms(current_year_data)
        
        return results
    
    def _calculate_by_khoa(self, latest_data: pd.DataFrame, 
                          by_khoa_data: List[Dict], nam_hoc: str) -> pd.DataFrame:
        """Calculate student numbers by department"""
        results = []
        
        for khoa_input in by_khoa_data:
            khoa = khoa_input['khoa']
            sv_ra_truong = khoa_input['sv_ra_truong']
            sv_tan_sinh = khoa_input['sv_tan_sinh']
            
            # Find historical data for this department
            khoa_hist = latest_data[latest_data['khoa'] == khoa]
            
            if khoa_hist.empty:
                # If no historical data, create new entry with defaults
                new_row = {
                    'nam_hoc': nam_hoc,
                    'khoa': khoa,
                    'ten_khoa': khoa,  # Will be updated if found in historical data
                    'tong_sv': sv_tan_sinh,  # Start with new students only
                    'lop_lon': None,
                    'lop_nho': None,
                    'si_so_tb_to': None,
                    'si_so_tb_nho': None,
                    'sv_tan_sinh': sv_tan_sinh,
                    'sv_ra_truong': sv_ra_truong,
                    'is_language': 1 if 'NN' in khoa.upper() or 'LANGUAGE' in khoa.upper() else 0,
                    'is_cntt': 1 if 'CNTT' in khoa.upper() or 'IT' in khoa.upper() else 0
                }
            else:
                # Calculate based on historical data
                prev_data = khoa_hist.iloc[0]
                dropout_rate = self.config['default_dropout_rate']
                
                # Apply formula: SV_now = floor((SV_prev - sv_ra_truong) * (1 - dropout)) + sv_tan_sinh
                sv_remaining = prev_data['tong_sv'] - sv_ra_truong
                sv_after_dropout = math.floor(sv_remaining * (1 - dropout_rate))
                new_total = sv_after_dropout + sv_tan_sinh
                
                new_row = {
                    'nam_hoc': nam_hoc,
                    'khoa': khoa,
                    'ten_khoa': prev_data['ten_khoa'],
                    'tong_sv': new_total,
                    'lop_lon': prev_data['lop_lon'],
                    'lop_nho': prev_data['lop_nho'],
                    'si_so_tb_to': prev_data['si_so_tb_to'],
                    'si_so_tb_nho': prev_data['si_so_tb_nho'],
                    'sv_tan_sinh': sv_tan_sinh,
                    'sv_ra_truong': sv_ra_truong,
                    'is_language': prev_data['is_language'],
                    'is_cntt': prev_data['is_cntt']
                }
            
            results.append(new_row)
        
        return pd.DataFrame(results)
    
    def _calculate_total_university(self, latest_data: pd.DataFrame,
                                  sv_ra_truong_total: int, sv_tan_sinh_total: int,
                                  nam_hoc: str) -> pd.DataFrame:
        """Calculate student numbers for total university approach"""
        # Calculate total previous students
        total_prev_sv = latest_data['tong_sv'].sum()
        
        # Apply formula
        dropout_rate = self.config['default_dropout_rate']
        sv_remaining = total_prev_sv - sv_ra_truong_total
        sv_after_dropout = math.floor(sv_remaining * (1 - dropout_rate))
        new_total = sv_after_dropout + sv_tan_sinh_total
        
        # Distribute proportionally by department based on previous year
        results = []
        
        for _, row in latest_data.iterrows():
            # Calculate proportion
            proportion = row['tong_sv'] / total_prev_sv if total_prev_sv > 0 else 0
            
            # Calculate new student count for this department
            new_sv_count = math.floor(new_total * proportion)
            
            new_row = {
                'nam_hoc': nam_hoc,
                'khoa': row['khoa'],
                'ten_khoa': row['ten_khoa'],
                'tong_sv': new_sv_count,
                'lop_lon': row['lop_lon'],
                'lop_nho': row['lop_nho'],
                'si_so_tb_to': row['si_so_tb_to'],
                'si_so_tb_nho': row['si_so_tb_nho'],
                'sv_tan_sinh': math.floor(sv_tan_sinh_total * proportion),
                'sv_ra_truong': math.floor(sv_ra_truong_total * proportion),
                'is_language': row['is_language'],
                'is_cntt': row['is_cntt']
            }
            
            results.append(new_row)
        
        return pd.DataFrame(results)
    
    def _calculate_classrooms(self, data: pd.DataFrame) -> Dict:
        """Calculate classroom requirements based on student data"""
        results = {
            'nam_hoc': data.iloc[0]['nam_hoc'] if not data.empty else '',
            'sv_tong': int(data['tong_sv'].sum()),
            'phong_may': 0,
            'phong_to': 0,
            'phong_nho': 0,
            'tong_phong': 0,
            'by_khoa': [],
            'params': self.config.copy()
        }
        
        # Add p_lop_lon ratios to params
        p_lop_lon_dict = {'_default': self.config['p_lop_lon_mac_dinh']}
        
        total_phong_may = 0
        total_phong_to = 0
        total_phong_nho = 0
        
        for _, row in data.iterrows():
            khoa_result = self._calculate_khoa_classrooms(row)
            results['by_khoa'].append(khoa_result)
            
            total_phong_may += khoa_result['phong_may']
            total_phong_to += khoa_result['phong_to']
            total_phong_nho += khoa_result['phong_nho']
            
            # Add to p_lop_lon tracking
            if 'p_lop_lon' in khoa_result:
                p_lop_lon_dict[row['khoa']] = khoa_result['p_lop_lon']
        
        results['phong_may'] = total_phong_may
        results['phong_to'] = total_phong_to
        results['phong_nho'] = total_phong_nho
        results['tong_phong'] = total_phong_may + total_phong_to + total_phong_nho
        results['params']['p_lop_lon'] = p_lop_lon_dict
        
        return results
    
    def _calculate_khoa_classrooms(self, row: pd.Series) -> Dict:
        """Calculate classroom requirements for a single department"""
        khoa = row['khoa']
        ten_khoa = row['ten_khoa']
        tong_sv = int(row['tong_sv'])
        is_language = bool(row['is_language'])
        is_cntt = bool(row['is_cntt'])
        
        # Get historical class size data
        si_so_tb_to = row['si_so_tb_to']
        si_so_tb_nho = row['si_so_tb_nho']
        lop_lon = row['lop_lon'] or 0
        lop_nho = row['lop_nho'] or 0
        total_hist_lop = lop_lon + lop_nho
        
        # Calculate p_lop_lon ratio
        if total_hist_lop > 0:
            p_lop_lon = lop_lon / total_hist_lop
        else:
            p_lop_lon = self.config['p_lop_lon_mac_dinh']
        
        # Determine class sizes for large and small classrooms
        if is_language:
            si_so_lop_to = self.config['max_si_so_language']
            si_so_lop_nho = self.config['max_si_so_language']
        else:
            # Use historical data or defaults
            si_so_lop_to = si_so_tb_to if pd.notna(si_so_tb_to) else self.config['max_si_so_phong_to']
            si_so_lop_nho = si_so_tb_nho if pd.notna(si_so_tb_nho) else self.config['max_si_so_phong_nho']
        
        # Calculate number of large and small classes needed
        so_lop_to = math.ceil(tong_sv * p_lop_lon / si_so_lop_to) if si_so_lop_to > 0 else 0
        so_lop_nho = math.ceil(tong_sv * (1 - p_lop_lon) / si_so_lop_nho) if si_so_lop_nho > 0 else 0
        so_lop_khoa = so_lop_to + so_lop_nho
        
        # Get configuration values
        utilization = self.config['utilization']
        so_ca_hoc_trong_ngay = self.config['so_ca_hoc_trong_ngay']
        
        # Calculate computer lab requirements for IT departments
        phong_may = 0
        if is_cntt and so_lop_khoa > 0:
            pct_thuc_hanh = self.config['pct_thuc_hanh_cntt']
            phong_may = math.ceil((so_lop_khoa * pct_thuc_hanh) / (utilization * so_ca_hoc_trong_ngay))
        
        # Calculate regular classrooms (large and small)
        # Với 2 ca học/ngày, mỗi phòng có thể phục vụ 2 lớp trong 1 ngày
        phong_to = math.ceil(so_lop_to / (utilization * so_ca_hoc_trong_ngay))
        phong_nho = math.ceil(so_lop_nho / (utilization * so_ca_hoc_trong_ngay))
        
        # Ensure non-negative values
        phong_to = max(0, phong_to)
        phong_nho = max(0, phong_nho)
        
        tong_phong = phong_may + phong_to + phong_nho
        
        # Calculate classroom requirements per shift
        phong_may_ca1 = math.ceil(phong_may / 2) if phong_may > 0 else 0
        phong_may_ca2 = phong_may - phong_may_ca1
        
        phong_to_ca1 = math.ceil(phong_to / 2) if phong_to > 0 else 0
        phong_to_ca2 = phong_to - phong_to_ca1
        
        phong_nho_ca1 = math.ceil(phong_nho / 2) if phong_nho > 0 else 0
        phong_nho_ca2 = phong_nho - phong_nho_ca1
        
        return {
            'khoa': khoa,
            'ten_khoa': ten_khoa,
            'sv': tong_sv,
            'phong_may': phong_may,
            'phong_to': phong_to,
            'phong_nho': phong_nho,
            'tong_phong': tong_phong,
            'p_lop_lon': round(p_lop_lon, 2),
            'so_lop': so_lop_khoa,
            'so_lop_to': so_lop_to,
            'so_lop_nho': so_lop_nho,
            'si_so_lop_to': round(si_so_lop_to, 1),
            'si_so_lop_nho': round(si_so_lop_nho, 1),
            'ca_hoc': {
                'ca1': {
                    'phong_may': phong_may_ca1,
                    'phong_to': phong_to_ca1,
                    'phong_nho': phong_nho_ca1,
                    'tong_phong': phong_may_ca1 + phong_to_ca1 + phong_nho_ca1
                },
                'ca2': {
                    'phong_may': phong_may_ca2,
                    'phong_to': phong_to_ca2,
                    'phong_nho': phong_nho_ca2,
                    'tong_phong': phong_may_ca2 + phong_to_ca2 + phong_nho_ca2
                }
            }
        }
    
    def get_department_info(self) -> List[Dict]:
        """Get information about all departments"""
        return self.repo.get_all_khoa()
    
    def update_config(self, key: str, value: str):
        """Update configuration value"""
        self.repo.set_config_value(key, value)
        self.config = self._load_config()  # Reload config

