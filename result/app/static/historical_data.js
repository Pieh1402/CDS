/**
 * JavaScript for historical data management page
 */

// Global variables
let currentPage = 1;
let currentPerPage = 50;
let currentSearch = '';
let currentData = [];

// Initialize the application
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    setupEventListeners();
    loadData();
}

function setupEventListeners() {
    // Main action buttons
    document.getElementById('addDataBtn').addEventListener('click', showAddModal);
    document.getElementById('importBtn').addEventListener('click', showImportModal);
    document.getElementById('refreshBtn').addEventListener('click', loadData);
    
    // Search and filter
    document.getElementById('searchBtn').addEventListener('click', handleSearch);
    document.getElementById('searchInput').addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            handleSearch();
        }
    });
    document.getElementById('perPageSelect').addEventListener('change', function() {
        currentPerPage = parseInt(this.value);
        currentPage = 1;
        loadData();
    });
    
    // Modal controls
    document.getElementById('cancelBtn').addEventListener('click', hideDataModal);
    document.getElementById('cancelImportBtn').addEventListener('click', hideImportModal);
    
    // Forms
    document.getElementById('dataForm').addEventListener('submit', handleDataSubmit);
    document.getElementById('importForm').addEventListener('submit', handleImportSubmit);
}

async function loadData() {
    try {
        showLoader();
        
        const params = new URLSearchParams({
            page: currentPage,
            per_page: currentPerPage,
            search: currentSearch
        });
        
        const response = await fetch(`/api/historical-data?${params}`);
        const result = await response.json();
        
        if (response.ok) {
            currentData = result.data;
            updateDataTable(result.data);
            updatePagination(result.pagination);
        } else {
            showError(result.error || 'Lỗi tải dữ liệu');
        }
        
    } catch (error) {
        showError('Lỗi kết nối: ' + error.message);
    } finally {
        hideLoader();
    }
}

function updateDataTable(data) {
    const tbody = document.getElementById('dataTableBody');
    tbody.innerHTML = '';
    
    if (data.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="9" class="px-6 py-4 text-center text-gray-500">
                    Không có dữ liệu
                </td>
            </tr>
        `;
        return;
    }
    
    data.forEach(record => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">${record.nam_hoc}</td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">${record.khoa}</td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">${record.ten_khoa}</td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">${record.tong_sv.toLocaleString()}</td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">${record.lop_lon || '-'}</td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">${record.lop_nho || '-'}</td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                ${record.si_so_tb_to ? record.si_so_tb_to + '/' + (record.si_so_tb_nho || '-') : '-'}
            </td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                <div class="flex space-x-1">
                    ${record.is_language ? '<span class="px-2 py-1 text-xs bg-blue-100 text-blue-800 rounded">NN</span>' : ''}
                    ${record.is_cntt ? '<span class="px-2 py-1 text-xs bg-green-100 text-green-800 rounded">CNTT</span>' : ''}
                </div>
            </td>
            <td class="px-6 py-4 whitespace-nowrap text-sm font-medium">
                <div class="flex space-x-2">
                    <button onclick="editRecord(${record.id})" class="text-blue-600 hover:text-blue-900">
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"></path>
                        </svg>
                    </button>
                    <button onclick="deleteRecord(${record.id})" class="text-red-600 hover:text-red-900">
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
                        </svg>
                    </button>
                </div>
            </td>
        `;
        tbody.appendChild(row);
    });
}

function updatePagination(pagination) {
    const paginationDiv = document.getElementById('pagination');
    
    if (pagination.pages <= 1) {
        paginationDiv.innerHTML = '';
        return;
    }
    
    let html = '<div class="flex items-center justify-between">';
    
    // Previous button
    html += `
        <button onclick="changePage(${pagination.page - 1})" 
                ${pagination.page <= 1 ? 'disabled' : ''}
                class="px-3 py-2 text-sm font-medium text-gray-500 bg-white border border-gray-300 rounded-l-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed">
            Trước
        </button>
    `;
    
    // Page numbers
    const startPage = Math.max(1, pagination.page - 2);
    const endPage = Math.min(pagination.pages, pagination.page + 2);
    
    for (let i = startPage; i <= endPage; i++) {
        html += `
            <button onclick="changePage(${i})" 
                    class="px-3 py-2 text-sm font-medium ${i === pagination.page ? 'text-blue-600 bg-blue-50' : 'text-gray-500 bg-white'} border border-gray-300 hover:bg-gray-50">
                ${i}
            </button>
        `;
    }
    
    // Next button
    html += `
        <button onclick="changePage(${pagination.page + 1})" 
                ${pagination.page >= pagination.pages ? 'disabled' : ''}
                class="px-3 py-2 text-sm font-medium text-gray-500 bg-white border border-gray-300 rounded-r-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed">
            Sau
        </button>
    `;
    
    html += '</div>';
    
    paginationDiv.innerHTML = html;
}

function changePage(page) {
    currentPage = page;
    loadData();
}

function handleSearch() {
    currentSearch = document.getElementById('searchInput').value;
    currentPage = 1;
    loadData();
}

function showAddModal() {
    document.getElementById('modalTitle').textContent = 'Thêm dữ liệu mới';
    document.getElementById('dataForm').reset();
    document.getElementById('recordId').value = '';
    document.getElementById('dataModal').classList.remove('hidden');
}

