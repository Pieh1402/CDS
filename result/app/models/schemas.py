"""
Pydantic schemas for data validation
"""
from typing import List, Optional, Dict, Literal
from pydantic import BaseModel, Field, validator
import re


class KhoaInput(BaseModel):
    """Schema for department-specific input"""
    khoa: str = Field(..., min_length=1, max_length=10)
    sv_ra_truong: int = Field(..., ge=0)
    sv_tan_sinh: int = Field(..., ge=0)


class CurrentYearInputTotal(BaseModel):
    """Schema for total university input"""
    nam_hoc: str = Field(..., pattern=r'^\d{4}-\d{4}$')
    sv_ra_truong: int = Field(..., ge=0)
    sv_tan_sinh: int = Field(..., ge=0)
    
    @validator('nam_hoc')
    def validate_nam_hoc(cls, v):
        years = v.split('-')
        if len(years) != 2:
            raise ValueError('năm học phải có định dạng YYYY-YYYY')
        start_year = int(years[0])
        end_year = int(years[1])
        if end_year != start_year + 1:
            raise ValueError('năm học phải liên tiếp (ví dụ: 2024-2025)')
        return v


class CurrentYearInputByKhoa(BaseModel):
    """Schema for department-specific input"""
    nam_hoc: str = Field(..., pattern=r'^\d{4}-\d{4}$')
    by_khoa: List[KhoaInput] = Field(..., min_items=1)
    
    @validator('nam_hoc')
    def validate_nam_hoc(cls, v):
        years = v.split('-')
        if len(years) != 2:
            raise ValueError('năm học phải có định dạng YYYY-YYYY')
        start_year = int(years[0])
        end_year = int(years[1])
        if end_year != start_year + 1:
            raise ValueError('năm học phải liên tiếp (ví dụ: 2024-2025)')
        return v


class KhoaResult(BaseModel):
    """Schema for department calculation result"""
    khoa: str
    ten_khoa: str
    sv: int
    phong_may: int
    phong_to: int
    phong_nho: int
    tong_phong: int
    so_lop_to: int
    so_lop_nho: int
    si_so_lop_to: float
    si_so_lop_nho: float


class CurrentYearResult(BaseModel):
    """Schema for current year calculation result"""
    nam_hoc: str
    sv_tong: int
    phong_may: int
    phong_to: int
    phong_nho: int
    tong_phong: int
    by_khoa: List[KhoaResult]
    params: Dict


class ForecastInput(BaseModel):
    """Schema for forecast input"""
    scenario: Literal['low', 'base', 'high', 'all'] = 'base'
    nam_hoc_hien_tai: str = Field(..., pattern=r'^\d{4}-\d{4}$')
    
    @validator('nam_hoc_hien_tai')
    def validate_nam_hoc(cls, v):
        years = v.split('-')
        if len(years) != 2:
            raise ValueError('năm học phải có định dạng YYYY-YYYY')
        start_year = int(years[0])
        end_year = int(years[1])
        if end_year != start_year + 1:
            raise ValueError('năm học phải liên tiếp (ví dụ: 2024-2025)')
        return v


class YearlyForecast(BaseModel):
    """Schema for single year forecast result"""
    nam_hoc: str
    sv: int
    phong_may: int
    phong_to: int
    phong_nho: int
    tong_phong: int


class ForecastResult(BaseModel):
    """Schema for forecast result"""
    scenarios: Dict[str, List[YearlyForecast]]


class ConfigItem(BaseModel):
    """Schema for configuration item"""
    key: str
    value: str


class HistoricalData(BaseModel):
    """Schema for historical data"""
    nam_hoc: str
    khoa: str
    ten_khoa: str
    tong_sv: int
    lop_lon: Optional[int] = None
    lop_nho: Optional[int] = None
    si_so_tb_to: Optional[int] = None
    si_so_tb_nho: Optional[int] = None
    sv_tan_sinh: Optional[int] = None
    sv_ra_truong: Optional[int] = None
    is_language: int = 0
    is_cntt: int = 0


class HistoricalDataInput(BaseModel):
    """Schema for adding historical data"""
    nam_hoc: str = Field(..., pattern=r'^\d{4}-\d{4}$')
    khoa: str = Field(..., min_length=1, max_length=10)
    ten_khoa: str = Field(..., min_length=1, max_length=100)
    tong_sv: int = Field(..., ge=0)
    lop_lon: Optional[int] = Field(None, ge=0)
    lop_nho: Optional[int] = Field(None, ge=0)
    si_so_tb_to: Optional[int] = Field(None, ge=1)
    si_so_tb_nho: Optional[int] = Field(None, ge=1)
    sv_tan_sinh: Optional[int] = Field(None, ge=0)
    sv_ra_truong: Optional[int] = Field(None, ge=0)
    is_language: int = Field(0, ge=0, le=1)
    is_cntt: int = Field(0, ge=0, le=1)
    
    @validator('nam_hoc')
    def validate_nam_hoc(cls, v):
        years = v.split('-')
        if len(years) != 2:
            raise ValueError('năm học phải có định dạng YYYY-YYYY')
        start_year = int(years[0])
        end_year = int(years[1])
        if end_year != start_year + 1:
            raise ValueError('năm học phải liên tiếp (ví dụ: 2024-2025)')
        return v


class BulkHistoricalDataInput(BaseModel):
    """Schema for bulk historical data input"""
    data: List[HistoricalDataInput] = Field(..., min_items=1)