function showImportModal() {
    document.getElementById('importForm').reset();
    document.getElementById('importModal').classList.remove('hidden');
}

function hideDataModal() {
    document.getElementById('dataModal').classList.add('hidden');
}

function hideImportModal() {
    document.getElementById('importModal').classList.add('hidden');
}

function editRecord(recordId) {
    const record = currentData.find(r => r.id === recordId);
    if (!record) return;
    
    document.getElementById('modalTitle').textContent = 'Sửa dữ liệu';
    document.getElementById('recordId').value = record.id;
    document.getElementById('namHoc').value = record.nam_hoc;
    document.getElementById('khoa').value = record.khoa;
    document.getElementById('tenKhoa').value = record.ten_khoa;
    document.getElementById('tongSv').value = record.tong_sv;
    document.getElementById('svTanSinh').value = record.sv_tan_sinh || '';
    document.getElementById('svRaTruong').value = record.sv_ra_truong || '';
    document.getElementById('lopLon').value = record.lop_lon || '';
    document.getElementById('lopNho').value = record.lop_nho || '';
    document.getElementById('siSoTbTo').value = record.si_so_tb_to || '';
    document.getElementById('siSoTbNho').value = record.si_so_tb_nho || '';
    document.getElementById('isLanguage').checked = record.is_language === 1;
    document.getElementById('isCntt').checked = record.is_cntt === 1;
    
    document.getElementById('dataModal').classList.remove('hidden');
}

async function deleteRecord(recordId) {
    if (!confirm('Bạn có chắc chắn muốn xóa bản ghi này?')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/historical-data/${recordId}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (response.ok) {
            showSuccess(result.message);
            loadData();
        } else {
            showError(result.error || 'Lỗi xóa dữ liệu');
        }
        
    } catch (error) {
        showError('Lỗi kết nối: ' + error.message);
    }
}

async function handleDataSubmit(event) {
    event.preventDefault();
    
    const formData = new FormData(event.target);
    const data = Object.fromEntries(formData.entries());
    
    // Convert checkboxes to integers
    data.is_language = data.is_language ? 1 : 0;
    data.is_cntt = data.is_cntt ? 1 : 0;
    
    // Convert empty strings to null for optional fields
    Object.keys(data).forEach(key => {
        if (data[key] === '') {
            data[key] = null;
        }
    });
    
    try {
        showSaveLoader();
        
        const recordId = document.getElementById('recordId').value;
        const url = recordId ? `/api/historical-data/${recordId}` : '/api/historical-data';
        const method = recordId ? 'PUT' : 'POST';
        
        const response = await fetch(url, {
            method: method,
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (response.ok) {
            showSuccess(result.message);
            hideDataModal();
            loadData();
        } else {
            showError(result.error || 'Lỗi lưu dữ liệu');
        }
        
    } catch (error) {
        showError('Lỗi kết nối: ' + error.message);
    } finally {
        hideSaveLoader();
    }
}

async function handleImportSubmit(event) {
    event.preventDefault();
    
    const fileInput = document.getElementById('fileInput');
    const file = fileInput.files[0];
    
    if (!file) {
        showError('Vui lòng chọn file');
        return;
    }
    
    try {
        showImportLoader();
        
        const formData = new FormData();
        formData.append('file', file);
        
        const response = await fetch('/api/import-excel', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (response.ok) {
            showSuccess(result.message);
            hideImportModal();
            loadData();
        } else {
            showError(result.error || 'Lỗi import file');
        }
        
    } catch (error) {
        showError('Lỗi kết nối: ' + error.message);
    } finally {
        hideImportLoader();
    }
}

function showLoader() {
    // You can add a global loader here if needed
}

function hideLoader() {
    // You can hide a global loader here if needed
}

function showSaveLoader() {
    document.getElementById('saveLoader').classList.remove('hidden');
    document.getElementById('saveBtn').disabled = true;
}

function hideSaveLoader() {
    document.getElementById('saveLoader').classList.add('hidden');
    document.getElementById('saveBtn').disabled = false;
}

function showImportLoader() {
    document.getElementById('importLoader').classList.remove('hidden');
    document.getElementById('importSubmitBtn').disabled = true;
}

function hideImportLoader() {
    document.getElementById('importLoader').classList.add('hidden');
    document.getElementById('importSubmitBtn').disabled = false;
}

function showError(message) {
    const errorDiv = document.getElementById('errorDisplay');
    const errorMessage = document.getElementById('errorMessage');
    
    errorMessage.textContent = message;
    errorDiv.classList.remove('hidden');
    
    // Auto-hide after 5 seconds
    setTimeout(() => {
        hideError();
    }, 5000);
}

function hideError() {
    const errorDiv = document.getElementById('errorDisplay');
    errorDiv.classList.add('hidden');
}

function showSuccess(message) {
    const successDiv = document.getElementById('successDisplay');
    const successMessage = document.getElementById('successMessage');
    
    successMessage.textContent = message;
    successDiv.classList.remove('hidden');
    
    // Auto-hide after 3 seconds
    setTimeout(() => {
        hideSuccess();
    }, 3000);
}

function hideSuccess() {
    const successDiv = document.getElementById('successDisplay');
    successDiv.classList.add('hidden');
}

